"""
Scheduler intelligent : analyse les meilleures heures de publication
pour Beyond Human et NextMind, puis autopublie 30 minutes avant le pic d'audience.
Tourne en arrière-plan tant que le Dashboard est ouvert.
"""
import sys
import os
import time
import datetime
import subprocess
import threading
from db_connection import get_db_connection

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "dashboard", "dashboard.db")
PIPELINE_SCRIPT = os.path.join(BASE_DIR, "final_pipeline.py")

# Chaînes gérées par le scheduler automatique
AUTO_CHANNELS = ["Beyond Human", "NextMind"]

# Suivi des tâches en cours (éviter les doubles publications)
_running_tasks = set()
_scheduled_jobs = {}   # {channel_name: {"publish_time": "HH:MM", "published_today": False}}
_lock = threading.Lock()

def log_db(channel, action, status, details=""):
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute(
            "INSERT INTO logs (channel_name, action, status, details) VALUES (%s, %s, %s, %s)",
            (channel, action, status, details)
        )
        conn.commit()
        conn.close()
    except Exception:
        pass

def log(msg):
    ts = datetime.datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}][SCHEDULER] {msg}", flush=True)

def ensure_db_columns():
    """S'assure que les colonnes best_post_hour existent dans la DB."""
    conn = get_db_connection()
    c = conn.cursor()
    for col, coltype in [
        ("best_post_hour", "INTEGER"),
        ("best_post_source", "TEXT"),
        ("best_post_updated", "TIMESTAMP"),
        ("last_published_at", "TIMESTAMP")
    ]:
        try:
            c.execute(f"ALTER TABLE channels ADD COLUMN {col} {coltype}")
        except Exception:
            conn.rollback() # Important in PG
            pass  # Colonne déjà existante
    conn.commit()
    conn.close()

def compute_publish_times():
    """
    Recalcule les heures de publication optimales pour chaque chaîne auto.
    Retourne un dict {channel_name: "HH:MM"}
    """
    from engine.best_time import get_optimal_publish_time
    
    schedule = {}
    for channel in AUTO_CHANNELS:
        try:
            publish_time, best_hour = get_optimal_publish_time(channel)
            schedule[channel] = publish_time
            log(f"Planning {channel}: publier a {publish_time} (pic d'audience a {best_hour:02d}h00)")
            log_db(channel, "SCHEDULE_UPDATE", "INFO",
                   f"Publication planifiee a {publish_time} (pic: {best_hour:02d}h00)")
        except Exception as e:
            log(f"Erreur calcul horaire pour {channel}: {e}")
            schedule[channel] = "17:30"  # Fallback safe
    return schedule

def launch_pipeline(channel_name):
    """Lance le pipeline de publication pour une chaîne."""
    with _lock:
        if channel_name in _running_tasks:
            log(f"{channel_name}: pipeline deja en cours, skip.")
            return
        _running_tasks.add(channel_name)
    
    log(f"Lancement pipeline pour: {channel_name}")
    log_db(channel_name, "AUTO_PUBLISH_START", "INFO", "Publication automatique declenchee par le scheduler")
    
    try:
        proc = subprocess.Popen(
            [sys.executable, PIPELINE_SCRIPT, channel_name],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace"
        )
        
        # Lire et logger la sortie en temps réel
        for line in proc.stdout:
            line = line.strip()
            if line:
                log(f"[{channel_name}] {line}")
                # Logger les étapes importantes dans la DB
                if any(kw in line for kw in ["Publiée", "ERREUR", "Upload", "Montage", "Création"]):
                    status = "ERROR" if "ERREUR" in line else "INFO"
                    if "Publiée" in line or "SUCCESS" in line:
                        status = "SUCCESS"
                    log_db(channel_name, "PIPELINE_LOG", status, line[:500])
        
        proc.wait()
        
        if proc.returncode == 0:
            log(f"{channel_name}: publication reussie !")
            log_db(channel_name, "AUTO_PUBLISH_SUCCESS", "SUCCESS", "Video publiee avec succes")
            # Marquer l'heure de derniere publication
            conn = get_db_connection()
            c = conn.cursor()
            c.execute("UPDATE channels SET last_published_at=CURRENT_TIMESTAMP WHERE channel_name=%s",
                        (channel_name,))
            conn.commit()
            conn.close()
        else:
            log(f"{channel_name}: pipeline termine avec erreur (code {proc.returncode})")
            log_db(channel_name, "AUTO_PUBLISH_ERROR", "ERROR", f"Exit code: {proc.returncode}")
    
    except Exception as e:
        log(f"{channel_name}: erreur critique: {e}")
        log_db(channel_name, "AUTO_PUBLISH_ERROR", "ERROR", str(e))
    
    finally:
        with _lock:
            _running_tasks.discard(channel_name)

def update_analytics_daily():
    """Met à jour les stats YouTube une fois par jour."""
    try:
        sys.path.insert(0, os.path.join(BASE_DIR, "engine"))
        from engine.analytics import update_analytics
        log("Mise a jour des statistiques YouTube...")
        update_analytics()
        log("Stats mise a jour avec succes.")
    except Exception as e:
        log(f"Erreur mise a jour analytics: {e}")

def run_scheduler():
    """
    Boucle principale du scheduler.
    - Recalcule les heures optimales au démarrage et chaque semaine
    - Vérifie chaque minute si c'est l'heure de publier
    - Lance le pipeline dans un thread séparé pour ne pas bloquer
    """
    log("=== Demarrage du Scheduler Intelligent ===")
    
    ensure_db_columns()
    
    # Calculer les horaires optimaux au démarrage
    publish_schedule = compute_publish_times()
    last_schedule_update = datetime.date.today()
    last_analytics_update = datetime.date.today() - datetime.timedelta(days=1)
    
    # Track publications du jour
    published_today = {ch: False for ch in AUTO_CHANNELS}
    last_reset_day = datetime.date.today()
    
    log(f"Planning du jour:")
    for ch, t in publish_schedule.items():
        log(f"  -> {ch}: {t}")
    
    while True:
        now = datetime.datetime.now()
        today = now.date()
        current_time = now.strftime("%H:%M")
        
        # Reset quotidien (nouveau jour)
        if today != last_reset_day:
            published_today = {ch: False for ch in AUTO_CHANNELS}
            last_reset_day = today
            log("Nouveau jour: reset des publications")
        
        # Recalcul hebdomadaire des horaires optimaux (chaque lundi)
        if today != last_schedule_update and today.weekday() == 0:
            log("Recalcul hebdomadaire des horaires optimaux...")
            publish_schedule = compute_publish_times()
            last_schedule_update = today
            log(f"Nouveau planning:")
            for ch, t in publish_schedule.items():
                log(f"  -> {ch}: {t}")
        
        # Mise à jour analytics quotidienne (04h00)
        if today != last_analytics_update and current_time == "04:00":
            thread = threading.Thread(target=update_analytics_daily, daemon=True)
            thread.start()
            last_analytics_update = today
        
        # Vérifier si c'est l'heure de publier pour chaque chaîne
        for channel_name in AUTO_CHANNELS:
            target_time = publish_schedule.get(channel_name, "17:30")
            
            if not published_today[channel_name]:
                target_dt = now.replace(
                    hour=int(target_time.split(':')[0]), 
                    minute=int(target_time.split(':')[1]), 
                    second=0, microsecond=0
                )
                
                # Tolérance de 15 minutes au cas où le script démarre juste après l'heure prévue
                time_diff = (now - target_dt).total_seconds() / 60.0
                
                if 0 <= time_diff <= 15:
                    log(f"HEURE DE PUBLICATION pour {channel_name} (Prévu: {target_time}, Actuel: {current_time}) !")
                    published_today[channel_name] = True
                    
                    # Lancer dans un thread séparé pour ne pas bloquer la boucle
                    thread = threading.Thread(
                        target=launch_pipeline,
                        args=(channel_name,),
                        daemon=True
                    )
                    thread.start()
        
        time.sleep(60)  # Vérifier toutes les 60 secondes

if __name__ == "__main__":
    run_scheduler()
