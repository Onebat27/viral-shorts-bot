"""
recommender.py — Génère des recommandations de contenu à partir des tendances
stockées dans la table trends de analytics.db.
Module autonome, sans dépendance vers viral-shorts-bot/.
"""

import json
import os
import sqlite3
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.json")
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "analytics.db")


def load_config():
    with open(CONFIG_PATH, "r") as f:
        return json.load(f)


def load_latest_trends(conn) -> list[dict]:
    """
    Récupère les données de tendances les plus récentes depuis la table trends.
    """
    c = conn.cursor()
    # Prend les tendances du dernier fetch (timestamp le plus récent pour chaque combinaison)
    c.execute("""
        SELECT t1.channel_name, t1.source, t1.keyword, t1.score, t1.raw_data
        FROM trends t1
        INNER JOIN (
            SELECT channel_name, source, keyword, MAX(fetched_at) AS max_fetched
            FROM trends
            GROUP BY channel_name, source, keyword
        ) t2
        ON t1.channel_name = t2.channel_name
        AND t1.source = t2.source
        AND t1.keyword = t2.keyword
        AND t1.fetched_at = t2.max_fetched
        ORDER BY t1.score DESC
    """)
    rows = c.fetchall()
    results = []
    for row in rows:
        results.append({
            "channel_name": row[0],
            "source": row[1],
            "keyword": row[2],
            "score": row[3],
            "raw_data": json.loads(row[4]) if row[4] else {},
        })
    return results


def generate_recommendations(trends: list[dict]) -> list[dict]:
    """
    À partir des tendances, génère des recommandations de contenu.
    Combine les scores Google Trends (0-100) et YouTube Search (nb résultats estimés)
    pour produire un score de confiance normalisé.
    """
    config = load_config()
    max_results = config["modules"]["recommender"]["max_results"]
    recommendations = []

    # Regrouper par mot-clé et calculer un score composite
    keyword_scores: dict[str, dict] = {}
    for t in trends:
        kw = t["keyword"]
        if kw not in keyword_scores:
            keyword_scores[kw] = {
                "keyword": kw,
                "google_score": 0,
                "youtube_score": 0,
                "sources": [],
                "channels": set(),
            }
        keyword_scores[kw]["sources"].append(t["source"])
        keyword_scores[kw]["channels"].add(t["channel_name"])

        if t["source"] == "google_trends":
            # Google Trends donne un score 0-100
            keyword_scores[kw]["google_score"] = t["score"]
        elif t["source"] == "youtube_search":
            # YouTube donne un nombre de résultats estimé → on normalise log10
            est = t["raw_data"].get("estimated_results", 0)
            if est > 0:
                keyword_scores[kw]["youtube_score"] = min(100, round(est ** 0.3))

    # Trier par score composite
    for kw, data in keyword_scores.items():
        combined = data["google_score"] * 0.6 + data["youtube_score"] * 0.4
        confidence = round(min(1.0, combined / 100), 2)
        recommendations.append({
            "keyword": kw,
            "suggested_title": f"Idée basée sur : {kw}",
            "confidence_score": confidence,
            "google_trends_score": data["google_score"],
            "youtube_search_score": data["youtube_score"],
            "channels": list(data["channels"]),
            "generated_at": datetime.utcnow().isoformat(),
        })

    recommendations.sort(key=lambda r: r["confidence_score"], reverse=True)
    return recommendations[:max_results]


def run():
    config = load_config()
    data_dir = os.path.join(os.path.dirname(CONFIG_PATH), config["data"]["directory"])
    os.makedirs(data_dir, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    trends = load_latest_trends(conn)
    conn.close()

    if not trends:
        logger.warning("Aucune tendance trouvée dans analytics.db. Exécute d'abord trends.py.")
        return

    recommendations = generate_recommendations(trends)

    # Sauvegarde JSON (pour compatibilité / export)
    out_path = os.path.join(data_dir, f"recommendations_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json")
    with open(out_path, "w") as f:
        json.dump(recommendations, f, indent=2)
    logger.info(f"Recommandations sauvegardées → {out_path}")

    # Sauvegarde dans la base (table recommendations)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS recommendations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            keyword TEXT NOT NULL,
            suggested_title TEXT,
            confidence_score REAL,
            google_trends_score INTEGER,
            youtube_search_score INTEGER,
            channels TEXT,
            generated_at TEXT
        )
    """)
    now = datetime.utcnow().isoformat()
    for rec in recommendations:
        c.execute("""
            INSERT INTO recommendations
                (keyword, suggested_title, confidence_score,
                 google_trends_score, youtube_search_score, channels, generated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            rec["keyword"],
            rec["suggested_title"],
            rec["confidence_score"],
            rec["google_trends_score"],
            rec["youtube_search_score"],
            json.dumps(rec["channels"]),
            now,
        ))
    conn.commit()
    conn.close()
    logger.info(f"Recommandations insérées dans la table recommendations.")

    return recommendations


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run()