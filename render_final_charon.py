#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Rendu final "Le Poids du Silence" — Version Charon
5 scènes B-roll + voix Charon + phonk + sous-titres word-by-word
Format : 1080x1920 (Shorts/TikTok)
"""
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8')

BROLLS_DIR = "Script2_Brolls"
AUDIO_VOICE = "voix_off_le_poids_du_silence.mp3"
AUDIO_BG    = "phonk_bg.mp3"
SUBTITLES   = "subtitles_word_by_word.ass"
OUTPUT      = "le_poids_du_silence_FINAL.mp4"
DURATION_FILE = "voice_duration.txt"

# ─── Durée ──────────────────────────────────────────────────────────────────
with open(DURATION_FILE) as f:
    voice_dur = float(f.read().strip())

total_dur = voice_dur + 15.0   # 15s d'aura après la voix
clip_dur  = total_dur / 5      # chaque scène = 1/5 de la durée totale

print(f"Voix    : {voice_dur:.2f}s")
print(f"Total   : {total_dur:.2f}s")
print(f"Par clip: {clip_dur:.2f}s")

# ─── B-rolls (ordre imposé) ──────────────────────────────────────────────────
scene_order = [
    "scene1_lion.mp4",
    "scene2_pluie.mp4",
    "scene3_poing.mp4",
    "scene4_voiture.mp4",
    "scene5_silhouette.mp4",
]
clips = [os.path.join(BROLLS_DIR, s) for s in scene_order]

missing = [c for c in clips if not os.path.exists(c)]
if missing:
    print(f"ERREUR - Fichiers manquants : {missing}")
    sys.exit(1)

# ─── Construction FFmpeg ─────────────────────────────────────────────────────
inputs = []
for c in clips:
    inputs += ["-stream_loop", "-1", "-i", c]
inputs += ["-i", AUDIO_VOICE, "-i", AUDIO_BG]

idx_voice = len(clips)
idx_music = len(clips) + 1

fc = []
# Vidéo : scale + crop + trim pour chaque clip
for i in range(len(clips)):
    fc.append(
        f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,"
        f"crop=1080:1920,trim=duration={clip_dur:.4f},setpts=PTS-STARTPTS[v{i}]"
    )

# Concat
concat_in = "".join(f"[v{i}]" for i in range(len(clips)))
fc.append(f"{concat_in}concat=n={len(clips)}:v=1:a=0[vraw]")

# Sous-titres ASS
# Sur Windows, le chemin doit être formaté avec des slashes échappés
sub_path = SUBTITLES.replace("\\", "/").replace(":", "\\:")
fc.append(f"[vraw]ass='{SUBTITLES}'[vout]")

# Audio
fc.append(f"[{idx_voice}:a]volume=1.0,apad[a1]")
fc.append(f"[{idx_music}:a]volume=0.15,atrim=duration={total_dur:.4f}[a2]")
fc.append("[a1][a2]amix=inputs=2:duration=longest:dropout_transition=2[aout]")

filter_str = ";".join(fc)

cmd = [
    "ffmpeg", "-y",
] + inputs + [
    "-filter_complex", filter_str,
    "-map", "[vout]",
    "-map", "[aout]",
    "-c:v", "libx264",
    "-preset", "fast",
    "-crf", "23",
    "-c:a", "aac",
    "-b:a", "192k",
    "-t", str(total_dur),
    "-movflags", "+faststart",
    OUTPUT
]

print("\n=== LANCEMENT FFmpeg ===")
print(" ".join(cmd[:8]) + " ...")

proc = subprocess.Popen(cmd, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
for line in proc.stderr:
    if "time=" in line or "Error" in line.lower() or "error" in line:
        print(line.strip())

proc.wait()

if proc.returncode == 0:
    size_mb = os.path.getsize(OUTPUT) / (1024*1024)
    print(f"\n✅ VIDEO FINALE : {OUTPUT} ({size_mb:.1f} MB)")
else:
    print(f"\n❌ FFmpeg a échoué (code {proc.returncode})")
    sys.exit(1)

# ─── Metadata YouTube ────────────────────────────────────────────────────────
metadata = """TITRE
Le Poids du Silence

DESCRIPTION
Ils riront de tes ambitions. Ils te diront que tu vises trop haut.
Ne discute pas. Ne te justifie jamais.
Laisse ton succès faire tout le bruit à ta place.
Travaille dans le silence. Et disparais jusqu'à ce que tu sois intouchable.

#Motivation #Mindset #AuraMindset #Silence #Success #DarkMotivation #Shorts

TAGS
motivation française, mindset, dark motivation, aura mindset, silence, succès, travail, ambition, inspiration, shorts motivation

CATEGORIE
22 (Personnes et blogs)

LANGUE
fr

VIGNETTE SUGGÉRÉE
Lion rugissant en noir et blanc avec texte "LE POIDS DU SILENCE"

HEURE DE PUBLICATION RECOMMANDÉE
Vendredi 19h00 (heure de Paris)
"""

with open("metadata.txt", "w", encoding="utf-8") as f:
    f.write(metadata)

print("\n✅ metadata.txt généré.")
print("\n=== PRODUCTION TERMINÉE ===")
print(f"  Video  : {os.path.abspath(OUTPUT)}")
print(f"  Meta   : {os.path.abspath('metadata.txt')}")
