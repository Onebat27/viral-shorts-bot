#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Publication automatique YouTube — Aura Mindset
Utilise OAuth2 pour uploader la vidéo sur la chaîne @aura.mindset27

ÉTAPES :
1. Lance ce script une première fois -> il génère un lien d'autorisation
2. Ouvre le lien dans ton navigateur -> connecte-toi avec ton compte YouTube
3. Copie le code de vérification -> colle-le dans le terminal
4. Le token est sauvegardé -> les prochaines publications sont 100% automatiques
"""
import sys, os, json, time
sys.stdout.reconfigure(encoding='utf-8')

# ── Config ──────────────────────────────────────────────────────────────────
VIDEO_FILE   = "a_ceux_qui_rient_de_tes_ambitions.mp4"
TITLE        = "À Ceux Qui Rient De Tes Ambitions 🔥🖤 #motivation #mindset #shorts"
# Description ≤ 99 caractères
DESCRIPTION  = "Ils se moquent. Tu travailles. Le silence est ton arme. 🖤\n#AuraMindset #motivation #shorts"
TAGS         = ["motivation", "mindset", "shorts", "AuraMindset", "discipline",
                "ambition", "motivationfrancaise", "darkMotivation", "succes", "2026"]
CATEGORY_ID  = "22"   # Personnes et blogs
PRIVACY      = "public"   # public / unlisted / private
TOKEN_FILE   = "youtube_token.json"
CLIENT_FILE  = "oauth_client.json"

# ── Vérif description ───────────────────────────────────────────────────────
desc_line1 = DESCRIPTION.split('\n')[0]
if len(desc_line1) > 99:
    print(f"ATTENTION: première ligne description = {len(desc_line1)} chars (max 99)")

# ── Imports Google ───────────────────────────────────────────────────────────
try:
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    import googleapiclient.discovery
    import googleapiclient.http
except ImportError:
    print("Installation des dépendances OAuth2...")
    os.system("pip install google-auth-oauthlib google-api-python-client -q")
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    import googleapiclient.discovery
    import googleapiclient.http

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

def get_credentials():
    creds = None
    
    # Token existant ?
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    
    # Rafraîchir si expiré
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
        return creds
    
    # Nouveau flux OAuth2
    if not creds or not creds.valid:
        if not os.path.exists(CLIENT_FILE):
            print("\n" + "="*60)
            print("CONFIGURATION OAUTH2 REQUISE")
            print("="*60)
            print("""
Pour publier automatiquement, tu dois créer des credentials OAuth2 :

1. Va sur : https://console.cloud.google.com/
2. Sélectionne ton projet (celui lié à ta clé API YouTube)
3. Menu gauche → APIs & Services → Credentials
4. Clic → + CREATE CREDENTIALS → OAuth client ID
5. Application type → Desktop app → Nom: AuraMindset
6. Télécharge le fichier JSON
7. Renomme-le "oauth_client.json"
8. Place-le dans : C:\\Users\\Onel Bat\\Desktop\\Aura_Mindset\\
9. Relance ce script

IMPORTANT: Dans "OAuth consent screen", ajoute ton email Google
comme "Test user" si l'app est en mode test.
""")
            sys.exit(0)
        
        flow = InstalledAppFlow.from_client_secrets_file(CLIENT_FILE, SCOPES)
        creds = flow.run_local_server(port=0)
        
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
        print("Token sauvegardé — prochaines publications sans re-auth.")
    
    return creds

def upload_video(creds):
    youtube = googleapiclient.discovery.build("youtube", "v3", credentials=creds)
    
    body = {
        "snippet": {
            "title": TITLE,
            "description": DESCRIPTION,
            "tags": TAGS,
            "categoryId": CATEGORY_ID,
            "defaultLanguage": "fr",
            "defaultAudioLanguage": "fr"
        },
        "status": {
            "privacyStatus": PRIVACY,
            "selfDeclaredMadeForKids": False
        }
    }
    
    print(f"\nUpload en cours : {VIDEO_FILE}")
    print(f"Titre    : {TITLE[:60]}...")
    print(f"Desc (L1): {desc_line1} ({len(desc_line1)} chars)")
    print(f"Tags     : {', '.join(TAGS[:5])}...")
    print(f"Visibilité: {PRIVACY}")
    print()
    
    media = googleapiclient.http.MediaFileUpload(
        VIDEO_FILE,
        mimetype="video/mp4",
        resumable=True,
        chunksize=1024*1024  # 1MB chunks
    )
    
    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media
    )
    
    response = None
    start = time.time()
    while response is None:
        status, response = request.next_chunk()
        if status:
            pct = int(status.progress() * 100)
            elapsed = time.time() - start
            print(f"  Upload: {pct}% — {elapsed:.0f}s écoulées", end="\r")
    
    vid_id = response["id"]
    print(f"\n\n✅ VIDÉO PUBLIÉE AVEC SUCCÈS !")
    print(f"   URL    : https://youtube.com/shorts/{vid_id}")
    print(f"   ID     : {vid_id}")
    print(f"   Chaîne : https://youtube.com/@aura.mindset27")
    return vid_id

if __name__ == "__main__":
    if not os.path.exists(VIDEO_FILE):
        print(f"❌ Vidéo introuvable : {VIDEO_FILE}")
        print("   Lance d'abord le montage FFmpeg.")
        sys.exit(1)
    
    size_mb = os.path.getsize(VIDEO_FILE) / (1024*1024)
    print(f"Vidéo prête : {VIDEO_FILE} ({size_mb:.1f} MB)")
    print(f"Desc L1 ({len(desc_line1)} chars): {desc_line1}")
    
    creds = get_credentials()
    vid_id = upload_video(creds)
