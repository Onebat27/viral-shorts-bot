"""
server.py — Serveur FastAPI pour exposer les données du moteur d'analyse.
Module autonome, sans dépendance vers viral-shorts-bot/.
"""
import uvicorn
import sqlite3
import json
import os
from datetime import datetime
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

app = FastAPI()

# Chemins
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
DB_PATH = os.path.join(BASE_DIR, "data", "analytics.db")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")

# Monter les fichiers statiques
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

# Chargement de la configuration
with open(CONFIG_PATH, "r") as f:
    config = json.load(f)

# Modèle de données pour les vidéos
class Video(BaseModel):
    video_id: str
    title: str
    published_at: str
    views: int
    likes: int
    comments: int
    shares: int
    avg_retention_seconds: float

# Connexion à la base de données
def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# ── Route racine : sert l'interface HTML ──
@app.get("/")
def read_index():
    index_path = os.path.join(TEMPLATES_DIR, "index.html")
    if not os.path.exists(index_path):
        raise HTTPException(status_code=404, detail="Interface introuvable")
    return FileResponse(index_path, media_type="text/html")

# ── Route pour les KPIs globaux et par chaîne ──
@app.get("/api/overview")
def read_overview():
    conn = get_db_connection()
    overview = {}
    for channel in config["modules"]["collector"]["channels"]:
        channel_name = channel["name"]
        cur = conn.cursor()

        # Daily stats
        cur.execute("SELECT * FROM daily_stats WHERE channel_name = ?", (channel_name,))
        rows = cur.fetchall()
        total_views = sum(row["total_views"] for row in rows) if rows else 0
        avg_retention = (
            sum(row["avg_retention_seconds"] for row in rows) / len(rows)
            if rows else 0.0
        )

        # Best hour : heure de publication avec le plus de vues cumulées
        cur.execute("""
            SELECT CAST(strftime('%H', published_at) AS INTEGER) AS hour,
                   SUM(views) AS total_vues
            FROM videos
            WHERE channel_name = ? AND published_at IS NOT NULL
            GROUP BY hour
            ORDER BY total_vues DESC
            LIMIT 1
        """, (channel_name,))
        best_hour_row = cur.fetchone()
        best_hour = f"{best_hour_row['hour']:02d}h" if best_hour_row and best_hour_row['hour'] is not None else "—"

        # Best format : court (< 60s rétention OU titre avec #shorts) vs long
        cur.execute("""
            SELECT
                CASE
                    WHEN title LIKE '%#shorts%' OR title LIKE '%#Shorts%' OR avg_retention_seconds < 60 THEN 'short'
                    ELSE 'long'
                END AS format,
                SUM(views) AS total_vues
            FROM videos
            WHERE channel_name = ?
            GROUP BY format
            ORDER BY total_vues DESC
            LIMIT 1
        """, (channel_name,))
        best_format_row = cur.fetchone()
        best_format = best_format_row["format"] if best_format_row else "—"
        if best_format == "short":
            best_format = "Shorts"
        elif best_format == "long":
            best_format = "Format long"

        overview[channel_name] = {
            "total_views": total_views,
            "avg_retention_seconds": round(avg_retention, 2),
            "best_hour": best_hour,
            "best_format": best_format,
        }
    conn.close()
    return JSONResponse(content={"overview": overview}, media_type="application/json")

# ── Route pour les vidéos d'une chaîne ──
@app.get("/api/videos/{channel_id}")
def read_videos(channel_id: str):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM videos WHERE channel_name =? ORDER BY published_at DESC", (channel_id,))
    rows = cur.fetchall()
    videos = [dict(row) for row in rows]
    conn.close()
    return JSONResponse(content={"videos": videos}, media_type="application/json")

# ── Route pour les statistiques analytiques complètes ──
@app.get("/api/analytics_full/{channel_id}")
def read_analytics_full(channel_id: str):
    conn = get_db_connection()
    cur = conn.cursor()
    
    # 1. Récupération des données de rétention (daily)
    cur.execute("""
        SELECT date, avg_retention_seconds 
        FROM daily_stats 
        WHERE channel_name =? 
        ORDER BY date ASC
    """, (channel_id,))
    retention_data = {row["date"]: row["avg_retention_seconds"] for row in cur.fetchall()}

    # 2. Récupération de l'engagement par vidéo
    cur.execute("SELECT video_id, shares FROM videos WHERE channel_name =?", (channel_id,))
    video_rows = cur.fetchall()
    video_ids = [row["video_id"] for row in video_rows]
    
    # On va simuler ou récupérer l'engagement si on a les données. 
    # Pour l'instant, on se base sur ce qui est en base (shares, likes, comments)
    # Note: les likes/comments sont dans 'videos' table, pas dans 'daily_stats'
    engagement_data = {}
    for row in video_rows:
        vid = row["video_id"]
        # On récupère les stats de base de la table videos
        cur.execute("SELECT likes, comments, shares FROM videos WHERE video_id =?", (vid,))
        s = cur.fetchone()
        engagement_data[vid] = {
            "likes": s["likes"] if s else 0,
            "comments": s["comments"] if s else 0,
            "shares": s["shares"] if s else 0
        }

    # 3. Récupération de l'audience (on simule si pas de table dédiée, ou on utilise les données existantes)
    # Pour l'instant, on retourne des données vides ou basées sur des estimations si nécessaire
    # Mais l'objectif est de montrer comment l'API est utilisée.
    audience_data = {
        "ageGroup": {"18-24": 20, "25-34": 40, "35-44": 25, "45+": 15},
        "gender": {"Male": 55, "Female": 45}
    }

    conn.close()
    return JSONResponse(content={
        "retention": retention_data,
        "engagement": engagement_data,
        "audience": audience_data
    }, media_type="application/json")

# ── Route pour l'évolution des vues (30j) ──
@app.get("/api/views_trend/{channel_id}")
def read_views_trend(channel_id: str):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT date, total_views 
        FROM daily_stats 
        WHERE channel_name =? 
        ORDER BY date ASC
    """, (channel_id,))
    rows = cur.fetchall()
    trend = {row["date"]: row["total_views"] for row in rows}
    conn.close()
    return JSONResponse(content={"trend": trend}, media_type="application/json")

# ── Route pour le heatmap (Heure x Jour) ──
@app.get("/api/publication_stats/{channel_id}")
def read_publication_stats(channel_id: str):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT 
            CAST(strftime('%H', published_at) AS INTEGER) as hour,
            strftime('%w', published_at) as day_of_week
        FROM videos 
        WHERE channel_name =?
    """, (channel_id,))
    rows = cur.fetchall()
    
    # heatmap[day][hour] = count
    heatmap = {i: {h: 0 for h in range(24)} for i in range(7)}
    for row in rows:
        day = int(row["day_of_week"])
        hour = int(row["hour"])
        heatmap[day][hour] += 1
        
    conn.close()
    return JSONResponse(content={"heatmap": heatmap}, media_type="application/json")

# ── Route pour les détails d'une vidéo ──
@app.get("/api/video/{video_id}")
def read_video(video_id: str):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM videos WHERE video_id = ?", (video_id,))
    row = cur.fetchone()
    conn.close()
    if row:
        return JSONResponse(content={"video": dict(row)}, media_type="application/json")
    else:
        raise HTTPException(status_code=404, detail="Vidéo non trouvée")

# ── Route pour les tendances ──
@app.get("/api/trends")
def read_trends():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM trends ORDER BY score DESC")
    rows = cur.fetchall()
    trends = []
    for row in rows:
        trends.append({
            "keyword": row["keyword"],
            "score": row["score"],
            "source": row["source"],
            "channel_name": row["channel_name"],
            "fetched_at": row["fetched_at"],
        })
    conn.close()
    return JSONResponse(content={"trends": trends}, media_type="application/json")

# ── Route pour les recommandations ──
@app.get("/api/recommendations")
def read_recommendations():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM recommendations ORDER BY confidence_score DESC")
    rows = cur.fetchall()
    recommendations = []
    for row in rows:
        recommendations.append({
            "keyword": row["keyword"],
            "suggested_title": row["suggested_title"],
            "confidence_score": row["confidence_score"],
            "google_trends_score": row["google_trends_score"],
            "youtube_search_score": row["youtube_search_score"],
            "channels": json.loads(row["channels"]) if row["channels"] else [],
        })
    conn.close()
    return JSONResponse(content={"recommendations": recommendations}, media_type="application/json")

# ── Route pour le comparatif des chaînes ──
@app.get("/api/compare")
def read_compare():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT channel_name FROM videos")
    channels = [row["channel_name"] for row in cur.fetchall()]

    compare = {}
    for ch in channels:
        # Stats globales depuis daily_stats
        cur.execute("SELECT SUM(total_views) as v, AVG(avg_retention_seconds) as r FROM daily_stats WHERE channel_name = ?", (ch,))
        row = cur.fetchone()
        total_views = row["v"] or 0
        avg_retention = round(row["r"] or 0.0, 2)

        # Best hour
        cur.execute("""
            SELECT CAST(strftime('%H', published_at) AS INTEGER) AS hour,
                   SUM(views) AS total_vues
            FROM videos WHERE channel_name = ? AND published_at IS NOT NULL
            GROUP BY hour ORDER BY total_vues DESC LIMIT 1
        """, (ch,))
        hr_row = cur.fetchone()
        best_hour = f"{hr_row['hour']:02d}h" if hr_row and hr_row['hour'] is not None else "—"

        # Best format
        cur.execute("""
            SELECT CASE
                WHEN title LIKE '%#shorts%' OR title LIKE '%#Shorts%' OR avg_retention_seconds < 60 THEN 'short'
                ELSE 'long'
            END AS format, SUM(views) AS total_vues
            FROM videos WHERE channel_name = ?
            GROUP BY format ORDER BY total_vues DESC LIMIT 1
        """, (ch,))
        fmt_row = cur.fetchone()
        best_format = "Shorts" if fmt_row and fmt_row["format"] == "short" else "Format long" if fmt_row else "—"

        # Nombre de vidéos
        cur.execute("SELECT COUNT(*) as cnt FROM videos WHERE channel_name = ?", (ch,))
        cnt_row = cur.fetchone()

        compare[ch] = {
            "total_views": total_views,
            "avg_retention_seconds": avg_retention,
            "best_hour": best_hour,
            "best_format": best_format,
            "video_count": cnt_row["cnt"],
        }

    conn.close()
    return JSONResponse(content={"compare": compare}, media_type="application/json")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8100)