import os
import sys
import json
from googleapiclient.discovery import build

def get_last_10_videos(api_key, ref_video_id):
    youtube = build('youtube', 'v3', developerKey=api_key)
    
    # 1. Obtenir le channelId à partir de la vidéo de référence
    vid_res = youtube.videos().list(id=ref_video_id, part='snippet').execute()
    if not vid_res.get('items'):
        print(json.dumps({"error": "Video de reference introuvable"}))
        return
        
    channel_id = vid_res['items'][0]['snippet']['channelId']
    
    # 2. Obtenir l'ID de la playlist des uploads
    chan_res = youtube.channels().list(id=channel_id, part='contentDetails').execute()
    uploads_playlist_id = chan_res['items'][0]['contentDetails']['relatedPlaylists']['uploads']
    
    # 3. Récupérer les 10 dernières vidéos
    pl_res = youtube.playlistItems().list(
        playlistId=uploads_playlist_id,
        part='contentDetails',
        maxResults=10
    ).execute()
    
    video_ids = [item['contentDetails']['videoId'] for item in pl_res.get('items', [])]
    
    # 4. Obtenir les stats
    stats_res = youtube.videos().list(
        id=','.join(video_ids),
        part='snippet,statistics'
    ).execute()
    
    results = []
    # Les résultats peuvent ne pas être dans l'ordre chronologique exact de la requête list, on les trie
    for video in stats_res.get('items', []):
        snippet = video['snippet']
        statistics = video['statistics']
        
        results.append({
            'title': snippet['title'],
            'publishedAt': snippet['publishedAt'],
            'views': int(statistics.get('viewCount', 0)),
            'likes': int(statistics.get('likeCount', 0)),
            'comments': int(statistics.get('commentCount', 0)),
            'id': video['id']
        })
        
    # Trier par date décroissante
    results.sort(key=lambda x: x['publishedAt'], reverse=True)
    
    print(json.dumps(results, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    key_file = 'api_key.txt'
    if not os.path.exists(key_file):
        print(json.dumps({"error": "api_key.txt not found"}))
        sys.exit(1)
        
    with open(key_file, 'r') as f:
        API_KEY = f.read().strip()
        
    get_last_10_videos(API_KEY, "H8qLc6iRzlQ")
