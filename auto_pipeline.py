#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AURA MINDSET — PIPELINE AUTOMATIQUE COMPLET
===========================================
1. Génère un script motivationnel avec Gemini AI (thème aléatoire tendance 2026)
2. Génère la voix off avec Gemini TTS (Charon)
3. Crée les sous-titres word-by-word
4. Monte la vidéo avec FFmpeg (B-rolls aléatoires)
5. Publie automatiquement sur YouTube @aura.mindset27

Usage : double-cliquer sur le raccourci bureau
"""
import sys, os, random, subprocess, codecs, json, time
import urllib.request
sys.stdout.reconfigure(encoding='utf-8')

# ═══════════════════════════════════════════════════════════
# CONFIG
# ═══════════════════════════════════════════════════════════
BASE_DIR      = r"C:\Users\Onel Bat\Desktop\Aura_Mindset"
BROLLS_DIRS   = [
    os.path.join(BASE_DIR, "Script2_Brolls"),
    os.path.join(BASE_DIR, "Dark_Brolls"),
]
PHONK_FILE    = os.path.join(BASE_DIR, "phonk_bg.mp3")
GEMINI_KEY    = os.environ.get("GEMINI_API_KEY", "")
TOKEN_FILE    = os.path.join(BASE_DIR, "youtube_token.json")
CLIENT_FILE   = os.path.join(BASE_DIR, "oauth_client.json")
OUT_DIR       = BASE_DIR

CHANNEL_ID    = "UCwNpj0Zw_ACPUzYaBjfznqg"
CATEGORY_ID   = "22"
PRIVACY       = "public"

# Durée extension "aura" après la voix
AURA_EXTRA    = 12.0

# ═══════════════════════════════════════════════════════════
# THÈMES VIRAUX FRANCE 2026 (rotation aléatoire)
# ═══════════════════════════════════════════════════════════
THEMES = [
    {
        "title_template": "La Vérité Que Personne Ne Te Dit 🔥🖤 #mindset #motivation #shorts",
        "angle": "réalisme brut anti-motivation",
        "prompt": """Écris un script motivationnel en français pour un YouTube Short de 30-35 secondes.
Thème : réalisme brut — démonte l'illusion de la motivation facile.
Angle : La vraie discipline, c'est agir SANS motivation, pas AVEC.
Ton : direct, assertif, percutant. Pas de fioritures.
Structure : Hook choc 3s → tension 10s → valeur/vérité 18s → CTA 5s.
Termine par une phrase d'abonnement naturelle.
Écris UNIQUEMENT le texte à lire à voix haute, sans annotations."""
    },
    {
        "title_template": "Ce Que Les Gens Qui Réussissent Font Différemment 🥶 #motivation #shorts",
        "angle": "discipline invisible",
        "prompt": """Écris un script motivationnel en français pour un YouTube Short de 30-35 secondes.
Thème : discipline invisible — ce que les gagnants font pendant que les autres dorment.
Ton : confidentiel, comme si tu révèles un secret. Assertif. Naturel.
Structure : Hook mystérieux 3s → révélation progressive 15s → principes concrets 12s → CTA 5s.
Termine par une phrase d'abonnement naturelle.
Écris UNIQUEMENT le texte à lire à voix haute, sans annotations."""
    },
    {
        "title_template": "Arrête D'attendre Que Ça Change 🔥 #mindset #discipline #shorts",
        "angle": "responsabilité radicale",
        "prompt": """Écris un script motivationnel en français pour un YouTube Short de 30-35 secondes.
Thème : responsabilité radicale — tu es ton seul problème ET ta seule solution.
Ton : frontal, sans pitié, mais bienveillant. Comme un mentor qui dit des vérités difficiles.
Structure : Constat brutal 5s → développement 15s → solution actionnable 10s → CTA 5s.
Termine par une phrase d'abonnement naturelle.
Écris UNIQUEMENT le texte à lire à voix haute, sans annotations."""
    },
    {
        "title_template": "Le Silence Est Ta Plus Grande Force 🖤 #motivation #mindset #shorts",
        "angle": "stoïcisme moderne",
        "prompt": """Écris un script motivationnel en français pour un YouTube Short de 30-35 secondes.
Thème : stoïcisme moderne — le silence stratégique comme arme de gagnant en 2026.
Ton : calme mais puissant. Chaque phrase frappe.
Structure : Paradoxe initial 3s → explication 15s → principes stoïciens 12s → CTA 5s.
Termine par une phrase d'abonnement naturelle.
Écris UNIQUEMENT le texte à lire à voix haute, sans annotations."""
    },
    {
        "title_template": "Redeviens Celui Que Tu Étais Censé Être 🔥 #motivation #renaissance #shorts",
        "angle": "renaissance personnelle",
        "prompt": """Écris un script motivationnel en français pour un YouTube Short de 30-35 secondes.
Thème : renaissance personnelle — se libérer des attentes sociales et redevenir soi.
Ton : émotionnel mais puissant. Donne des frissons.
Structure : Question introspective 3s → diagnostic sociétal 12s → réveil intérieur 15s → CTA 5s.
Termine par une phrase d'abonnement naturelle.
Écris UNIQUEMENT le texte à lire à voix haute, sans annotations."""
    },
]

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

# ═══════════════════════════════════════════════════════════
# ÉTAPE 1 : GÉNÉRATION DU SCRIPT avec Gemini
# ═══════════════════════════════════════════════════════════
def generate_script(theme):
    log(f"Génération script — angle: {theme['angle']}")
    from google import genai
    client = genai.Client(api_key=GEMINI_KEY)
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=theme['prompt']
    )
    script = response.text.strip()
    log(f"Script généré ({len(script)} chars)")
    return script

# ═══════════════════════════════════════════════════════════
# ÉTAPE 2 : VOIX OFF Charon
# ═══════════════════════════════════════════════════════════
def generate_voice(script, out_file):
    log("Génération voix Charon...")
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=GEMINI_KEY)
    response = client.models.generate_content(
        model='gemini-2.5-flash-preview-tts',
        contents=script,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Charon")
                )
            )
        )
    )
    audio_data = None
    for part in response.candidates[0].content.parts:
        if part.inline_data:
            audio_data = part.inline_data.data
            break
    if not audio_data:
        raise Exception("Pas de données audio retournées")
    
    temp_pcm = out_file.replace('.mp3', '.pcm')
    with open(temp_pcm, "wb") as f:
        f.write(audio_data)
    os.system(f'ffmpeg -y -f s16le -ar 24000 -ac 1 -i "{temp_pcm}" -b:a 192k "{out_file}" -loglevel error')
    os.remove(temp_pcm)
    
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", out_file],
        capture_output=True, text=True
    )
    duration = float(result.stdout.strip())
    log(f"Voix générée : {out_file} ({duration:.2f}s)")
    return duration

# ═══════════════════════════════════════════════════════════
# ÉTAPE 3 : SOUS-TITRES (word-by-word proportionnels)
# ═══════════════════════════════════════════════════════════
def generate_subtitles(script, duration, out_file):
    log("Génération sous-titres...")

    ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial Black,85,&H0000FFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,8,4,2,10,10,450,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    def t(s):
        h = int(s // 3600)
        m = int((s % 3600) // 60)
        sec = s % 60
        return f"{h}:{m:02d}:{sec:05.2f}"

    words = script.split()
    time_per_word = duration / len(words)

    with codecs.open(out_file, "w", "utf-8-sig") as f:
        f.write(ASS_HEADER)
        current = 0.0
        for word in words:
            end = current + time_per_word
            styled = f"{{\\fscx120\\fscy120\\t(0,100,\\fscx100\\fscy100)}}{word.upper()}"
            f.write(f"Dialogue: 0,{t(current)},{t(end)},Default,,0,0,0,,{styled}\n")
            current = end

    log(f"Sous-titres: {out_file} ({len(words)} mots)")

# ═══════════════════════════════════════════════════════════
# ÉTAPE 4 : MONTAGE FFmpeg
# ═══════════════════════════════════════════════════════════
def render_video(voice_file, subs_file, duration, out_file):
    log("Sélection B-rolls aléatoires...")

    # Collecter tous les B-rolls disponibles
    all_clips = []
    for d in BROLLS_DIRS:
        if os.path.isdir(d):
            clips = [os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith('.mp4')]
            all_clips.extend(clips)

    if not all_clips:
        raise Exception("Aucun B-roll trouvé dans les dossiers configurés")

    # Choisir 5 clips aléatoires (avec répétition si moins de 5)
    clips = [random.choice(all_clips) for _ in range(5)]
    log(f"B-rolls choisis: {[os.path.basename(c) for c in clips]}")

    total_dur = duration + AURA_EXTRA
    clip_dur  = total_dur / len(clips)

    inputs = []
    for c in clips:
        inputs += ["-stream_loop", "-1", "-i", c]
    inputs += ["-i", voice_file, "-i", PHONK_FILE]

    idx_voice = len(clips)
    idx_music = len(clips) + 1

    fc = []
    for i in range(len(clips)):
        fc.append(
            f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            f"crop=1080:1920,setsar=1:1,trim=duration={clip_dur:.4f},setpts=PTS-STARTPTS[v{i}]"
        )
    concat_in = "".join(f"[v{i}]" for i in range(len(clips)))
    fc.append(f"{concat_in}concat=n={len(clips)}:v=1:a=0[vraw]")
    fc.append(f"[vraw]ass='{subs_file}'[vout]")
    fc.append(f"[{idx_voice}:a]volume=1.0,apad[a1]")
    fc.append(f"[{idx_music}:a]volume=0.15,atrim=duration={total_dur:.4f}[a2]")
    fc.append("[a1][a2]amix=inputs=2:duration=longest:dropout_transition=2[aout]")

    cmd = ["ffmpeg", "-y"] + inputs + [
        "-filter_complex", ";".join(fc),
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-c:a", "aac", "-b:a", "192k",
        "-t", str(total_dur),
        "-movflags", "+faststart",
        out_file
    ]

    log("Rendu FFmpeg en cours...")
    proc = subprocess.Popen(cmd, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    for line in proc.stderr:
        if "time=" in line:
            ts = line.split("time=")[1].split()[0]
            print(f"  Progression: {ts}", end="\r")
    proc.wait()

    if proc.returncode != 0:
        raise Exception(f"FFmpeg échoué (code {proc.returncode})")

    size_mb = os.path.getsize(out_file) / (1024*1024)
    log(f"Vidéo rendue: {out_file} ({size_mb:.1f} MB)")

# ═══════════════════════════════════════════════════════════
# ÉTAPE 5 : PUBLICATION YouTube
# ═══════════════════════════════════════════════════════════
def publish_video(video_file, title, description, tags):
    log("Authentification YouTube...")
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    import googleapiclient.discovery
    import googleapiclient.http

    SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
    if not creds or not creds.valid:
        if not os.path.exists(CLIENT_FILE):
            print("\n" + "="*60)
            print("OAUTH2 REQUIS — Suis ces étapes :")
            print("="*60)
            print("""
1. Va sur : https://console.cloud.google.com/
2. Ton projet → APIs & Services → Credentials
3. + CREATE CREDENTIALS → OAuth client ID → Desktop app
4. Télécharge le JSON → renomme-le 'oauth_client.json'
5. Place-le dans : C:\\Users\\Onel Bat\\Desktop\\Aura_Mindset\\
6. Relance le script
""")
            input("Appuie sur Entrée quand c'est fait...")
            if not os.path.exists(CLIENT_FILE):
                raise Exception("oauth_client.json toujours manquant")

        flow = InstalledAppFlow.from_client_secrets_file(CLIENT_FILE, SCOPES)
        creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
        log("Token OAuth2 sauvegardé — pas besoin de se reconnecter")

    youtube = googleapiclient.discovery.build("youtube", "v3", credentials=creds)

    # Description ≤ 99 chars ligne 1
    desc_short = description[:99]

    body = {
        "snippet": {
            "title": title,
            "description": desc_short,
            "tags": tags,
            "categoryId": CATEGORY_ID,
            "defaultLanguage": "fr",
            "defaultAudioLanguage": "fr"
        },
        "status": {
            "privacyStatus": PRIVACY,
            "selfDeclaredMadeForKids": False
        }
    }

    media = googleapiclient.http.MediaFileUpload(video_file, mimetype="video/mp4", resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    log(f"Upload YouTube en cours...")
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"  Upload: {int(status.progress()*100)}%", end="\r")

    vid_id = response["id"]
    log(f"✅ PUBLIÉE ! https://youtube.com/shorts/{vid_id}")
    return vid_id

# ═══════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════
def main():
    print("\n" + "="*60)
    print("  AURA MINDSET — PRODUCTION AUTOMATIQUE")
    print("  " + time.strftime("%d/%m/%Y %H:%M"))
    print("="*60 + "\n")

    # Choisir un thème aléatoire
    theme = random.choice(THEMES)
    log(f"Thème sélectionné: {theme['angle']}")

    # Timestamp unique pour les fichiers
    ts = time.strftime("%Y%m%d_%H%M%S")
    script_file = os.path.join(OUT_DIR, f"script_{ts}.txt")
    voice_file  = os.path.join(OUT_DIR, f"voix_{ts}.mp3")
    subs_file   = os.path.join(OUT_DIR, f"subs_{ts}.ass")
    video_file  = os.path.join(OUT_DIR, f"short_{ts}.mp4")

    try:
        # 1. Script
        script = generate_script(theme)
        with open(script_file, "w", encoding="utf-8") as f:
            f.write(script)

        # 2. Voix
        voice_dur = generate_voice(script, voice_file)

        # 3. Sous-titres
        generate_subtitles(script, voice_dur, subs_file)

        # 4. Montage
        render_video(voice_file, subs_file, voice_dur, video_file)

        # 5. Publication
        desc = f"🔥 {script[:60].strip()}... #AuraMindset"
        tags = ["motivation", "mindset", "shorts", "AuraMindset",
                "discipline", "ambition", "motivationfrancaise", "succes", "2026"]
        vid_id = publish_video(video_file, theme["title_template"], desc, tags)

        print("\n" + "="*60)
        print("  PRODUCTION TERMINÉE ✅")
        print(f"  Vidéo : {video_file}")
        print(f"  URL   : https://youtube.com/shorts/{vid_id}")
        print("="*60)

        # Nettoyage fichiers temporaires
        for f in [script_file, voice_file, subs_file]:
            try: os.remove(f)
            except: pass

    except Exception as e:
        print(f"\n❌ ERREUR: {e}")
        import traceback
        traceback.print_exc()

    input("\nAppuie sur Entrée pour fermer...")

if __name__ == "__main__":
    main()
