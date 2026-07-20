import urllib.request, json, sys, os
sys.stdout.reconfigure(encoding='utf-8')

key = os.environ.get("YOUTUBE_DATA_API_KEY", "")

# Check AURA MINDSET (UC9P60gEYFTi4TRd7BISCwWQ) - 95 videos but only 3 subs/172 views = likely the user's new channel
# Get latest videos
cid = 'UC9P60gEYFTi4TRd7BISCwWQ'

# Get uploads playlist
url = f'https://www.googleapis.com/youtube/v3/channels?part=contentDetails&id={cid}&key={key}'
req = urllib.request.urlopen(url, timeout=10)
data = json.loads(req.read())
uploads_id = data['items'][0]['contentDetails']['relatedPlaylists']['uploads']
print(f"Playlist uploads: {uploads_id}")

# Get latest 5 videos
url2 = f'https://www.googleapis.com/youtube/v3/playlistItems?part=snippet&playlistId={uploads_id}&maxResults=5&key={key}'
req2 = urllib.request.urlopen(url2, timeout=10)
data2 = json.loads(req2.read())

print("\n=== DERNIÈRES PUBLICATIONS ===")
video_ids = []
for item in data2.get('items', []):
    snip = item['snippet']
    vid_id = snip['resourceId']['videoId']
    video_ids.append(vid_id)
    print(f"\nTitre    : {snip['title']}")
    print(f"ID       : {vid_id}")
    print(f"Publié   : {snip['publishedAt']}")
    print(f"URL      : https://youtube.com/watch?v={vid_id}")

# Get stats for these videos
if video_ids:
    ids_str = ','.join(video_ids)
    url3 = f'https://www.googleapis.com/youtube/v3/videos?part=statistics,contentDetails&id={ids_str}&key={key}'
    req3 = urllib.request.urlopen(url3, timeout=10)
    data3 = json.loads(req3.read())
    print("\n=== STATISTIQUES VIDÉOS ===")
    for item in data3.get('items', []):
        stats = item.get('statistics', {})
        details = item.get('contentDetails', {})
        print(f"\nID: {item['id']}")
        print(f"  Vues     : {stats.get('viewCount', 'N/A')}")
        print(f"  Likes    : {stats.get('likeCount', 'N/A')}")
        print(f"  Durée    : {details.get('duration', 'N/A')}")
