import sys, os, json, subprocess
sys.stdout.reconfigure(encoding='utf-8')

BASE = r"C:\Users\Onel Bat\Desktop\Aura_Mindset"
os.chdir(BASE)

def ok(v): return "OK      " if v else "MANQUANT"

print("=" * 50)
print("  AUDIT COMPLET — AURA MINDSET")
print("=" * 50)

# Fichiers
print("\n[FICHIERS CRITIQUES]")
files = {
    "gemini_key.txt":    "Cle Gemini API",
    "oauth_client.json": "OAuth2 client",
    "phonk_bg.mp3":      "Musique phonk",
    "Script2_Brolls":    "Dossier B-rolls principal",
    "Dark_Brolls":       "Dossier B-rolls dark",
    "btn1_creer.py":     "Script bouton CREER",
    "btn2_publier.py":   "Script bouton PUBLIER",
    "youtube_token.json":"Token YT (doit etre ABSENT si reset)",
}
for f, label in files.items():
    exists = os.path.exists(f)
    print(f"  {ok(exists)} | {label}")

# B-rolls
print("\n[B-ROLLS DISPONIBLES]")
all_clips = []
for d in ["Script2_Brolls", "Dark_Brolls"]:
    if os.path.isdir(d):
        clips = [f for f in os.listdir(d) if f.lower().endswith(".mp4")]
        all_clips += clips
        print(f"  {d}: {len(clips)} clips")
        for c in clips:
            print(f"    - {c}")
    else:
        print(f"  {d}: DOSSIER ABSENT")
print(f"  TOTAL: {len(all_clips)} clips")

# Python packages
print("\n[PACKAGES PYTHON]")
pkgs = [
    ("google.genai",              "Gemini AI (TTS + texte)"),
    ("google_auth_oauthlib.flow", "OAuth2 flow"),
    ("googleapiclient.discovery", "YouTube API client"),
    ("google.auth.transport.requests", "Google auth transport"),
]
for mod, label in pkgs:
    try:
        __import__(mod)
        print(f"  OK       | {label}")
    except ImportError as e:
        print(f"  MANQUANT | {label} -> {e}")

# Outils systeme
print("\n[OUTILS SYSTEME]")
for tool in ["ffmpeg", "ffprobe"]:
    r = subprocess.run([tool, "-version"], capture_output=True)
    print(f"  {ok(r.returncode == 0)} | {tool}")

# Gemini key
print("\n[CLE GEMINI]")
try:
    key = os.environ.get("GEMINI_API_KEY", "")
    if key:
        print(f"  OK       | {key[:20]}... ({len(key)} chars)")
    else:
        print("  MANQUANT | Variable GEMINI_API_KEY non définie")
except Exception as e:
    print(f"  ERREUR   | {e}")

# OAuth client
print("\n[OAUTH CLIENT]")
try:
    with open("oauth_client.json") as f:
        data = json.load(f)
    typ = "installed" if "installed" in data else "web"
    cid = data[typ]["client_id"]
    print(f"  OK       | Type: {typ}")
    print(f"           | Client ID: {cid[:35]}...")
    print(f"           | Redirect: {data[typ].get('redirect_uris', [])}")
except Exception as e:
    print(f"  ERREUR   | {e}")

# Test voix Gemini
print("\n[TEST GEMINI TTS]")
try:
    from google import genai
    from google.genai import types
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        raise ValueError("Variable GEMINI_API_KEY manquante")
    client = genai.Client(api_key=key)
    resp = client.models.generate_content(
        model='gemini-2.5-flash-preview-tts',
        contents="Test.",
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Charon")
                )
            )
        )
    )
    has_audio = any(p.inline_data for p in resp.candidates[0].content.parts)
    print(f"  {'OK      ' if has_audio else 'ECHEC  '} | Voix Charon accessible")
except Exception as e:
    print(f"  ERREUR   | {e}")

print("\n" + "=" * 50)
print("  AUDIT TERMINE")
print("=" * 50)
