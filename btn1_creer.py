#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BOUTON 1 — CRÉER UNE VIDÉO (AVEC TENDANCES PHONK 2026)
======================================================
Génère automatiquement :
  1. Script motivationnel via Gemini AI (thème aléatoire)
  2. Voix off Charon via Gemini TTS
  3. Sélection aléatoire d'une musique Phonk 2026 (télécharge si besoin)
  4. Sous-titres word-by-word (.ass)
  5. Montage vidéo FFmpeg (B-rolls aléatoires + phonk + sous-titres)
"""
import sys, os, random, subprocess, codecs, time, json
sys.stdout.reconfigure(encoding='utf-8')

# ─── CONFIGURATION ──────────────────────────────────────────────────────────
BASE_DIR    = r"C:\Users\Onel Bat\Desktop\Aura_Mindset"
BROLLS_DIRS = [
    os.path.join(BASE_DIR, "Script2_Brolls"),
    os.path.join(BASE_DIR, "Dark_Brolls"),
]
PHONK_DIR   = os.path.join(BASE_DIR, "Phonk_BGs")
GEMINI_KEY  = os.environ.get("GEMINI_API_KEY", "")
READY_FILE  = os.path.join(BASE_DIR, "video_prete.txt")
AURA_EXTRA  = 12.0   # secondes de musique après la voix

# ─── REQUÊTES PHONK 2026 TENDANCES ──────────────────────────────────────────
PHONK_QUERIES = [
    "ytsearch1:dark brazilian phonk drift no copyright 2026",
    "ytsearch1:aggressive gym phonk motivation no copyright 2026",
    "ytsearch1:sigma phonk dark club no copyright 2026",
    "ytsearch1:cinematic dark phonk beat no copyright 2026"
]

# ─── THÈMES VIRAUX FRANCE 2026 ───────────────────────────────────────────────
THEMES = [
    {
        "title": "La Vérité Que Personne Ne Te Dit 🔥🖤 #mindset #motivation #shorts",
        "desc":  "La discipline, c'est agir SANS motivation. 🖤 #AuraMindset #shorts",
        "prompt": (
            "Ecris un script motivationnel en francais pour un YouTube Short de 30-35 secondes.\n"
            "Theme : realisme brut. La vraie discipline c'est agir SANS motivation, pas AVEC.\n"
            "Ton : direct, assertif, percutant. Phrases courtes. Pas de fioritures.\n"
            "Structure : Hook choc 3s -> tension 10s -> verite 15s -> CTA abonnement 5s.\n"
            "Ecris UNIQUEMENT le texte a lire a voix haute. Aucune annotation, aucune parenthese."
        )
    },
    {
        "title": "Ce Que Les Gagnants Font Pendant Que Tu Dors 🥶 #motivation #shorts",
        "desc":  "Le secret des gagnants que personne ne montre. 🔥 #AuraMindset #shorts",
        "prompt": (
            "Ecris un script motivationnel en francais pour un YouTube Short de 30-35 secondes.\n"
            "Theme : discipline invisible. Ce que les gagnants font pendant que les autres dorment.\n"
            "Ton : confidentiel, comme reveler un secret. Assertif. Naturel.\n"
            "Structure : Hook mysterieux 3s -> revelation 15s -> principes concrets 12s -> CTA 5s.\n"
            "Ecris UNIQUEMENT le texte a lire a voix haute. Aucune annotation, aucune parenthese."
        )
    },
    {
        "title": "Arrête D'attendre Que Ça Change 🔥 #mindset #discipline #shorts",
        "desc":  "Tu es le problème ET la solution. 🖤 #AuraMindset #motivation #shorts",
        "prompt": (
            "Ecris un script motivationnel en francais pour un YouTube Short de 30-35 secondes.\n"
            "Theme : responsabilite radicale. Tu es ton seul probleme ET ta seule solution.\n"
            "Ton : frontal, sans pitie, mais bienveillant. Comme un mentor qui dit des verites dures.\n"
            "Structure : Constat brutal 5s -> developpement 15s -> solution actionnable 10s -> CTA 5s.\n"
            "Ecris UNIQUEMENT le texte a lire a voix haute. Aucune annotation, aucune parenthese."
        )
    },
    {
        "title": "Le Silence Est Ta Plus Grande Force 🖤 #motivation #mindset #shorts",
        "desc":  "Le silence strategique : l'arme des gagnants. 🔥 #AuraMindset #shorts",
        "prompt": (
            "Ecris un script motivationnel en francais pour un YouTube Short de 30-35 secondes.\n"
            "Theme : stoicisme moderne. Le silence strategique comme arme de gagnant en 2026.\n"
            "Ton : calme mais puissant. Chaque phrase frappe.\n"
            "Structure : Paradoxe 3s -> explication 15s -> principes 12s -> CTA abonnement 5s.\n"
            "Ecris UNIQUEMENT le texte a lire a voix haute. Aucune annotation, aucune parenthese."
        )
    },
    {
        "title": "Redeviens Celui Que Tu Étais Censé Être 🔥 #motivation #renaissance #shorts",
        "desc":  "Il est temps de te liberer des attentes des autres. 🖤 #AuraMindset",
        "prompt": (
            "Ecris un script motivationnel en francais pour un YouTube Short de 30-35 secondes.\n"
            "Theme : renaissance personnelle. Se liberer des attentes sociales et redevenir soi.\n"
            "Ton : emotionnel mais puissant. Donne des frissons.\n"
            "Structure : Question introspective 3s -> diagnostic 12s -> reveil interieur 15s -> CTA 5s.\n"
            "Ecris UNIQUEMENT le texte a lire a voix haute. Aucune annotation, aucune parenthese."
        )
    },
]

# ─── UTILITAIRES ─────────────────────────────────────────────────────────────
def log(msg):
    print(f"  [{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def ass_time(s):
    h = int(s // 3600)
    m = int((s % 3600) // 60)
    sec = s % 60
    return f"{h}:{m:02d}:{sec:05.2f}"

def get_random_phonk():
    os.makedirs(PHONK_DIR, exist_ok=True)
    existing_tracks = [os.path.join(PHONK_DIR, f) for f in os.listdir(PHONK_DIR) if f.endswith('.mp3')]
    
    # Si on a déjà des sons phonk, on en choisit un au hasard (90% de chances) 
    # ou on en télécharge un nouveau (10% de chances) pour renouveler
    if existing_tracks and random.random() < 0.9:
        track = random.choice(existing_tracks)
        log(f"Musique Phonk sélectionnée : {os.path.basename(track)}")
        return track
    
    log("Téléchargement d'une nouvelle musique Phonk tendance 2026...")
    query = random.choice(PHONK_QUERIES)
    ts = time.strftime("%Y%m%d_%H%M%S")
    out_file = os.path.join(PHONK_DIR, f"phonk_{ts}.mp3")
    
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "-x", "--audio-format", "mp3",
        "--audio-quality", "192K",
        query,
        "-o", out_file
    ]
    
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        log(f"Nouvelle musique téléchargée : phonk_{ts}.mp3")
        return out_file
    except Exception as e:
        log(f"Erreur téléchargement yt-dlp ({e}). Utilisation du phonk par défaut.")
        default = os.path.join(BASE_DIR, "phonk_bg.mp3")
        if os.path.exists(default):
            return default
        elif existing_tracks:
            return random.choice(existing_tracks)
        else:
            raise RuntimeError("Aucune musique phonk disponible et échec du téléchargement.")

# ─── ÉTAPE 1 : SCRIPT IA ─────────────────────────────────────────────────────
def generate_script(theme):
    log("Génération script (Gemini AI)...")
    from google import genai
    client = genai.Client(api_key=GEMINI_KEY)
    
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model='gemini-flash-latest',
                contents=theme['prompt']
            )
            script = response.text.strip()
            script = "\n".join(line for line in script.splitlines() if line.strip())
            log(f"Script OK ({len(script)} chars, ~{len(script.split())} mots)")
            return script
        except Exception as e:
            if attempt < 2:
                log(f"Erreur API ({e}), nouvelle tentative dans 5s...")
                time.sleep(5)
            else:
                raise e

# ─── ÉTAPE 2 : VOIX CHARON ───────────────────────────────────────────────────
def generate_voice(script, out_file):
    log("Génération voix Charon (Gemini TTS)...")
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=GEMINI_KEY)
    
    for attempt in range(3):
        try:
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
            audio_data = next(
                (p.inline_data.data for p in response.candidates[0].content.parts if p.inline_data),
                None
            )
            if not audio_data:
                raise RuntimeError("Gemini TTS n'a retourné aucune donnée audio")
            break
        except Exception as e:
            if attempt < 2:
                log(f"Erreur API Voix ({e}), nouvelle tentative dans 5s...")
                time.sleep(5)
            else:
                raise e

    temp_pcm = out_file.replace('.mp3', '_raw.pcm')
    with open(temp_pcm, "wb") as f:
        f.write(audio_data)

    r = subprocess.run([
        "ffmpeg", "-y",
        "-f", "s16le", "-ar", "24000", "-ac", "1",
        "-i", temp_pcm,
        "-b:a", "192k", out_file,
        "-loglevel", "error"
    ], capture_output=True)
    os.remove(temp_pcm)
    if r.returncode != 0:
        raise RuntimeError(f"Conversion PCM->MP3 échouée : {r.stderr.decode(errors='replace')}")

    r2 = subprocess.run([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        out_file
    ], capture_output=True, text=True)
    duration = float(r2.stdout.strip())
    log(f"Voix OK : {duration:.2f}s")
    return duration

# ─── ÉTAPE 3 : SOUS-TITRES ───────────────────────────────────────────────────
def generate_subtitles(script, duration, out_file):
    log("Génération sous-titres (word-by-word)...")

    ASS_HEADER = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        "PlayResX: 1080\n"
        "PlayResY: 1920\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
        "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
        "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Default,Arial Black,85,&H0000FFFF,&H00FFFFFF,&H00000000,&H00000000,"
        "-1,0,0,0,100,100,0,0,1,8,4,2,10,10,450,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )

    words = script.split()
    tpw   = duration / len(words)

    with codecs.open(out_file, "w", "utf-8-sig") as f:
        f.write(ASS_HEADER)
        cur = 0.0
        for word in words:
            end = cur + tpw
            styled = "{\\fscx120\\fscy120\\t(0,100,\\fscx100\\fscy100)}" + word.upper()
            f.write(f"Dialogue: 0,{ass_time(cur)},{ass_time(end)},Default,,0,0,0,,{styled}\n")
            cur = end

    log(f"Sous-titres OK ({len(words)} mots)")

# ─── ÉTAPE 4 : MONTAGE FFMPEG ────────────────────────────────────────────────
def render_video(voice_file, subs_file, phonk_file, voice_dur, out_file):
    log("Sélection B-rolls aléatoires...")

    all_clips = []
    for d in BROLLS_DIRS:
        if os.path.isdir(d):
            for f in os.listdir(d):
                if f.lower().endswith('.mp4'):
                    all_clips.append(os.path.join(d, f))

    if not all_clips:
        raise RuntimeError("Aucun B-roll .mp4 trouvé dans Script2_Brolls ou Dark_Brolls")

    clips = [random.choice(all_clips) for _ in range(5)]
    
    total_dur = voice_dur + AURA_EXTRA
    clip_dur  = total_dur / 5

    inputs = []
    for c in clips:
        inputs += ["-stream_loop", "-1", "-i", c]
    inputs += ["-i", voice_file, "-i", phonk_file]

    subs_escaped = subs_file.replace("\\", "/").replace(":", "\\:")

    fc = []
    for i in range(5):
        fc.append(
            f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            f"crop=1080:1920,setsar=1:1,"
            f"trim=duration={clip_dur:.4f},"
            f"setpts=PTS-STARTPTS[v{i}]"
        )
    fc.append("[v0][v1][v2][v3][v4]concat=n=5:v=1:a=0[vraw]")
    fc.append(f"[vraw]ass='{subs_escaped}'[vout]")
    fc.append(f"[5:a]volume=1.0,apad[a1]")
    fc.append(f"[6:a]volume=0.15,atrim=duration={total_dur:.4f}[a2]")
    fc.append("[a1][a2]amix=inputs=2:duration=longest:dropout_transition=2[aout]")

    cmd = (
        ["ffmpeg", "-y"] +
        inputs + [
            "-filter_complex", ";".join(fc),
            "-map", "[vout]",
            "-map", "[aout]",
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "23",
            "-c:a", "aac",
            "-b:a", "192k",
            "-t", f"{total_dur:.4f}",
            "-movflags", "+faststart",
            out_file
        ]
    )

    log(f"Rendu FFmpeg ({total_dur:.1f}s)...")
    proc = subprocess.Popen(
        cmd,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace"
    )
    last_err = []
    for line in proc.stderr:
        line = line.strip()
        if "time=" in line:
            ts = line.split("time=")[1].split()[0]
            print(f"    Progression: {ts}     ", end="\r")
        if "error" in line.lower() or "Error" in line:
            last_err.append(line)
    proc.wait()
    print()

    if proc.returncode != 0:
        errors = "\n".join(last_err[-5:])
        raise RuntimeError(f"FFmpeg a échoué (code {proc.returncode}):\n{errors}")

    if not os.path.exists(out_file) or os.path.getsize(out_file) < 100_000:
        raise RuntimeError("Fichier vidéo absent ou trop petit après rendu")

    size_mb = os.path.getsize(out_file) / (1024 * 1024)
    log(f"Vidéo OK : {size_mb:.1f} MB")

# ─── MAIN ────────────────────────────────────────────────────────────────────
def main():
    print("\n" + "=" * 55)
    print("  🎬  AURA MINDSET — CRÉATION VIDÉO")
    print(f"  {time.strftime('%d/%m/%Y %H:%M')}")
    print("=" * 55 + "\n")

    # Vérifier l'installation de yt-dlp
    try:
        import yt_dlp
    except ImportError:
        log("Installation de yt-dlp...")
        subprocess.run([sys.executable, "-m", "pip", "install", "yt-dlp", "-q"])
        log("yt-dlp installé avec succès.")

    theme = random.choice(THEMES)
    log(f"Thème sélectionné: {theme['title'][:50]}...")

    ts         = time.strftime("%Y%m%d_%H%M%S")
    voice_file = os.path.join(BASE_DIR, f"voix_{ts}.mp3")
    subs_file  = os.path.join(BASE_DIR, f"subs_{ts}.ass")
    video_file = os.path.join(BASE_DIR, f"short_PRET_{ts}.mp4")

    try:
        # 0. Sélectionner Phonk aléatoire 2026
        phonk_file = get_random_phonk()

        # 1. Script
        script = generate_script(theme)

        # 2. Voix
        voice_dur = generate_voice(script, voice_file)

        # 3. Sous-titres
        generate_subtitles(script, voice_dur, subs_file)

        # 4. Montage
        render_video(voice_file, subs_file, phonk_file, voice_dur, video_file)

        # Nettoyage fichiers intermédiaires
        for f in [voice_file, subs_file]:
            try:
                os.remove(f)
            except Exception:
                pass

        # Mémoriser pour le Bouton 2
        with open(READY_FILE, "w", encoding="utf-8") as f:
            json.dump({
                "video": video_file,
                "title": theme["title"],
                "desc":  theme["desc"],
                "created": time.strftime("%d/%m/%Y à %H:%M")
            }, f, ensure_ascii=False, indent=2)

        print("\n" + "=" * 55)
        print("  ✅  VIDÉO PRÊTE !")
        print(f"  📁  {os.path.basename(video_file)}")
        print(f"  📌  {theme['title'][:50]}...")
        print("\n  👉  Lance maintenant le bouton  🚀 PUBLIER YOUTUBE")
        print("=" * 55)

    except Exception as e:
        print(f"\n  ❌  ERREUR : {e}")
        import traceback
        traceback.print_exc()
        for f in [voice_file, subs_file]:
            if os.path.exists(f):
                try:
                    os.remove(f)
                except Exception:
                    pass

    input("\nAppuie sur Entrée pour fermer...")

if __name__ == "__main__":
    main()
