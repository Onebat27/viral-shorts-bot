import os
import sys
import json
import time
import random
import subprocess
import codecs

# Ajouter le répertoire courant au path pour les imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from engine.generator import generate_prompt_for_channel
from db_connection import get_db_connection

# --- CONFIGURATION CHEMINS ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OLD_BASE = os.path.dirname(BASE_DIR) # C:\Users\Onel Bat\Desktop\Aura_Mindset
BROLLS_DIRS = [os.path.join(OLD_BASE, "Script2_Brolls"), os.path.join(OLD_BASE, "Dark_Brolls")]
PHONK_DIR = os.path.join(OLD_BASE, "Phonk_BGs")
DB_PATH = os.path.join(BASE_DIR, "dashboard", "dashboard.db")
AURA_EXTRA = 12.0

def is_connected():
    import socket
    try:
        socket.create_connection(("1.1.1.1", 53), timeout=3)
        return True
    except OSError:
        return False

def wait_network(channel_name):
    if not is_connected():
        print(f"[{time.strftime('%H:%M:%S')}][{channel_name}] [!] Perte de réseau. En attente de la connexion...", flush=True)
        while not is_connected():
            time.sleep(5)
        print(f"[{time.strftime('%H:%M:%S')}][{channel_name}] [OK] Réseau rétabli. Reprise !", flush=True)

def with_network_retry(channel_name, func, *args, **kwargs):
    import socket
    while True:
        wait_network(channel_name)
        try:
            return func(*args, **kwargs)
        except Exception as e:
            err_msg = str(e).lower()
            is_net_err = isinstance(e, (TimeoutError, ConnectionError, socket.timeout)) or any(x in err_msg for x in ["timeout", "timed", "connection", "connect", "eof", "network", "unreachable", "reset", "broken pipe"])
            if not is_connected() or is_net_err:
                print(f"[{time.strftime('%H:%M:%S')}][{channel_name}] [!] Erreur réseau détectée ({e}). Nouvel essai dans 15 secondes...", flush=True)
                time.sleep(15)
                continue
            else:
                raise e

def log(channel, msg):
    print(f"[{time.strftime('%H:%M:%S')}][{channel}] {msg}", flush=True)

def record_log(channel, action, status, details=""):
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("INSERT INTO logs (channel_name, action, status, details) VALUES (%s, %s, %s, %s)",
                  (channel, action, status, details))
        conn.commit()
        conn.close()
    except Exception:
        pass

def get_channel_config(channel_name):
    config_path = os.path.join(BASE_DIR, "channels", channel_name, "config.json")
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Config introuvable pour {channel_name}: {config_path}")
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)

# --- 1. SCRIPT IA ---
def generate_script(prompt_data, api_key):
    from google import genai
    client = genai.Client(api_key=api_key)
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model='gemini-3.1-flash-lite',
                contents=prompt_data['prompt']
            )
            script = response.text.strip()
            script = "\n".join(line for line in script.splitlines() if line.strip())
            return script
        except Exception as e:
            if attempt < 2: time.sleep(8)
            else: raise e

# --- 2. VOIX ---
def generate_voice(script, out_file, api_key, voice_name="Charon"):
    from google import genai
    from google.genai import types
    import shutil
    
    # Vérifier FFmpeg avant de commencer
    if not shutil.which("ffmpeg"):
        raise RuntimeError("FFmpeg n'est pas installé ou n'est pas dans le PATH système.")

    client = genai.Client(api_key=api_key)
    audio_data = None
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model='gemini-2.5-flash-preview-tts',
                contents=script,
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice_name))
                    )
                )
            )
            audio_data = next((p.inline_data.data for p in response.candidates[0].content.parts if p.inline_data), None)
            if not audio_data:
                raise RuntimeError("L'API Gemini n'a renvoyé aucune donnée audio.")
            break
        except Exception as e:
            if attempt < 2:
                time.sleep(5)
            else:
                raise RuntimeError(f"Échec de génération de voix Gemini après 3 essais : {e}")

    temp_pcm = out_file.replace('.mp3', '_raw.pcm')
    try:
        with open(temp_pcm, "wb") as f:
            f.write(audio_data)
    except Exception as e:
        raise RuntimeError(f"Impossible d'écrire le fichier PCM temporaire : {e}")

    # Exécuter FFmpeg
    try:
        res = subprocess.run(
            ["ffmpeg", "-y", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", temp_pcm, "-b:a", "192k", out_file, "-loglevel", "error"],
            capture_output=True, text=True
        )
        if res.returncode != 0:
            raise RuntimeError(f"FFmpeg a échoué avec le code {res.returncode}. Stderr : {res.stderr}")
    except FileNotFoundError:
        raise RuntimeError("FFmpeg est introuvable lors de l'exécution de la commande.")
    finally:
        if os.path.exists(temp_pcm):
            try:
                os.remove(temp_pcm)
            except Exception:
                pass

    if not os.path.exists(out_file) or os.path.getsize(out_file) == 0:
        raise RuntimeError(f"Le fichier audio final {out_file} n'a pas été généré ou est vide.")

    # Obtenir la durée
    try:
        r2 = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", out_file],
            capture_output=True, text=True, check=True
        )
        return float(r2.stdout.strip())
    except Exception as e:
        raise RuntimeError(f"ffprobe a échoué à lire la durée de la voix : {e}")

# --- 3. SOUS-TITRES ---
def ass_time(s):
    h = int(s // 3600); m = int((s % 3600) // 60); sec = s % 60
    return f"{h}:{m:02d}:{sec:05.2f}"

def generate_subtitles(script, duration, out_file):
    ASS_HEADER = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n\n"
        "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Default,Arial Black,85,&H0000FFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,8,4,2,10,10,450,1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    words = script.split()
    tpw = duration / len(words)
    with codecs.open(out_file, "w", "utf-8-sig") as f:
        f.write(ASS_HEADER)
        cur = 0.0
        for word in words:
            end = cur + tpw
            styled = "{\\fscx120\\fscy120\\t(0,100,\\fscx100\\fscy100)}" + word.upper()
            f.write(f"Dialogue: 0,{ass_time(cur)},{ass_time(end)},Default,,0,0,0,,{styled}\n")
            cur = end

# --- 4. MUSIQUE ---
def get_random_phonk():
    os.makedirs(PHONK_DIR, exist_ok=True)
    existing_tracks = [os.path.join(PHONK_DIR, f) for f in os.listdir(PHONK_DIR) if f.endswith('.mp3')]
    if existing_tracks and random.random() < 0.9:
        return random.choice(existing_tracks)
    
    queries = ["ytsearch1:dark brazilian phonk drift no copyright 2026", "ytsearch1:sigma phonk dark club no copyright 2026"]
    out_file = os.path.join(PHONK_DIR, f"phonk_{int(time.time())}.mp3")
    try:
        subprocess.run([sys.executable, "-m", "yt_dlp", "-x", "--audio-format", "mp3", "--audio-quality", "192K", random.choice(queries), "-o", out_file], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return out_file
    except:
        if existing_tracks: return random.choice(existing_tracks)
        default = os.path.join(OLD_BASE, "phonk_bg.mp3")
        if os.path.exists(default): return default
        raise RuntimeError("Aucune musique phonk")

# --- 5. MONTAGE ---
def render_video(voice_file, subs_file, phonk_file, voice_dur, out_file, brolls_list=None):
    if not brolls_list:
        all_clips = []
        for d in BROLLS_DIRS:
            if os.path.isdir(d):
                all_clips += [os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith('.mp4')]
        clips = [random.choice(all_clips) for _ in range(5)]
    else:
        clips = brolls_list[:5]
    total_dur = voice_dur + AURA_EXTRA
    clip_dur = total_dur / 5

    inputs = []
    for c in clips: inputs += ["-stream_loop", "-1", "-i", c]
    inputs += ["-i", voice_file, "-i", phonk_file]
    subs_escaped = subs_file.replace("\\", "/").replace(":", "\\:")

    fc = [f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1:1,trim=duration={clip_dur:.4f},setpts=PTS-STARTPTS[v{i}]" for i in range(5)]
    fc.append("[v0][v1][v2][v3][v4]concat=n=5:v=1:a=0[vraw]")
    fc.append(f"[vraw]ass='{subs_escaped}'[vout]")
    fc.append(f"[5:a]volume=1.0,apad[a1]")
    fc.append(f"[6:a]volume=0.15,atrim=duration={total_dur:.4f}[a2]")
    fc.append("[a1][a2]amix=inputs=2:duration=longest:dropout_transition=2[aout]")

    cmd = ["ffmpeg", "-y"] + inputs + ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-preset", "fast", "-crf", "23", "-c:a", "aac", "-b:a", "192k", "-t", f"{total_dur:.4f}", "-movflags", "+faststart", out_file]
    proc = subprocess.run(cmd, capture_output=True)
    if proc.returncode != 0: raise RuntimeError("FFmpeg a échoué")

# --- 5.1 TELECHARGEMENT DYNAMIQUE PEXELS (AURA MINDSET) ---
def get_pexels_brolls(channel_name, script, pexels_key):
    import requests
    import urllib.request
    import shutil
    
    brolls_dir = os.path.join(BASE_DIR, "channels", channel_name, "pexels_brolls")
    os.makedirs(brolls_dir, exist_ok=True)
    
    # 1. Vérifier le nombre de vidéos dans la base pour décider du renouvellement
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM videos WHERE channel_name = %s", (channel_name,))
    video_count = c.fetchone()[0]
    conn.close()
    
    existing_files = [os.path.join(brolls_dir, f) for f in os.listdir(brolls_dir) if f.endswith('.mp4')]
    
    # Renouvellement : dossier vide ou toutes les 5 publications
    if len(existing_files) < 5 or (video_count > 0 and video_count % 5 == 0):
        log(channel_name, f"[PEXELS] Renouvellement des B-rolls (Vidéo index {video_count})...")
        # Nettoyage
        for f in existing_files:
            try: os.remove(f)
            except: pass
            
        # Demander 3 mots-clés en anglais à Gemini
        from google import genai
        gemini_key = os.environ.get("GEMINI_API_KEY", "")
        client = genai.Client(api_key=gemini_key)
        
        prompt = (
            f"Basé sur ce script motivationnel, donne-moi 3 mots-clés de recherche vidéo en anglais (séparés par des virgules) pour illustrer la vidéo. "
            f"Exemple: 'dark aesthetic, discipline, wolves'. Ne renvoie RIEN d'autre que les mots-clés.\n\nScript: {script}"
        )
        try:
            res = client.models.generate_content(model='gemini-flash-latest', contents=prompt)
            keywords = [k.strip() for k in res.text.strip().split(",")]
        except:
            keywords = ["motivation", "dark aesthetic", "discipline"]
            
        log(channel_name, f"[PEXELS] Mots-clés choisis : {keywords}")
        
        downloaded = 0
        headers = {"Authorization": pexels_key}
        for kw in keywords:
            if downloaded >= 5: break
            url = f"https://api.pexels.com/videos/search?query={kw}&orientation=portrait&per_page=5"
            try:
                response = requests.get(url, headers=headers, timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    for video in data.get("videos", []):
                        if downloaded >= 5: break
                        video_files = video.get("video_files", [])
                        video_files = [vf for vf in video_files if vf.get("width") and vf.get("width") >= 720]
                        if video_files:
                            file_url = video_files[0]["link"]
                            out_path = os.path.join(brolls_dir, f"broll_{downloaded}_{int(time.time())}.mp4")
                            log(channel_name, f"[PEXELS] Téléchargement vidéo Pexels {downloaded+1}...")
                            urllib.request.urlretrieve(file_url, out_path)
                            downloaded += 1
                            time.sleep(1)
            except Exception as e:
                log(channel_name, f"[PEXELS] Erreur recherche '{kw}': {e}")
                
        # Si manquant, compléter localement
        existing_files = [os.path.join(brolls_dir, f) for f in os.listdir(brolls_dir) if f.endswith('.mp4')]
        if len(existing_files) < 5:
            log(channel_name, "[PEXELS] Téléchargements partiels, complétion avec les B-rolls locaux.")
            local_clips = []
            for d in BROLLS_DIRS:
                if os.path.isdir(d):
                    local_clips += [os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith('.mp4')]
            while len(existing_files) < 5 and local_clips:
                clip = random.choice(local_clips)
                dest = os.path.join(brolls_dir, f"broll_local_{len(existing_files)}.mp4")
                shutil.copy(clip, dest)
                existing_files.append(dest)
    else:
        log(channel_name, "[PEXELS] Réutilisation des B-rolls du cache local.")
        
    return [os.path.join(brolls_dir, f) for f in os.listdir(brolls_dir) if f.endswith('.mp4')]

# --- 6. UPLOAD YOUTUBE ---
def get_credentials(channel_dir):
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    
    token_file = os.path.join(channel_dir, "token.json")
    client_file = os.path.join(channel_dir, "oauth_client.json")
    scopes = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube", "https://www.googleapis.com/auth/youtube.readonly", "https://www.googleapis.com/auth/youtube.force-ssl", "https://www.googleapis.com/auth/yt-analytics.readonly"]
    
    creds = None
    if os.path.exists(token_file):
        creds = Credentials.from_authorized_user_file(token_file, scopes)
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(token_file, "w") as f: f.write(creds.to_json())
    if not creds or not creds.valid:
        if not os.path.exists(client_file):
            raise FileNotFoundError(f"Besoin de {client_file} pour auth initiale de la chaîne.")
        flow = InstalledAppFlow.from_client_secrets_file(client_file, scopes)
        creds = flow.run_local_server(port=0, prompt="consent")
        with open(token_file, "w") as f: f.write(creds.to_json())
    return creds

def upload_video(video_file, title, desc, channel_dir):
    import googleapiclient.discovery
    import googleapiclient.http
    creds = get_credentials(channel_dir)
    youtube = googleapiclient.discovery.build("youtube", "v3", credentials=creds, cache_discovery=False)
    
    body = {
        "snippet": {"title": title, "description": desc[:99], "tags": ["motivation", "shorts"], "categoryId": "22"},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}
    }
    media = googleapiclient.http.MediaFileUpload(video_file, mimetype="video/mp4", resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    
    response = None
    while response is None:
        status, response = request.next_chunk()
    return response["id"]

# --- MAIN ---
def main():
    if len(sys.argv) < 2:
        print("Usage: python final_pipeline.py <channel_name>")
        sys.exit(1)
        
    channel_name = sys.argv[1]
    log(channel_name, "Démarrage du pipeline")
    record_log(channel_name, "PIPELINE_START", "INFO")
    
    try:
        config = get_channel_config(channel_name)
        mode = config.get("maturity", "exploration")
        voice_name = config.get("voice_name", "Charon")
        
        # 1. Génération données via l'engine
        prompt_data = generate_prompt_for_channel(channel_name, mode)
        hook_type = prompt_data["hook_type"]
        title = prompt_data["title"]
        desc = prompt_data["desc"]
        
        # 2. Clé API
        gemini_key = os.environ.get("GEMINI_API_KEY", "")
        
        # 3. Chemins temporaires
        ts = int(time.time())
        voice_file = os.path.join(OLD_BASE, f"tmp_voice_{ts}.mp3")
        subs_file = os.path.join(OLD_BASE, f"tmp_subs_{ts}.ass")
        video_file = os.path.join(OLD_BASE, f"final_{channel_name}_{ts}.mp4")
        
        # --- CREATION ---
        log(channel_name, f"Création script (Mode: {mode}, Hook: {hook_type})")
        script = with_network_retry(channel_name, generate_script, prompt_data, gemini_key)
        
        log(channel_name, "Génération voix")
        voice_dur = with_network_retry(channel_name, generate_voice, script, voice_file, gemini_key, voice_name)
        
        log(channel_name, "Sous-titres & Phonk")
        generate_subtitles(script, voice_dur, subs_file)
        phonk_file = with_network_retry(channel_name, get_random_phonk)
        
        # Téléchargement Pexels si Aura Mindset
        brolls_list = None
        if channel_name == "Aura Mindset":
            pexels_key = os.environ.get("PEXELS_API_KEY", "")
            if pexels_key:
                brolls_list = with_network_retry(channel_name, get_pexels_brolls, channel_name, script, pexels_key)
        
        log(channel_name, "Montage FFmpeg")
        render_video(voice_file, subs_file, phonk_file, voice_dur, video_file, brolls_list)
        
        # --- PUBLICATION ---
        channel_dir = os.path.join(BASE_DIR, "channels", channel_name)
        log(channel_name, "Upload YouTube...")
        vid_id = with_network_retry(channel_name, upload_video, video_file, title, desc, channel_dir)
        log(channel_name, f"Publiée : https://youtube.com/shorts/{vid_id}")
        
        # --- SAUVEGARDE EN BASE ---
        conn = get_db_connection()
        c = conn.cursor()
        c.execute('''
            INSERT INTO videos (video_id, channel_name, theme_title, hook_type, published_at, mode_at_publish)
            VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP, %s)
        ''', (vid_id, channel_name, title, hook_type, mode))
        # Initialiser l'entrée analytics
        c.execute("INSERT INTO analytics (video_id) VALUES (%s)", (vid_id,))
        conn.commit()
        conn.close()
        
        # Nettoyage
        for f in [voice_file, subs_file]:
            if os.path.exists(f): os.remove(f)
            
        record_log(channel_name, "PIPELINE_SUCCESS", "SUCCESS", f"Video {vid_id} publiée")
        
    except Exception as e:
        log(channel_name, f"ERREUR: {str(e)}")
        record_log(channel_name, "PIPELINE_ERROR", "ERROR", str(e))
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
