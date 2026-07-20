"""
trends.py — Analyse les tendances Google (via pytrends) et YouTube (via search.list)
pour la niche de chaque chaîne configurée.
Stocke les résultats dans la table trends de analytics.db.
Module autonome, sans dépendance vers viral-shorts-bot/.
"""

import json
import os
import sqlite3
import logging
import time
import random
from datetime import datetime

import googleapiclient.discovery
from google.oauth2.credentials import Credentials
from pytrends.request import TrendReq
import requests

logger = logging.getLogger(__name__)

# ── Configuration des retries pour pytrends ──────────────────────────────
PYTRENDS_MAX_RETRIES = 3
PYTRENDS_BACKOFF_BASE = 2.0   # secondes
PYTRENDS_TIMEOUT = 15         # secondes
PYTRENDS_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/125.0.0.0 Safari/537.36"
)

CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.json")
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "analytics.db")


# ── Helpers ──────────────────────────────────────────────────────────────

def load_config():
    with open(CONFIG_PATH, "r") as f:
        return json.load(f)


def resolve_path(relative_path: str) -> str:
    base = os.path.dirname(os.path.dirname(__file__))
    return os.path.normpath(os.path.join(base, relative_path))


def get_credentials(token_path: str) -> Credentials | None:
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

def init_trends_table():
    """Crée la table trends si elle n'existe pas."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS trends (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            channel_name TEXT,
            source TEXT NOT NULL,          -- 'google_trends' ou 'youtube_search'
            keyword TEXT NOT NULL,
            score REAL DEFAULT 0.0,
            raw_data TEXT,                  -- JSON avec infos supplémentaires
            fetched_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()
    logger.info("Table trends initialisée.")


# ── Google Trends (pytrends) ─────────────────────────────────────────────

def fetch_google_trends(keywords: list[str]) -> list[dict]:
    """
    Interroge Google Trends pour les mots-clés donnés.
    Retries avec backoff exponentiel + timeout + User-Agent custom.
    Retourne une liste de {keyword, score}.
    """

    if not keywords:
        return []

    last_exception = None

    for attempt in range(1, PYTRENDS_MAX_RETRIES + 1):
        try:
            pytrends = TrendReq(
                hl="fr-FR",
                tz=120,
                timeout=PYTRENDS_TIMEOUT,
                requests_args={"headers": {"User-Agent": PYTRENDS_USER_AGENT}},
            )
            pytrends.build_payload(keywords, cat=0, timeframe="now 7-d", geo="FR")
            data = pytrends.interest_over_time()
            last_exception = None
            break  # succès → sort de la boucle
        except Exception as e:
            last_exception = e
            if attempt < PYTRENDS_MAX_RETRIES:
                delay = PYTRENDS_BACKOFF_BASE ** attempt + random.uniform(0, 1)
                logger.warning(
                    f"Tentative {attempt}/{PYTRENDS_MAX_RETRIES} pytrends échouée : {e}. "
                    f"Nouvelle tentative dans {delay:.1f}s..."
                )
                time.sleep(delay)
            else:
                logger.warning(
                    f"Tentative {attempt}/{PYTRENDS_MAX_RETRIES} pytrends échouée : {e}. "
                    f"Aucune retry restante."
                )

    if last_exception is not None:
        logger.warning(
            f"Erreur pytrends persistante après {PYTRENDS_MAX_RETRIES} tentatives : "
            f"{last_exception} — Google Trends ignoré pour ce cycle."
        )
        return []

    if data is None or data.empty:
        logger.info("Aucune donnée Google Trends retournée.")
        return []

    results = []
    for kw in keywords:
        if kw in data.columns:
            score = int(data[kw].iloc[-1])  # dernier jour disponible
            results.append({"keyword": kw, "score": score})
        else:
            results.append({"keyword": kw, "score": 0})

    return results


# ── YouTube Search (Data API v3) ─────────────────────────────────────────

def fetch_youtube_trends(youtube, keywords: list[str]) -> list[dict]:
    """
    Cherche chaque mot-clé sur YouTube et retourne le nombre estimé de résultats.
    Retourne une liste de {keyword, score, raw_data}.
    """
    results = []
    for kw in keywords:
        try:
            request = youtube.search().list(
                part="snippet",
                q=kw,
                type="video",
                maxResults=1,
                relevanceLanguage="fr",
            )
            response = request.execute()
        except Exception as e:
            logger.warning(f"Erreur YouTube search pour '{kw}' : {e}")
            results.append({"keyword": kw, "score": 0, "raw_data": {}})
            continue

        estimated_results = int(response.get("pageInfo", {}).get("totalResults", 0))
        # On normalise grossièrement : plus de résultats = plus tendance
        score = estimated_results
        results.append({
            "keyword": kw,
            "score": score,
            "raw_data": {
                "estimated_results": estimated_results,
                "top_video_title": response["items"][0]["snippet"]["title"]
                if response.get("items") else "",
            },
        })

    return results


# ── Génération de mots-clés depuis la niche ─────────────────────────────

def build_keywords_from_niche(niche: str) -> list[str]:
    """
    Génère une liste de mots-clés de recherche à partir du nom de niche.
    Extensible : on pourrait utiliser un LLM ou une table de mapping.
    """
    niche_keywords = {
        "Dark Motivation": [
            "dark motivation",
            "mentalité sombre",
            "force mentale",
            "résilience",
            "dépassement de soi",
            "discipline",
            "succès mindset",
            "stoïcisme",
            "ne jamais abandonner",
            "puissance intérieure",
        ],
    }
    # Fallback : utilise le nom de niche comme mot-clé unique
    return niche_keywords.get(niche, [niche])


# ── Sauvegarde ───────────────────────────────────────────────────────────

def save_trends(conn, channel_name: str, source: str, data: list[dict]):
    c = conn.cursor()
    now = datetime.utcnow().isoformat()
    for entry in data:
        c.execute("""
            INSERT INTO trends (channel_name, source, keyword, score, raw_data, fetched_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            channel_name,
            source,
            entry["keyword"],
            entry.get("score", 0),
            json.dumps(entry.get("raw_data", {})),
            now,
        ))


# ── Pipeline par chaîne ──────────────────────────────────────────────────

def run_for_channel(channel_cfg: dict) -> bool:
    """
    Exécute l'analyse des tendances pour une chaîne :
      1. Google Trends via pytrends
      2. YouTube Search via Data API
    """
    channel_name = channel_cfg["name"]
    niche = channel_cfg.get("niche", "")
    token_path = channel_cfg.get("token_path", "")

    if not niche:
        logger.warning(f"[{channel_name}] Aucune niche définie, skip.")
        return False

    keywords = build_keywords_from_niche(niche)
    logger.info(f"[{channel_name}] Mots-clés pour la niche '{niche}' : {keywords}")

    conn = sqlite3.connect(DB_PATH)

    # 1. Google Trends
    logger.info(f"[{channel_name}] Google Trends...")
    gt_data = fetch_google_trends(keywords)
    if gt_data:
        save_trends(conn, channel_name, "google_trends", gt_data)
        logger.info(f"  → {len(gt_data)} résultats Google Trends")
    else:
        logger.info(f"  → Aucun résultat Google Trends")

    # 2. YouTube Search — besoin d'un token YouTube
    creds = get_credentials(token_path) if token_path else None
    if creds:
        try:
            youtube = googleapiclient.discovery.build(
                "youtube", "v3", credentials=creds, cache_discovery=False
            )
            logger.info(f"[{channel_name}] YouTube Search...")
            yt_data = fetch_youtube_trends(youtube, keywords)
            if yt_data:
                save_trends(conn, channel_name, "youtube_search", yt_data)
                logger.info(f"  → {len(yt_data)} résultats YouTube Search")
        except Exception as e:
            logger.warning(f"[{channel_name}] YouTube Search impossible : {e}")
    else:
        logger.info(f"[{channel_name}] Pas de token YouTube, YouTube Search ignoré.")

    conn.commit()
    conn.close()
    return True


# ── Point d'entrée ───────────────────────────────────────────────────────

def run():
    config = load_config()
    channels = config["modules"]["collector"]["channels"]

    init_trends_table()

    results = []
    for ch in channels:
        try:
            ok = run_for_channel(ch)
            results.append({"channel": ch["name"], "success": ok})
        except Exception as e:
            logger.error(f"Erreur inattendue pour {ch['name']} : {e}")
            results.append({"channel": ch["name"], "success": False})

    logger.info(f"Analyse des tendances terminée. Résultats : {results}")
    return results


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    run()