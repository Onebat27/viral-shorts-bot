from fastapi import FastAPI, Request, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import os
import sys
import subprocess
import threading
import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from db_connection import get_db_connection

app = FastAPI()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJ_DIR = os.path.dirname(BASE_DIR)
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

DB_PATH = os.path.join(BASE_DIR, "dashboard.db")
PIPELINE_SCRIPT = os.path.join(PROJ_DIR, "final_pipeline.py")
SCHEDULER_SCRIPT = os.path.join(PROJ_DIR, "engine", "scheduler.py")

# Suivi des pipelines en cours (pour le feedback visuel)
_running_pipelines = set()
_lock = threading.Lock()

def get_db():
    return get_db_connection()

def ensure_db_columns():
    """Ajoute les colonnes d'analyse horaire si elles n'existent pas."""
    conn = get_db()
    for col, coltype in [
        ("best_post_hour", "INTEGER"),
        ("best_post_source", "TEXT"),
        ("best_post_updated", "TIMESTAMP"),
        ("last_published_at", "TIMESTAMP")
    ]:
        try:
            c = conn.cursor()
            c.execute(f"ALTER TABLE channels ADD COLUMN {col} {coltype}")
        except Exception:
            conn.rollback()
            pass
    conn.commit()
    conn.close()

# Initialiser les colonnes au démarrage
ensure_db_columns()

def log_to_db(channel, action, status, details=""):
    try:
        conn = get_db()
        c = conn.cursor()
        c.execute(
            "INSERT INTO logs (channel_name, action, status, details) VALUES (%s, %s, %s, %s)",
            (channel, action, status, details)
        )
        conn.commit()
        conn.close()
    except Exception:
        pass

def run_pipeline_thread(channel_name):
    """Exécute le pipeline dans un thread et log la sortie en BDD en temps réel."""
    with _lock:
        _running_pipelines.add(channel_name)

    log_to_db(channel_name, "PIPELINE_START", "INFO", "Pipeline démarré depuis le Dashboard")

    try:
        proc = subprocess.Popen(
            [sys.executable, PIPELINE_SCRIPT, channel_name],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=PROJ_DIR
        )

        for line in proc.stdout:
            line = line.strip()
            if not line:
                continue
            # Logger les étapes importantes dans la DB (visible dans le Dashboard)
            status = "INFO"
            if any(k in line for k in ["Publiée", "publiée", "SUCCESS"]):
                status = "SUCCESS"
            elif any(k in line for k in ["ERREUR", "Error", "Traceback"]):
                status = "ERROR"
            log_to_db(channel_name, "PIPELINE_LOG", status, line[:500])

        proc.wait()

        if proc.returncode == 0:
            log_to_db(channel_name, "PIPELINE_SUCCESS", "SUCCESS", "Video créée et publiée avec succès !")
            # Mettre à jour l'horodatage de dernière publication
            conn = get_db()
            c = conn.cursor()
            c.execute("UPDATE channels SET last_published_at=CURRENT_TIMESTAMP WHERE channel_name=%s",
                        (channel_name,))
            conn.commit()
            conn.close()
        else:
            log_to_db(channel_name, "PIPELINE_ERROR", "ERROR", f"Le pipeline s'est terminé avec l'erreur code {proc.returncode}")

    except Exception as e:
        log_to_db(channel_name, "PIPELINE_ERROR", "ERROR", f"Erreur critique: {str(e)}")

    finally:
        with _lock:
            _running_pipelines.discard(channel_name)

# --- SCHEDULER EN ARRIÈRE-PLAN ---
_scheduler_thread = None

def start_scheduler_if_needed():
    """Démarre le scheduler intelligent dans un thread daemon."""
    global _scheduler_thread
    if _scheduler_thread and _scheduler_thread.is_alive():
        return

    def run():
        sys.path.insert(0, PROJ_DIR)
        try:
            from engine.scheduler import run_scheduler
            run_scheduler()
        except Exception as e:
            log_to_db("SYSTEM", "SCHEDULER_ERROR", "ERROR", str(e))

    _scheduler_thread = threading.Thread(target=run, daemon=True, name="AutoScheduler")
    _scheduler_thread.start()
    log_to_db("SYSTEM", "SCHEDULER_START", "INFO",
              "Scheduler intelligent démarré - analyse des heures de pointe active")

# Démarrer le scheduler au lancement du serveur
start_scheduler_if_needed()

# ─────────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM channels")
    channels = c.fetchall()

    c.execute('''
        SELECT c.channel_name, SUM(a.views) as total_views, COUNT(v.video_id) as total_videos
        FROM channels c
        LEFT JOIN videos v ON c.channel_name = v.channel_name
        LEFT JOIN analytics a ON v.video_id = a.video_id
        GROUP BY c.channel_name
    ''')
    stats_raw = c.fetchall()

    c.execute("SELECT * FROM logs ORDER BY timestamp DESC LIMIT 25")
    logs = c.fetchall()

    # Données graphiques
    chart_data = {}
    for ch in channels:
        c.execute('''
            SELECT TO_CHAR(v.published_at, 'YYYY-MM-DD HH24:MI') as pub_date, a.views
            FROM videos v
            JOIN analytics a ON v.video_id = a.video_id
            WHERE v.channel_name = %s
            ORDER BY v.published_at ASC
        ''', (ch['channel_name'],))
        rows = c.fetchall()
        chart_data[ch['channel_name']] = {
            "labels": [r['pub_date'] for r in rows],
            "data": [r['views'] for r in rows]
        }

    hook_data = {}
    for ch in channels:
        c.execute('''
            SELECT v.hook_type, AVG(a.views) as avg_views
            FROM videos v
            JOIN analytics a ON v.video_id = a.video_id
            WHERE v.channel_name = %s
            GROUP BY v.hook_type
        ''', (ch['channel_name'],))
        rows = c.fetchall()
        hook_data[ch['channel_name']] = {r['hook_type']: round(r['avg_views'] or 0, 1) for r in rows}

    c.execute('''
        SELECT v.channel_name, v.theme_title, a.views, a.likes, a.comments, v.video_id
        FROM videos v
        JOIN analytics a ON v.video_id = a.video_id
        ORDER BY a.views DESC
        LIMIT 10
    ''')
    top_videos = c.fetchall()

    # Toutes les publications
    c.execute('''
        SELECT v.channel_name, v.theme_title, v.hook_type, v.published_at, v.mode_at_publish,
               a.views, a.likes, a.comments, a.shares, a.subs_gained, v.video_id
        FROM videos v
        LEFT JOIN analytics a ON v.video_id = a.video_id
        ORDER BY v.published_at DESC
    ''')
    all_publications = c.fetchall()

    conn.close()

    stats = {row['channel_name']: row for row in stats_raw}

    # Statut scheduler
    scheduler_status = "actif" if (_scheduler_thread and _scheduler_thread.is_alive()) else "inactif"

    with _lock:
        running = list(_running_pipelines)

    return templates.TemplateResponse(request=request, name="index.html", context={
        "request": request,
        "channels": channels,
        "stats": stats,
        "logs": logs,
        "chart_data": chart_data,
        "hook_data": hook_data,
        "top_videos": top_videos,
        "all_publications": all_publications,
        "running_pipelines": running,
        "scheduler_status": scheduler_status
    })

@app.get("/api/status")
async def api_status():
    """Endpoint JSON pour le polling AJAX des logs et du statut en temps réel."""
    conn = get_db()
    c = conn.cursor()
    c.execute(
        "SELECT id, channel_name, action, status, details, timestamp FROM logs ORDER BY timestamp DESC LIMIT 25"
    )
    logs = c.fetchall()
    c.execute(
        "SELECT channel_name, maturity, best_post_hour, last_published_at FROM channels"
    )
    channels_status = c.fetchall()
    conn.close()

    with _lock:
        running = list(_running_pipelines)

    return JSONResponse({
        "running_pipelines": running,
        "scheduler_active": _scheduler_thread is not None and _scheduler_thread.is_alive(),
        "logs": [
            {
                "id": r["id"],
                "channel": r["channel_name"],
                "action": r["action"],
                "status": r["status"],
                "details": r["details"],
                "time": str(r["timestamp"])[11:16] if r["timestamp"] else ""
            }
            for r in logs
        ],
        "channels": [
            {
                "name": r["channel_name"],
                "maturity": r["maturity"],
                "best_hour": r["best_post_hour"],
                "last_published": r["last_published_at"]
            }
            for r in channels_status
        ]
    })

@app.post("/trigger_pipeline")
async def trigger_pipeline(request: Request):
    form_data = await request.form()
    channel_names = form_data.getlist("channel_names")

    if not channel_names:
        return RedirectResponse(url="/?error=no_channel", status_code=303)

    for channel_name in channel_names:
        with _lock:
            already_running = channel_name in _running_pipelines

        if already_running:
            log_to_db(channel_name, "SKIP", "INFO", "Pipeline déjà en cours pour cette chaîne")
            continue

        # Lancer dans un thread séparé → non bloquant
        t = threading.Thread(
            target=run_pipeline_thread,
            args=(channel_name,),
            daemon=True,
            name=f"Pipeline-{channel_name}"
        )
        t.start()

    return RedirectResponse(url="/?started=1", status_code=303)

@app.post("/add_channel")
async def add_channel(channel_name: str = Form(...), niche: str = Form(...), language: str = Form("fr")):
    import json
    import psycopg2
    conn = get_db()
    c = conn.cursor()
    try:
        c.execute(
            "INSERT INTO channels (channel_name, niche, language, maturity) VALUES (%s, %s, %s, 'exploration')",
            (channel_name, niche, language)
        )
        conn.commit()
        channel_dir = os.path.join(PROJ_DIR, "channels", channel_name)
        os.makedirs(channel_dir, exist_ok=True)
        with open(os.path.join(channel_dir, "config.json"), "w") as f:
            json.dump({"maturity": "exploration", "niche": niche, "language": language}, f)
    except psycopg2.IntegrityError:
        conn.rollback()
        pass
    conn.close()
    return RedirectResponse(url="/", status_code=303)

@app.post("/update_maturity")
async def update_maturity(channel_name: str = Form(...), maturity: str = Form(...)):
    import json
    conn = get_db()
    c = conn.cursor()
    c.execute("UPDATE channels SET maturity = %s WHERE channel_name = %s", (maturity, channel_name))
    conn.commit()
    conn.close()
    channel_dir = os.path.join(PROJ_DIR, "channels", channel_name)
    config_path = os.path.join(channel_dir, "config.json")
    if os.path.exists(config_path):
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
        config["maturity"] = maturity
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(config, f)
    return RedirectResponse(url="/", status_code=303)

@app.post("/update_voice")
async def update_voice(channel_name: str = Form(...), voice_name: str = Form(...)):
    import json
    conn = get_db()
    c = conn.cursor()
    c.execute("UPDATE channels SET voice_name = %s WHERE channel_name = %s", (voice_name, channel_name))
    conn.commit()
    conn.close()
    channel_dir = os.path.join(PROJ_DIR, "channels", channel_name)
    config_path = os.path.join(channel_dir, "config.json")
    if os.path.exists(config_path):
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
        config["voice_name"] = voice_name
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(config, f)
    return RedirectResponse(url="/", status_code=303)

@app.post("/analyze_best_time")
async def analyze_best_time(channel_name: str = Form(...)):
    """Déclenche manuellement l'analyse de la meilleure heure pour une chaîne."""
    def run():
        sys.path.insert(0, PROJ_DIR)
        from engine.best_time import analyze_audience_activity
        try:
            analyze_audience_activity(channel_name)
        except Exception as e:
            log_to_db(channel_name, "BEST_TIME_ERROR", "ERROR", str(e))

    threading.Thread(target=run, daemon=True).start()
    return RedirectResponse(url="/", status_code=303)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
