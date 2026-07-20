import os
import datetime
import googleapiclient.discovery
from google.oauth2.credentials import Credentials
import json
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from db_connection import get_db_connection

CHANNELS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "channels")

def get_credentials(channel_name):
    token_file = os.path.join(CHANNELS_DIR, channel_name, "token.json")
    if os.path.exists(token_file):
        # On charge simplement le token existant, on suppose qu'il est géré ailleurs s'il expire
        return Credentials.from_authorized_user_file(token_file)
    return None

def update_analytics():
    """Met à jour les statistiques des vidéos via YouTube Data API et vérifie la maturité."""
    conn = get_db_connection()
    c = conn.cursor()
    
    # 1. Mise à jour des stats pour chaque vidéo
    c.execute("SELECT video_id, channel_name FROM videos")
    videos = c.fetchall()
    
    # Regrouper par chaîne
    channels_videos = {}
    for vid, cname in videos:
        channels_videos.setdefault(cname, []).append(vid)
        
    for channel_name, vids in channels_videos.items():
        creds = get_credentials(channel_name)
        if not creds:
            print(f"[ANALYTICS] Pas de token pour {channel_name}, skip.")
            continue
            
        try:
            youtube = googleapiclient.discovery.build("youtube", "v3", credentials=creds, cache_discovery=False)
            
            # API YouTube limite à 50 IDs par requête
            for i in range(0, len(vids), 50):
                batch = vids[i:i+50]
                request = youtube.videos().list(
                    part="statistics",
                    id=",".join(batch)
                )
                response = request.execute()
                
                for item in response.get("items", []):
                    vid_id = item["id"]
                    stats = item.get("statistics", {})
                    views = int(stats.get("viewCount", 0))
                    likes = int(stats.get("likeCount", 0))
                    comments = int(stats.get("commentCount", 0))
                    
                    # Pour la rétention et les abonnés par vidéo, l'API Data classique ne les donne pas.
                    # On stocke les vues, likes et commentaires réels.
                    c.execute("""
                        UPDATE analytics 
                        SET views = %s, likes = %s, comments = %s, updated_at = CURRENT_TIMESTAMP
                        WHERE video_id = %s
                    """, (views, likes, comments, vid_id))
                    
        except Exception as e:
            print(f"[ANALYTICS] Erreur MAJ {channel_name}: {e}")

    # 2. Vérification de la maturité
    c.execute("SELECT channel_name FROM channels WHERE maturity = 'exploration'")
    exploration_channels = c.fetchall()
    
    for (channel_name,) in exploration_channels:
        # Vérifier si > 20 vidéos
        c.execute("SELECT count(*), min(published_at) FROM videos WHERE channel_name = %s", (channel_name,))
        row = c.fetchone()
        if row and row[0] >= 20:
            count = row[0]
            first_pub = row[1]
            if first_pub:
                # Si first_pub est déjà un objet datetime, on ne le strptime pas
                if isinstance(first_pub, str):
                    first_pub_date = datetime.datetime.strptime(first_pub[:19], "%Y-%m-%d %H:%M:%S")
                else:
                    first_pub_date = first_pub
                days_active = (datetime.datetime.now() - first_pub_date).days
                if days_active >= 30:
                    # Bascule en exploitation
                    c.execute("UPDATE channels SET maturity = 'exploitation' WHERE channel_name = %s", (channel_name,))
                    c.execute("INSERT INTO logs (channel_name, action, status, details) VALUES (%s, %s, %s, %s)",
                              (channel_name, "MATURITY_UPDATE", "SUCCESS", f"Passage en exploitation ({count} vidéos, {days_active} jours)"))
                    print(f"[ANALYTICS] Chaîne {channel_name} passée en mode EXPLOITATION !")

    conn.commit()
    conn.close()

if __name__ == "__main__":
    print("[ANALYTICS] Lancement de la mise à jour des statistiques...")
    update_analytics()
    print("[ANALYTICS] Terminé.")
