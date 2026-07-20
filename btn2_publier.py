#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BOUTON 2 — PUBLIER SUR YOUTUBE
================================
Lit la vidéo préparée par le Bouton 1 (video_prete.txt)
et la publie sur @aura.mindset27 via OAuth2.

Scopes requis (cochés dans Google Cloud Console) :
  - youtube.upload
  - youtube
  - youtube.readonly
  - youtube.force-ssl
  - yt-analytics.readonly
"""
import sys, os, json, time
sys.stdout.reconfigure(encoding='utf-8')

# ─── CONFIGURATION ──────────────────────────────────────────────────────────
BASE_DIR    = r"C:\Users\Onel Bat\Desktop\Aura_Mindset"
TOKEN_FILE  = os.path.join(BASE_DIR, "youtube_token.json")
CLIENT_FILE = os.path.join(BASE_DIR, "oauth_client.json")
READY_FILE  = os.path.join(BASE_DIR, "video_prete.txt")
CATEGORY_ID = "22"   # Personnes et blogs
PRIVACY     = "public"

# Scopes correspondant aux autorisations cochées dans la Console Google Cloud
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]

TAGS = [
    "motivation", "mindset", "shorts", "AuraMindset",
    "discipline", "ambition", "motivationfrancaise",
    "succes", "mentalite", "2026", "darkMotivation",
    "developpementpersonnel"
]

def log(msg):
    print(f"  [{time.strftime('%H:%M:%S')}] {msg}", flush=True)

# ─── AUTHENTIFICATION OAuth2 ─────────────────────────────────────────────────
def get_credentials():
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request

    creds = None

    # Charger token existant
    if os.path.exists(TOKEN_FILE):
        try:
            creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
        except Exception as e:
            log(f"Token existant invalide ({e}), réauthentification...")
            creds = None

    # Rafraîchir si expiré
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            with open(TOKEN_FILE, "w") as f:
                f.write(creds.to_json())
            log("Token rafraîchi automatiquement.")
            return creds
        except Exception as e:
            log(f"Rafraîchissement échoué ({e}), réauthentification...")
            creds = None

    # Nouveau flux OAuth2
    if not creds or not creds.valid:
        if not os.path.exists(CLIENT_FILE):
            raise FileNotFoundError(
                f"Fichier oauth_client.json introuvable dans {BASE_DIR}"
            )
        log("Ouverture du navigateur pour autorisation Google...")
        flow  = InstalledAppFlow.from_client_secrets_file(CLIENT_FILE, SCOPES)
        creds = flow.run_local_server(port=0, prompt="consent")
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
        log("✅ Token sauvegardé — plus besoin de se reconnecter.")

    return creds

# ─── UPLOAD YOUTUBE ──────────────────────────────────────────────────────────
def upload_video(video_file, title, desc):
    import googleapiclient.discovery
    import googleapiclient.http

    creds   = get_credentials()
    youtube = googleapiclient.discovery.build(
        "youtube", "v3",
        credentials=creds,
        cache_discovery=False
    )

    # Description ≤ 99 caractères (limite YouTube)
    desc_court = desc[:99]

    body = {
        "snippet": {
            "title":                title,
            "description":         desc_court,
            "tags":                TAGS,
            "categoryId":          CATEGORY_ID,
            "defaultLanguage":     "fr",
            "defaultAudioLanguage":"fr",
        },
        "status": {
            "privacyStatus":            PRIVACY,
            "selfDeclaredMadeForKids":  False,
            "madeForKids":              False,
        }
    }

    size_mb = os.path.getsize(video_file) / (1024 * 1024)
    log(f"Fichier   : {os.path.basename(video_file)} ({size_mb:.1f} MB)")
    log(f"Titre     : {title[:55]}...")
    log(f"Desc      : {desc_court} ({len(desc_court)} chars)")
    log(f"Tags      : {', '.join(TAGS[:5])}...")
    log(f"Visibilité: {PRIVACY}")
    print()

    media   = googleapiclient.http.MediaFileUpload(
        video_file,
        mimetype="video/mp4",
        resumable=True,
        chunksize=2 * 1024 * 1024  # chunks de 2 MB
    )
    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media
    )

    response = None
    start    = time.time()
    while response is None:
        status, response = request.next_chunk()
        if status:
            pct     = int(status.progress() * 100)
            elapsed = int(time.time() - start)
            print(f"    Upload : {pct}% — {elapsed}s", end="\r")

    vid_id = response["id"]
    print()
    log(f"✅ PUBLIÉE ! https://youtube.com/shorts/{vid_id}")
    return vid_id

# ─── MAIN ────────────────────────────────────────────────────────────────────
def main():
    print("\n" + "=" * 55)
    print("  🚀  AURA MINDSET — PUBLICATION YOUTUBE")
    print(f"  {time.strftime('%d/%m/%Y %H:%M')}")
    print("=" * 55 + "\n")

    # Vérifier qu'une vidéo est prête
    if not os.path.exists(READY_FILE):
        print("  ❌  Aucune vidéo en attente de publication !")
        print("       Lance d'abord  🎬 CREER VIDEO")
        input("\nAppuie sur Entrée pour fermer...")
        return

    # Lire les infos de la vidéo
    try:
        with open(READY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print(f"  ❌  Impossible de lire video_prete.txt : {e}")
        input("\nAppuie sur Entrée pour fermer...")
        return

    video_file = data.get("video", "")
    title      = data.get("title", "Aura Mindset 🔥 #motivation #shorts")
    desc       = data.get("desc",  "🔥 Aura Mindset #AuraMindset #motivation #shorts")
    created    = data.get("created", "?")

    if not os.path.exists(video_file):
        print(f"  ❌  Fichier vidéo introuvable :")
        print(f"       {video_file}")
        print("       Recrée une vidéo avec  🎬 CREER VIDEO")
        input("\nAppuie sur Entrée pour fermer...")
        return

    size_mb = os.path.getsize(video_file) / (1024 * 1024)
    print(f"  📁  Vidéo     : {os.path.basename(video_file)} ({size_mb:.1f} MB)")
    print(f"  📅  Créée le  : {created}")
    print(f"  📌  Titre     : {title[:50]}...")
    print()

    try:
        vid_id = upload_video(video_file, title, desc)

        # Supprimer le mémo après publication réussie
        os.remove(READY_FILE)

        print("\n" + "=" * 55)
        print("  ✅  PUBLICATION RÉUSSIE !")
        print(f"  🔗  https://youtube.com/shorts/{vid_id}")
        print(f"  📺  https://youtube.com/@aura.mindset27")
        print("=" * 55)

    except Exception as e:
        print(f"\n  ❌  ERREUR : {e}")
        import traceback
        traceback.print_exc()

    input("\nAppuie sur Entrée pour fermer...")

if __name__ == "__main__":
    main()
