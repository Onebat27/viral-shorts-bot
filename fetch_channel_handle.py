import urllib.request, json, sys, os
sys.stdout.reconfigure(encoding='utf-8')

key = os.environ.get("YOUTUBE_DATA_API_KEY", "")

# Fetch channel by handle
handle = 'aura.mindset27'
url = f'https://www.googleapis.com/youtube/v3/channels?part=snippet,statistics,brandingSettings&forHandle={handle}&key={key}'
req = urllib.request.urlopen(url, timeout=10)
data = json.loads(req.read())

if not data.get('items'):
    print("Aucune chaîne trouvée pour ce handle.")
    sys.exit(1)

item = data['items'][0]
snip = item['snippet']
stats = item.get('statistics', {})
cid = item['id']

print("=== CHAÎNE TROUVÉE ===")
print(f"ID       : {cid}")
print(f"Handle   : @{handle}")
print(f"Titre    : {snip['title']}")
print(f"Créé     : {snip['publishedAt']}")
print(f"Pays     : {snip.get('country', 'N/A')}")
print(f"Desc     : {snip.get('description', '')[:200]}")
print(f"Abonnés  : {stats.get('subscriberCount', 'N/A')}")
print(f"Vidéos   : {stats.get('videoCount', 'N/A')}")
print(f"Vues     : {stats.get('viewCount', 'N/A')}")

# Get uploads playlist
url2 = f'https://www.googleapis.com/youtube/v3/channels?part=contentDetails&id={cid}&key={key}'
req2 = urllib.request.urlopen(url2, timeout=10)
data2 = json.loads(req2.read())
uploads_id = data2['items'][0]['contentDetails']['relatedPlaylists']['uploads']

# Latest 5 videos
url3 = f'https://www.googleapis.com/youtube/v3/playlistItems?part=snippet&playlistId={uploads_id}&maxResults=5&key={key}'
req3 = urllib.request.urlopen(url3, timeout=10)
data3 = json.loads(req3.read())

print("\n=== DERNIÈRES PUBLICATIONS ===")
video_ids = []
for it in data3.get('items', []):
    s = it['snippet']
    vid = s['resourceId']['videoId']
    video_ids.append(vid)
    print(f"\nTitre  : {s['title']}")
    print(f"ID     : {vid}")
    print(f"Date   : {s['publishedAt']}")
    print(f"URL    : https://youtube.com/watch?v={vid}")

# Stats per video
if video_ids:
    ids_str = ','.join(video_ids)
    url4 = f'https://www.googleapis.com/youtube/v3/videos?part=statistics,contentDetails&id={ids_str}&key={key}'
    req4 = urllib.request.urlopen(url4, timeout=10)
    data4 = json.loads(req4.read())
    print("\n=== STATISTIQUES VIDÉOS ===")
    for it in data4.get('items', []):
        st = it.get('statistics', {})
        cd = it.get('contentDetails', {})
        print(f"ID {it['id']} | Vues: {st.get('viewCount','N/A')} | Likes: {st.get('likeCount','N/A')} | Commentaires: {st.get('commentCount','N/A')} | Durée: {cd.get('duration','N/A')}")
