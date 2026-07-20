import os
import sys
import isodate
from googleapiclient.discovery import build

def get_latest_short_public_stats(api_key, channel_name="Aura Mindset"):
    print(f"Connexion à l'API YouTube avec la clé fournie...")
    youtube = build('youtube', 'v3', developerKey=api_key)
    
    # 1. Rechercher la chaîne pour trouver son ID
    print(f"Recherche de la chaîne : {channel_name}...")
    search_response = youtube.search().list(
        q=channel_name,
        type='channel',
        part='id,snippet',
        maxResults=1
    ).execute()
    
    if not search_response.get('items'):
        print(f"Impossible de trouver la chaîne '{channel_name}'.")
        return
        
    channel_id = search_response['items'][0]['id']['channelId']
    channel_title = search_response['items'][0]['snippet']['title']
    print(f"Chaîne trouvée : {channel_title} (ID: {channel_id})")
    
    # 2. Obtenir la playlist des vidéos envoyées ("uploads")
    channels_response = youtube.channels().list(
        id=channel_id,
        part='contentDetails'
    ).execute()
    
    uploads_playlist_id = channels_response['items'][0]['contentDetails']['relatedPlaylists']['uploads']
    
    # 3. Récupérer les dernières vidéos
    print("Récupération des dernières vidéos...")
    playlistitems_response = youtube.playlistItems().list(
        playlistId=uploads_playlist_id,
        part='snippet,contentDetails',
        maxResults=50
    ).execute()
    
    video_ids = [item['contentDetails']['videoId'] for item in playlistitems_response.get('items', [])]
    
    if not video_ids:
        print("Aucune vidéo trouvée sur cette chaîne.")
        return
        
    # 4. Récupérer les détails des vidéos pour trouver un Short (< 61 sec) et avoir les stats
    videos_response = youtube.videos().list(
        id=','.join(video_ids),
        part='snippet,contentDetails,statistics'
    ).execute()
    
    latest_short = None
    for video in videos_response.get('items', []):
        duration_iso = video['contentDetails']['duration']
        duration = isodate.parse_duration(duration_iso)
        if duration.total_seconds() <= 61:
            latest_short = video
            break
            
    if not latest_short:
        print("Aucun Short trouvé parmi les 50 dernières vidéos.")
        return
        
    # 5. Afficher les statistiques publiques
    snippet = latest_short['snippet']
    statistics = latest_short['statistics']
    
    title = snippet['title']
    video_id = latest_short['id']
    published_at = snippet['publishedAt']
    
    views = statistics.get('viewCount', '0')
    likes = statistics.get('likeCount', '0')
    comments = statistics.get('commentCount', '0')
    
    print("\n" + "="*40)
    print("STATISTIQUES PUBLIQUES DU DERNIER SHORT")
    print("="*40)
    print(f"Titre : {title}")
    print(f"Lien  : https://www.youtube.com/shorts/{video_id}")
    print(f"Date  : {published_at[:10]}")
    print("-" * 40)
    print(f"Vues        : {int(views):,}".replace(',', ' '))
    print(f"Likes       : {int(likes):,}".replace(',', ' '))
    print(f"Commentaires: {int(comments):,}".replace(',', ' '))
    print("="*40)
    print("\n(Note : La durée de visionnage, la rétention et le CTR nécessitent une authentification OAuth complète via YouTube Analytics API et ne sont pas accessibles avec une simple clé API publique).")

if __name__ == '__main__':
    # Force l'encodage UTF-8 pour la console Windows afin d'éviter les erreurs Unicode
    sys.stdout.reconfigure(encoding='utf-8')
    
    # On lit la clé API depuis un fichier texte
    key_file = 'api_key.txt'
    if not os.path.exists(key_file):
        print(f"ERREUR : Le fichier '{key_file}' est introuvable.")
        print("Veuillez créer ce fichier et y coller votre clé API YouTube.")
        sys.exit(1)
        
    with open(key_file, 'r') as f:
        API_KEY = f.read().strip()
        
    if not API_KEY:
        print("ERREUR : La clé API est vide.")
        sys.exit(1)
        
    get_latest_short_public_stats(API_KEY)
