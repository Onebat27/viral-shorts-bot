import urllib.request, json, sys, os
sys.stdout.reconfigure(encoding='utf-8')

key = os.environ.get("YOUTUBE_DATA_API_KEY", "")

channels = [
    ('UC9P60gEYFTi4TRd7BISCwWQ', 'AURA MINDSET (fr, blank desc)'),
    ('UCIpNHttyPDUUkhzuPsEj91g', 'Aura Mindset TV'),
    ('UCuGT5kGslbMQeRvslXMVRwQ', 'Aura Mindset (India)'),
    ('UCfDsF4IpcVQNXm9CV-A01pw', 'Mindset Aura'),
]

for cid, label in channels:
    url = f'https://www.googleapis.com/youtube/v3/channels?part=snippet,statistics,brandingSettings&id={cid}&key={key}'
    try:
        req = urllib.request.urlopen(url, timeout=10)
        data = json.loads(req.read())
        if data.get('items'):
            item = data['items'][0]
            snip = item['snippet']
            stats = item.get('statistics', {})
            print(f"=== {label} ===")
            print(f"ID       : {cid}")
            print(f"Titre    : {snip['title']}")
            print(f"Créé     : {snip['publishedAt']}")
            print(f"Desc     : {snip['description'][:120]}")
            print(f"Abonnés  : {stats.get('subscriberCount', 'N/A')}")
            print(f"Vidéos   : {stats.get('videoCount', 'N/A')}")
            print(f"Vues     : {stats.get('viewCount', 'N/A')}")
            print()
    except Exception as e:
        print(f"ERREUR {cid}: {e}")
