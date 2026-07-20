import os
import sys
from googleapiclient.discovery import build

def get_video_stats(api_key, video_id):
    print(f"Connexion à l'API YouTube avec la clé fournie...")
    youtube = build('youtube', 'v3', developerKey=api_key)
    
    print(f"Récupération des données pour la vidéo ID: {video_id}...")
    videos_response = youtube.videos().list(
        id=video_id,
        part='snippet,statistics'
    ).execute()
    
    if not videos_response.get('items'):
        print(f"Impossible de trouver la vidéo avec l'ID '{video_id}'.")
        return
        
    video = videos_response['items'][0]
    
    snippet = video['snippet']
    statistics = video['statistics']
    
    title = snippet['title']
    channel_title = snippet['channelTitle']
    published_at = snippet['publishedAt']
    
    views = statistics.get('viewCount', '0')
    likes = statistics.get('likeCount', '0')
    comments = statistics.get('commentCount', '0')
    
    print("\n" + "="*40)
    print("STATISTIQUES PUBLIQUES DE LA VIDÉO")
    print("="*40)
    print(f"Chaîne : {channel_title}")
    print(f"Titre  : {title}")
    print(f"Lien   : https://www.youtube.com/shorts/{video_id}")
    print(f"Date   : {published_at[:10]}")
    print("-" * 40)
    print(f"Vues        : {int(views):,}".replace(',', ' '))
    print(f"Likes       : {int(likes):,}".replace(',', ' '))
    print(f"Commentaires: {int(comments):,}".replace(',', ' '))
    print("="*40)

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    key_file = 'api_key.txt'
    if not os.path.exists(key_file):
        print(f"ERREUR : Le fichier '{key_file}' est introuvable.")
        sys.exit(1)
        
    with open(key_file, 'r') as f:
        API_KEY = f.read().strip()
        
    if not API_KEY:
        print("ERREUR : La clé API est vide.")
        sys.exit(1)
        
    # ID de la vidéo fournie par l'utilisateur
    VIDEO_ID = "H8qLc6iRzlQ"
    get_video_stats(API_KEY, VIDEO_ID)
