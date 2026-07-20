import os
import sys
import time
import json
import urllib.request
import urllib.parse

sys.stdout.reconfigure(encoding='utf-8')

# ─────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────
SHOTSTACK_API_KEY  = "C1p3pXey8Mu3fx5xtSMNFf4JiYHrXYkKThs1pVyW"
INGEST_BASE        = "https://api.shotstack.io/ingest/stage"
EDIT_BASE          = "https://api.shotstack.io/edit/stage"

BROLLS_DIR = r"C:\Users\Onel Bat\Desktop\Aura_Mindset\Script2_Brolls"
AUDIO_FILE = r"C:\Users\Onel Bat\Desktop\Aura_Mindset\voix_off_le_poids_du_silence.mp3"
OUTPUT_FILE = r"C:\Users\Onel Bat\Desktop\Aura_Mindset\le_poids_du_silence_FINAL.mp4"

# Plan de montage (scene3 manquante → remplacée par scene1)
CLIPS_PLAN = [
    {"file": "scene1_lion.mp4",      "start": 0,  "length": 4},
    {"file": "scene2_pluie.mp4",     "start": 4,  "length": 6},
    {"file": "scene1_lion.mp4",      "start": 10, "length": 6},  # Remplace scene3
    {"file": "scene4_voiture.mp4",   "start": 16, "length": 6},
    {"file": "scene5_silhouette.mp4","start": 22, "length": 8},
]

# Sous-titres synchronisés avec le script
SUBTITLES = [
    {"text": "Ils riront de tes ambitions.",               "start": 0.0,  "length": 3.5},
    {"text": "Ils te diront que tu vises trop haut.",      "start": 3.5,  "length": 3.5},
    {"text": "Que tu devrais être réaliste.",              "start": 7.0,  "length": 3.0},
    {"text": "Ne discute pas. Ne te justifie jamais.",     "start": 10.0, "length": 4.0},
    {"text": "Laisse ton succès faire tout le bruit.",     "start": 14.0, "length": 4.0},
    {"text": "Travaille dans le silence.",                 "start": 18.0, "length": 3.5},
    {"text": "Et disparais jusqu'à ce que tu sois\nintouchable.", "start": 21.5, "length": 6.5},
]

# ─────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────
def shotstack_request(method, endpoint, body=None):
    url = endpoint
    data = json.dumps(body).encode("utf-8") if body else None
    req = urllib.request.Request(
        url, data=data, method=method,
        headers={
            "x-api-key":    SHOTSTACK_API_KEY,
            "Content-Type": "application/json",
            "Accept":       "application/json",
        }
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8")
        print(f"\n[HTTPError] {e.code} : {e.reason}")
        print(f"[Details] {error_body}")
        if body:
            print(f"[Payload] {json.dumps(body, indent=2)}")
        raise

def upload_file(filepath, mime_type="video/mp4"):
    """Upload un fichier local via l'API Ingest Shotstack et retourne son URL source."""
    filename = os.path.basename(filepath)
    filesize = os.path.getsize(filepath)
    print(f"  → Demande d'URL signée pour : {filename} ({filesize // 1024} KB)...")

    # Étape 1 : POST sans body pour obtenir l'URL signée + source ID
    req = urllib.request.Request(
        f"{INGEST_BASE}/upload",
        method="POST",
        headers={
            "x-api-key": SHOTSTACK_API_KEY,
            "Accept": "application/json",
            "Content-Length": "0",
        }
    )
    with urllib.request.urlopen(req) as resp:
        resp_data = json.loads(resp.read().decode("utf-8"))

    signed_url = resp_data["data"]["attributes"]["url"]
    source_id  = resp_data["data"]["id"]
    print(f"  ✓ URL signée obtenue. Source ID : {source_id}")

    # Étape 2 : PUT le fichier brut vers l'URL signée
    with open(filepath, "rb") as f:
        file_data = f.read()

    put_req = urllib.request.Request(
        signed_url, data=file_data, method="PUT",
        headers={"Content-Type": mime_type}
    )
    with urllib.request.urlopen(put_req) as r:
        print(f"  ✓ Fichier envoyé (HTTP {r.status})")

    # Étape 3 : Attendre que Shotstack traite le fichier (status → "ready")
    print(f"  ⏳ Attente du traitement Shotstack...")
    for attempt in range(40):
        time.sleep(5)
        status_req = urllib.request.Request(
            f"{INGEST_BASE}/sources/{source_id}",
            headers={"x-api-key": SHOTSTACK_API_KEY, "Accept": "application/json"}
        )
        with urllib.request.urlopen(status_req) as sr:
            status_data = json.loads(sr.read().decode("utf-8"))
        status = status_data["data"]["attributes"]["status"]
        print(f"    [{attempt+1}] {filename} → {status}")
        if status == "ready":
            src_url = status_data["data"]["attributes"]["source"]
            print(f"  ✓ Source prête : {src_url}")
            return src_url
        elif status == "failed":
            raise Exception(f"Shotstack a refusé le fichier : {filename}")
    raise Exception(f"Timeout : {filename} non traité.")



def build_timeline(video_urls, audio_url):
    """Construit le payload JSON pour Shotstack."""

    # Piste vidéo
    video_clips = []
    for i, clip_plan in enumerate(CLIPS_PLAN):
        url_key = clip_plan["file"]
        src_url = video_urls[url_key]
        clip = {
            "asset": {
                "type": "video",
                "src":  src_url,
                "trim": 0,
                "volume": 0,  # On coupe le son des b-rolls
            },
            "start":  clip_plan["start"],
            "length": clip_plan["length"],
            "fit":    "cover",
            "transition": {
                "in":  "fade",
                "out": "fade"
            }
        }
        video_clips.append(clip)

    # Piste audio (voix off)
    audio_clip = {
        "asset": {
            "type": "audio",
            "src":  audio_url,
        },
        "start":  0,
        "length": 30,
    }

    # Piste sous-titres
    subtitle_clips = []
    for sub in SUBTITLES:
        clip = {
            "asset": {
                "type":     "html",
                "html":     f"<p>{sub['text']}</p>",
                "css":      "p { font-family: 'Montserrat', sans-serif; font-weight: 900; font-size: 62px; color: #FFFFFF; text-align: center; text-shadow: 3px 3px 8px rgba(0,0,0,0.9); line-height: 1.3; }",
                "width":    960,
                "height":   400,
            },
            "start":    sub["start"],
            "length":   sub["length"],
            "position": "bottom",
            "offset":   {"y": 0.15},
        }
        subtitle_clips.append(clip)

    return {
        "timeline": {
            "background": "#000000",
            "tracks": [
                {"clips": subtitle_clips},
                {"clips": [audio_clip]},
                {"clips": video_clips},
            ]
        },
        "output": {
            "format":     "mp4",
            "resolution": "hd",
            "aspectRatio": "9:16",
            "fps": 30,
        }
    }


def render_video(timeline_payload):
    """Envoie le render et attend le résultat."""
    print("\n🎬 Envoi du render à Shotstack...")
    try:
        resp = shotstack_request("POST", f"{EDIT_BASE}/render", timeline_payload)
    except urllib.error.HTTPError as e:
        print(f"Erreur HTTP {e.code}: {e.reason}")
        print("Détails :", e.read().decode("utf-8"))
        print("Payload envoyé :", json.dumps(timeline_payload, indent=2))
        raise

    render_id = resp["response"]["id"]
    print(f"  → Render ID : {render_id}")

    print("  ⏳ Rendu en cours (peut prendre 1-3 minutes)...")
    for attempt in range(60):
        time.sleep(6)
        status_resp = shotstack_request("GET", f"{EDIT_BASE}/render/{render_id}")
        status = status_resp["response"]["status"]
        print(f"  [{attempt+1}/60] Statut : {status}")

        if status == "done":
            url = status_resp["response"]["url"]
            print(f"\n✅ Rendu terminé ! URL : {url}")
            return url
        elif status == "failed":
            error = status_resp["response"].get("error", "Erreur inconnue")
            raise Exception(f"Rendu échoué : {error}")

    raise Exception("Timeout : le rendu a pris trop de temps.")


def download_video(url, output_path):
    print(f"\n⬇️  Téléchargement de la vidéo finale...")
    urllib.request.urlretrieve(url, output_path)
    print(f"✅ Vidéo sauvegardée : {output_path}")


# ─────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────
def main():
    print("=" * 50)
    print("  PIPELINE SHOTSTACK — Le Poids du Silence")
    print("=" * 50)

    # 1. Upload les vidéos
    print("\n📤 ÉTAPE 1/3 : Upload des fichiers vers Shotstack...")
    uploaded_videos = {}
    unique_files = list({c["file"] for c in CLIPS_PLAN})  # Évite les doublons

    for filename in unique_files:
        filepath = os.path.join(BROLLS_DIR, filename)
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Fichier introuvable : {filepath}")
        url = upload_file(filepath, "video/mp4")
        uploaded_videos[filename] = url

    # 2. Upload l'audio
    print(f"\n📤 Upload de la voix off...")
    if not os.path.exists(AUDIO_FILE):
        raise FileNotFoundError(f"Audio introuvable : {AUDIO_FILE}")
    audio_url = upload_file(AUDIO_FILE, "audio/mpeg")

    # 3. Build + render
    print("\n🔧 ÉTAPE 2/3 : Construction de la timeline...")
    payload = build_timeline(uploaded_videos, audio_url)
    print("  ✓ Timeline construite.")

    print("\n🚀 ÉTAPE 3/3 : Rendu vidéo...")
    final_url = render_video(payload)

    # 4. Télécharger
    download_video(final_url, OUTPUT_FILE)

    print("\n" + "=" * 50)
    print("  PIPELINE TERMINÉ AVEC SUCCÈS !")
    print(f"  Fichier : {OUTPUT_FILE}")
    print("=" * 50)


if __name__ == "__main__":
    main()
