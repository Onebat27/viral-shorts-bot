import urllib.request, json, sys, os
sys.stdout.reconfigure(encoding='utf-8')

key = os.environ.get("YOUTUBE_DATA_API_KEY", "")
cid = 'UCwNpj0Zw_ACPUzYaBjfznqg'
uploads_id = 'UUwNpj0Zw_ACPUzYaBjfznqg'

# Fetch ALL videos
all_videos = []
next_page = None
while True:
    url = f'https://www.googleapis.com/youtube/v3/playlistItems?part=snippet&playlistId={uploads_id}&maxResults=50&key={key}'
    if next_page:
        url += f'&pageToken={next_page}'
    req = urllib.request.urlopen(url, timeout=15)
    data = json.loads(req.read())
    for it in data.get('items', []):
        s = it['snippet']
        all_videos.append({
            'id': s['resourceId']['videoId'],
            'title': s['title'],
            'date': s['publishedAt'],
        })
    next_page = data.get('nextPageToken')
    if not next_page:
        break

print(f"Total vidéos trouvées: {len(all_videos)}")

# Fetch stats in batches of 50
all_stats = {}
for i in range(0, len(all_videos), 50):
    batch = all_videos[i:i+50]
    ids_str = ','.join(v['id'] for v in batch)
    url2 = f'https://www.googleapis.com/youtube/v3/videos?part=statistics,contentDetails&id={ids_str}&key={key}'
    req2 = urllib.request.urlopen(url2, timeout=15)
    data2 = json.loads(req2.read())
    for it in data2.get('items', []):
        all_stats[it['id']] = {
            'views': int(it['statistics'].get('viewCount', 0)),
            'likes': int(it['statistics'].get('likeCount', 0)),
            'comments': int(it['statistics'].get('commentCount', 0)),
            'duration': it['contentDetails'].get('duration', ''),
        }

# Merge and sort by views
for v in all_videos:
    st = all_stats.get(v['id'], {})
    v['views'] = st.get('views', 0)
    v['likes'] = st.get('likes', 0)
    v['comments'] = st.get('comments', 0)
    v['duration'] = st.get('duration', '')

# Top 10 by views
top10 = sorted(all_videos, key=lambda x: x['views'], reverse=True)[:10]
print("\n=== TOP 10 VIDÉOS (par vues) ===")
for i, v in enumerate(top10, 1):
    print(f"{i}. [{v['views']} vues | {v['likes']} likes | {v['comments']} coms] {v['title']}")
    print(f"   Durée: {v['duration']} | Date: {v['date'][:10]} | https://youtube.com/watch?v={v['id']}")

# Stats globales
total_views = sum(v['views'] for v in all_videos)
total_likes = sum(v['likes'] for v in all_videos)
avg_views = total_views / len(all_videos) if all_videos else 0
videos_over_100 = len([v for v in all_videos if v['views'] >= 100])
videos_over_500 = len([v for v in all_videos if v['views'] >= 500])

print(f"\n=== RÉSUMÉ GLOBAL ===")
print(f"Total vidéos    : {len(all_videos)}")
print(f"Vues totales    : {total_views}")
print(f"Likes totaux    : {total_likes}")
print(f"Moy. vues/vidéo : {avg_views:.1f}")
print(f"Vidéos > 100 v  : {videos_over_100}")
print(f"Vidéos > 500 v  : {videos_over_500}")

# Analyse durées
shorts = [v for v in all_videos if 'PT' in v['duration'] and 'M' not in v['duration']]
longs = [v for v in all_videos if 'M' in v.get('duration', '')]
shorts_avg = sum(v['views'] for v in shorts) / len(shorts) if shorts else 0
longs_avg = sum(v['views'] for v in longs) / len(longs) if longs else 0
print(f"\nShorts (<60s)   : {len(shorts)} vidéos | moy: {shorts_avg:.0f} vues")
print(f"Longs  (>60s)   : {len(longs)} vidéos | moy: {longs_avg:.0f} vues")

# Flop zone
flops = [v for v in all_videos if v['views'] <= 5]
print(f"Vidéos < 5 vues : {len(flops)}")

# Publication frequency
dates = sorted([v['date'][:10] for v in all_videos])
print(f"\nPremière vidéo  : {dates[0]}")
print(f"Dernière vidéo  : {dates[-1]}")

# Best engagement ratio
engaged = [(v, v['likes']/v['views']*100 if v['views'] > 20 else 0) for v in all_videos]
best_engaged = sorted(engaged, key=lambda x: x[1], reverse=True)[:5]
print("\n=== TOP 5 ENGAGEMENT (likes/vues %) ===")
for v, ratio in best_engaged:
    print(f"  {ratio:.1f}% | {v['views']} vues | {v['title'][:60]}")
