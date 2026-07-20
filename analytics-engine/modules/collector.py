"""
collector.py — Collecte les statistiques YouTube via Data API v3 et Analytics API.
Pour chaque chaîne listée dans config.json, récupère pour chaque vidéo publiée :
vues, likes, commentaires, partages, rétention moyenne.
Stocke les résultats dans data/analytics.db (SQLite).
Module autonome, sans dépendance vers viral-shorts-bot/.
"""

import json
import os
import sqlite3
import logging
from datetime import datetime, timedelta

import googleapiclient.discovery
from google.oauth2.credentials import Credentials

logger = logging.getLogger(__name__)

CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.json")
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "analytics.db")


# ── Helpers ──────────────────────────────────────────────────────────────

def load_config():
    with open(CONFIG_PATH, "r") as f:
        return json.load(f)


def resolve_path(relative_path: str) -> str:
    """Résout un chemin relatif par rapport au dossier d'analytics-engine."""
    base = os.path.dirname(os.path.dirname(__file__))
    return os.path.normpath(os.path.join(base, relative_path))


def get_credentials(token_path: str) -> Credentials | None:
    """Charge les credentials depuis un token.json existant."""
    full_path = resolve_path(token_path)
    if not os.path.exists(full_path):
        logger.warning(f"Token introuvable : {full_path}")
        return None
    try:
        return Credentials.from_authorized_user_file(full_path)
    except Exception as e:
        logger.error(f"Erreur chargement token {full_path} : {e}")
        return None


# ── Base de données ──────────────────────────────────────────────────────

def init_db():
    """Crée les tables si elles n'existent pas."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS channels (
            channel_name TEXT PRIMARY KEY,
            channel_id TEXT,
            fetched_at TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS videos (
            video_id TEXT PRIMARY KEY,
            channel_name TEXT,
            title TEXT,
            published_at TEXT,
            views INTEGER DEFAULT 0,
            likes INTEGER DEFAULT 0,
            comments INTEGER DEFAULT 0,
            shares INTEGER DEFAULT 0,
            avg_retention_seconds REAL DEFAULT 0.0,
            updated_at TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS daily_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            channel_name TEXT,
            date TEXT,
            total_views INTEGER DEFAULT 0,
            total_likes INTEGER DEFAULT 0,
            total_comments INTEGER DEFAULT 0,
            total_shares INTEGER DEFAULT 0,
            avg_retention_seconds REAL DEFAULT 0.0,
            UNIQUE(channel_name, date)
        )
    """)

    conn.commit()
    conn.close()
    logger.info("Base de données initialisée.")


# ── YouTube Data API v3 ─────────────────────────────────────────────────

def fetch_channel_id(youtube, channel_name: str) -> str | None:
    """Récupère l'ID de la chaîne via l'API (fallback si config vide)."""
    try:
        request = youtube.channels().list(part="id", mine=True)
        response = request.execute()
        items = response.get("items", [])
        if items:
            return items[0]["id"]
    except Exception as e:
        logger.warning(f"Impossible de récupérer channel_id pour {channel_name} : {e}")
    return None


def fetch_all_videos(youtube, channel_id: str) -> list[dict]:
    """Récupère toutes les vidéos publiées d'une chaîne (pagination)."""
    videos = []
    page_token = None

    while True:
        try:
            request = youtube.search().list(
                part="snippet",
                channelId=channel_id,
                order="date",
                maxResults=50,
                pageToken=page_token,
                type="video"
            )
            response = request.execute()
        except Exception as e:
            logger.error(f"Erreur search.list : {e}")
            break

        for item in response.get("items", []):
            videos.append({
                "video_id": item["id"]["videoId"],
                "title": item["snippet"]["title"],
                "published_at": item["snippet"]["publishedAt"],
            })

        page_token = response.get("nextPageToken")
        if not page_token:
            break

    logger.info(f"  → {len(videos)} vidéos trouvées")
    return videos


def fetch_video_stats(youtube, video_ids: list[str]) -> dict[str, dict]:
    """Récupère les statistiques (vues, likes, commentaires) par lots de 50."""
    stats_map = {}
    for i in range(0, len(video_ids), 50):
        batch = video_ids[i:i + 50]
        try:
            request = youtube.videos().list(
                part="statistics",
                id=",".join(batch)
            )
            response = request.execute()
        except Exception as e:
            logger.error(f"Erreur videos.list : {e}")
            continue

        for item in response.get("items", []):
            vid = item["id"]
            s = item.get("statistics", {})
            stats_map[vid] = {
                "views": int(s.get("viewCount", 0)),
                "likes": int(s.get("likeCount", 0)),
                "comments": int(s.get("commentCount", 0)),
            }
    return stats_map


# ── YouTube Analytics API ────────────────────────────────────────────────

def fetch_analytics_report(youtube_analytics, channel_id: str, days_back: int = 30) -> dict:
    """
    Récupère les statistiques via YouTube Analytics API.
    Retourne un dict structuré par type de rapport pour éviter les erreurs de requête.
    """
    reports = {
        "retention": {},
        "engagement": {},
        "audience": {}
    }
    
    start_date = (datetime.utcnow() - timedelta(days=days_back)).strftime("%Y-%m-%d")
    end_date = datetime.utcnow().strftime("%Y-%m-%d")
    
    # Utilisation de "channel==MINE" pour garantir la correspondance avec le token
    ids_param = "channel==MINE"

    # 1. Rétention (metrics=averageViewDuration, dimensions=day)
    try:
        request = youtube_analytics.reports().query(
            ids=ids_param,
            startDate=start_date,
            endDate=end_date,
            metrics="averageViewDuration",
            dimensions="day",
        )
        response = request.execute()
        for row in response.get("rows", []):
            # row format: [date, value]
            reports["retention"][row[0]] = float(row[1]) if row[1] else 0.0
    except Exception as e:
        logger.error(f"Erreur Analytics (Rétention): {e}")

    # 2. Engagement (metrics=likes,comments,shares,subscribersGained, dimensions=video)
    # Note: On sépare pour éviter "query not supported" si certaines métriques sont incompatibles
    try:
        request = youtube_analytics.reports().query(
            ids=ids_param,
            startDate=start_date,
            endDate=end_date,
            metrics="likes,comments,shares,subscribersGained",
            dimensions="video",
        )
        response = request.execute()
        for row in response.get("rows", []):
            if len(row) >= 5:
                video_id = row[0]
                reports["engagement"][video_id] = {
                    "likes": int(row[1]) if row[1] else 0,
                    "comments": int(row[2]) if row[2] else 0,
                    "shares": int(row[3]) if row[3] else 0,
                    "subscribersGained": int(row[4]) if row[4] else 0
                }
    except Exception as e:
        logger.error(f"Erreur Analytics (Engagement): {e}")

    # 3. Audience (metrics=viewerPercentage, dimensions=ageGroup,gender)
    # On fait deux appels séparés pour l'audience car les dimensions sont différentes
    for dim in ["ageGroup", "gender"]:
        try:
            request = youtube_analytics.reports().query(
                ids=ids_param,
                startDate=start_date,
                endDate=end_date,
                metrics="viewerPercentage",
                dimensions=dim,
            )
            response = request.execute()
            for row in response.get("rows", []):
                # row format: [dimension_value, value]
                if dim not in reports["audience"]:
                    reports["audience"][dim] = {}
                reports["audience"][dim][row[0]] = float(row[1]) if row[1] else 0.0
        except Exception as e:
            logger.error(f"Erreur Analytics (Audience - {dim}): {e}")

    return reports


# ── Sauvegarde ───────────────────────────────────────────────────────────

def save_channel(conn, channel_name: str, channel_id: str):
    c = conn.cursor()
    c.execute("""
        INSERT OR REPLACE INTO channels (channel_name, channel_id, fetched_at)
        VALUES (?, ?, ?)
    """, (channel_name, channel_id, datetime.utcnow().isoformat()))


def save_video(conn, channel_name: str, video: dict, stats: dict, analytics: dict):
    c = conn.cursor()
    vid = video["video_id"]
    s = stats.get(vid, {})
    a = analytics.get(vid, {})

    c.execute("""
        INSERT OR REPLACE INTO videos
            (video_id, channel_name, title, published_at,
             views, likes, comments, shares, avg_retention_seconds, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        vid,
        channel_name,
        video["title"],
        video["published_at"],
        s.get("views", 0),
        s.get("likes", 0),
        s.get("comments", 0),
        a.get("shares", 0),
        a.get("avg_retention_seconds", 0.0),
        datetime.utcnow().isoformat(),
    ))


def save_daily_stats(conn, channel_name: str):
    """Agrège les stats du jour dans daily_stats."""
    c = conn.cursor()
    today = datetime.utcnow().strftime("%Y-%m-%d")
    c.execute("""
        SELECT
            COALESCE(SUM(views), 0),
            COALESCE(SUM(likes), 0),
            COALESCE(SUM(comments), 0),
            COALESCE(SUM(shares), 0),
            COALESCE(AVG(avg_retention_seconds), 0.0)
        FROM videos
        WHERE channel_name = ?
    """, (channel_name,))
    row = c.fetchone()

    c.execute("""
        INSERT OR REPLACE INTO daily_stats
            (channel_name, date, total_views, total_likes, total_comments,
             total_shares, avg_retention_seconds)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (channel_name, today, row[0], row[1], row[2], row[3], row[4]))


# ── Pipeline par chaîne ──────────────────────────────────────────────────

def collect_channel(channel_cfg: dict) -> bool:
    """Collecte les données pour une chaîne. Retourne True si succès."""
    channel_name = channel_cfg["name"]
    token_path = channel_cfg["token_path"]
    channel_id = channel_cfg.get("channel_id", "")

    logger.info(f"[{channel_name}] Début de la collecte...")

    # 1. Credentials
    creds = get_credentials(token_path)
    if not creds:
        logger.warning(f"[{channel_name}] Aucun token valide, skip.")
        return False

    # 2. Services YouTube
    try:
        youtube = googleapiclient.discovery.build(
            "youtube", "v3", credentials=creds, cache_discovery=False
        )
        youtube_analytics = googleapiclient.discovery.build(
            "youtubeAnalytics", "v2", credentials=creds, cache_discovery=False
        )
    except Exception as e:
        logger.error(f"[{channel_name}] Erreur création services : {e}")
        return False

    # 3. Récupération channel_id si manquant
    if not channel_id:
        logger.info(f"[{channel_name}] channel_id vide, tentative de récupération...")
        channel_id = fetch_channel_id(youtube, channel_name)
        if not channel_id:
            logger.warning(f"[{channel_name}] Impossible de déterminer channel_id, skip.")
            return False
        logger.info(f"[{channel_name}] channel_id trouvé : {channel_id}")

    # 4. Récupération des vidéos
    videos = fetch_all_videos(youtube, channel_id)
    if not videos:
        logger.info(f"[{channel_name}] Aucune vidéo trouvée (chaîne vide ou nouvelle).")
        # On sauvegarde quand même la chaîne et on écrit un daily_stats à 0
        conn = sqlite3.connect(DB_PATH)
        save_channel(conn, channel_name, channel_id)
        save_daily_stats(conn, channel_name)
        conn.commit()
        conn.close()
        return True

    # 5. Statistiques Data API
    video_ids = [v["video_id"] for v in videos]
    stats_map = fetch_video_stats(youtube, video_ids)

    # 6. Analytics API (partages, rétention)
    analytics_map = fetch_analytics_report(youtube_analytics, channel_id)

    # 7. Sauvegarde en base
    conn = sqlite3.connect(DB_PATH)
    save_channel(conn, channel_name, channel_id)
    for video in videos:
        save_video(conn, channel_name, video, stats_map, analytics_map)
    save_daily_stats(conn, channel_name)
    conn.commit()
    conn.close()

    logger.info(f"[{channel_name}] Collecte terminée : {len(videos)} vidéos traitées.")
    return True


# ── Point d'entrée ───────────────────────────────────────────────────────

def run():
    config = load_config()
    channels = config["modules"]["collector"]["channels"]

    init_db()

    results = []
    for ch in channels:
        try:
            ok = collect_channel(ch)
            results.append({"channel": ch["name"], "success": ok})
        except Exception as e:
            logger.error(f"Erreur inattendue pour {ch['name']} : {e}")
            results.append({"channel": ch["name"], "success": False})

    logger.info(f"Collecte terminée. Résultats : {results}")
    return results


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    run()