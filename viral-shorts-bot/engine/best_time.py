"""
Moteur d'analyse des meilleures heures de publication.
Analyse les données YouTube pour Beyond Human et NextMind afin de déterminer
la meilleure heure de post et planifier la publication automatique.
"""
import os
import json
import datetime
import sys
from google.oauth2.credentials import Credentials

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from db_connection import get_db_connection
from google.auth.transport.requests import Request
import googleapiclient.discovery

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHANNELS_DIR = os.path.join(BASE_DIR, "channels")
DB_PATH = os.path.join(BASE_DIR, "dashboard", "dashboard.db")

# Benchmarks Dark Motivation (heures locales Europe/Paris)
# Basé sur des études sectorielles : pics d'audience pour contenu motivationnel
SECTOR_BENCHMARKS = {
    "Dark Motivation": [
        {"hour": 7,  "score": 72},   # Matin réveil
        {"hour": 12, "score": 65},   # Pause déjeuner
        {"hour": 17, "score": 80},   # Sortie travail/école
        {"hour": 18, "score": 95},   # Prime time Shorts
        {"hour": 19, "score": 88},   # Soirée active
        {"hour": 20, "score": 82},   # Soirée détente
        {"hour": 21, "score": 75},   # Late evening
        {"hour": 22, "score": 60},   # Coucher
    ]
}

def get_credentials(channel_name):
    token_file = os.path.join(CHANNELS_DIR, channel_name, "token.json")
    client_file = os.path.join(CHANNELS_DIR, channel_name, "oauth_client.json")
    scopes = [
        "https://www.googleapis.com/auth/youtube.readonly",
        "https://www.googleapis.com/auth/yt-analytics.readonly"
    ]
    if not os.path.exists(token_file):
        return None
    try:
        creds = Credentials.from_authorized_user_file(token_file, scopes)
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            with open(token_file, "w") as f:
                f.write(creds.to_json())
        return creds if creds and creds.valid else None
    except Exception as e:
        print(f"[BEST_TIME] Erreur credentials {channel_name}: {e}")
        return None

def analyze_audience_activity(channel_name):
    """
    Tente de récupérer les données d'audience via YouTube Analytics API.
    Si pas de données suffisantes, utilise les benchmarks sectoriels.
    Retourne l'heure optimale de publication (int, heure locale).
    """
    print(f"[BEST_TIME] Analyse de l'audience pour : {channel_name}")
    
    creds = get_credentials(channel_name)
    hourly_scores = {}
    data_source = "benchmark"
    
    if creds:
        try:
            # YouTube Analytics pour récupérer les vues par heure
            analytics = googleapiclient.discovery.build(
                "youtubeAnalytics", "v2",
                credentials=creds,
                cache_discovery=False
            )
            
            # Récupérer l'ID de la chaîne
            youtube = googleapiclient.discovery.build(
                "youtube", "v3", credentials=creds, cache_discovery=False
            )
            channel_info = youtube.channels().list(part="id", mine=True).execute()
            channel_id = channel_info["items"][0]["id"] if channel_info.get("items") else None
            
            if channel_id:
                # Requête sur les 90 derniers jours pour avoir suffisamment de données
                end_date = datetime.date.today().isoformat()
                start_date = (datetime.date.today() - datetime.timedelta(days=90)).isoformat()
                
                response = analytics.reports().query(
                    ids=f"channel=={channel_id}",
                    startDate=start_date,
                    endDate=end_date,
                    metrics="views",
                    dimensions="hour",
                    sort="-views"
                ).execute()
                
                rows = response.get("rows", [])
                if rows and len(rows) >= 5:
                    data_source = "youtube_analytics"
                    total_views = sum(r[1] for r in rows)
                    for row in rows:
                        hour = int(row[0])
                        views = int(row[1])
                        # Score normalisé sur 100
                        score = round((views / total_views) * 100 * len(rows)) if total_views > 0 else 0
                        hourly_scores[hour] = score
                    print(f"[BEST_TIME] Données YouTube Analytics récupérées pour {channel_name} ({len(rows)} heures)")
                else:
                    print(f"[BEST_TIME] Pas assez de données YouTube Analytics ({len(rows)} lignes), utilisation du benchmark")
        except Exception as e:
            print(f"[BEST_TIME] Erreur YouTube Analytics : {e} — Utilisation du benchmark")
    
    # Fallback sur les benchmarks sectoriels
    if not hourly_scores:
        niche = "Dark Motivation"  # Par défaut
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT niche FROM channels WHERE channel_name=%s", (channel_name,))
        row = c.fetchone()
        conn.close()
        if row:
            niche = row[0]
        
        benchmarks = SECTOR_BENCHMARKS.get(niche, SECTOR_BENCHMARKS["Dark Motivation"])
        for b in benchmarks:
            hourly_scores[b["hour"]] = b["score"]
        print(f"[BEST_TIME] Benchmark sectoriel '{niche}' utilisé pour {channel_name}")
    
    # Trouver la meilleure heure
    best_hour = max(hourly_scores, key=hourly_scores.get)
    best_score = hourly_scores[best_hour]
    
    print(f"[BEST_TIME] Meilleure heure pour {channel_name}: {best_hour:02d}h00 (score: {best_score}) [source: {data_source}]")
    
    # Sauvegarder dans la DB
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("""
        UPDATE channels 
        SET best_post_hour=%s, best_post_source=%s, best_post_updated=CURRENT_TIMESTAMP
        WHERE channel_name=%s
    """, (best_hour, data_source, channel_name))
    c.execute("""
        INSERT INTO logs (channel_name, action, status, details)
        VALUES (%s, 'BEST_TIME_ANALYSIS', 'SUCCESS', %s)
    """, (channel_name, f"Meilleure heure: {best_hour:02d}h00 (score:{best_score}, source:{data_source})"))
    conn.commit()
    conn.close()
    
    return best_hour, best_score, data_source

def get_optimal_publish_time(channel_name):
    """
    Retourne l'heure de publication calculée = meilleure_heure - 30 minutes.
    """
    conn = get_db_connection()
    c = conn.cursor()
    c.execute(
        "SELECT best_post_hour, best_post_updated FROM channels WHERE channel_name=%s",
        (channel_name,)
    )
    row = c.fetchone()
    conn.close()
    
    should_refresh = True
    if row and row[0] is not None and row[1] is not None:
        try:
            last_update = datetime.datetime.strptime(row[1][:19], "%Y-%m-%d %H:%M:%S")
            if (datetime.datetime.now() - last_update).days < 7:
                should_refresh = False
        except:
            pass
    
    if should_refresh:
        best_hour, _, _ = analyze_audience_activity(channel_name)
    else:
        best_hour = row[0]
        print(f"[BEST_TIME] Heure en cache pour {channel_name}: {best_hour:02d}h00")
    
    # Publication 30 minutes avant
    best_dt = datetime.datetime.now().replace(hour=best_hour, minute=0, second=0, microsecond=0)
    publish_dt = best_dt - datetime.timedelta(minutes=30)
    
    return publish_dt.strftime("%H:%M"), best_hour

if __name__ == "__main__":
    for ch in ["Beyond Human", "NextMind"]:
        publish_time, best_hour = get_optimal_publish_time(ch)
        print(f"  -> {ch}: publier a {publish_time} (pic audience a {best_hour:02d}h00)")
