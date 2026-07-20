#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Génère subtitles_word_by_word.ass depuis la durée réelle de la voix off Charon
en utilisant whisper pour la transcription temporelle exacte.
"""
import sys
import os
import subprocess

sys.stdout.reconfigure(encoding='utf-8')

VOICE_FILE = "voix_off_le_poids_du_silence.mp3"
ASS_OUT = "subtitles_word_by_word.ass"
DURATION_OUT = "voice_duration.txt"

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

def float_to_ass_time(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def get_audio_duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path],
        capture_output=True, text=True
    )
    return float(result.stdout.strip())

def main():
    # Essayer whisper d'abord
    try:
        import whisper
        print("Transcription avec Whisper...")
        model = whisper.load_model("base")
        result = model.transcribe(VOICE_FILE, language="fr", word_timestamps=True)
        
        duration = get_audio_duration(VOICE_FILE)
        with open(DURATION_OUT, "w") as f:
            f.write(str(round(duration, 2)))
        print(f"Duree voix: {duration:.2f}s")
        
        with open(ASS_OUT, "w", encoding="utf-8-sig") as f:
            f.write(ASS_HEADER)
            for seg in result["segments"]:
                if "words" not in seg:
                    continue
                for w in seg["words"]:
                    word = w["word"].strip().upper()
                    if not word:
                        continue
                    start_ass = float_to_ass_time(w["start"])
                    end_ass = float_to_ass_time(w["end"])
                    text_styled = f"{{\\fscx120\\fscy120\\t(0,100,\\fscx100\\fscy100)}}{word}"
                    f.write(f"Dialogue: 0,{start_ass},{end_ass},Default,,0,0,0,,{text_styled}\n")
        
        print(f"ASS genere: {ASS_OUT}")
        return True
        
    except ImportError:
        print("Whisper non disponible, utilisation des timings manuels calibrés.")
        return False

def fallback_manual():
    """Timings manuels calibrés sur l'audio Charon réel (~17.5s)"""
    duration = get_audio_duration(VOICE_FILE)
    with open(DURATION_OUT, "w") as f:
        f.write(str(round(duration, 2)))
    print(f"Duree voix: {duration:.2f}s")
    
    # Timings calibrés proportionnellement à la durée réelle
    ratio = duration / 17.5  # durée de référence
    
    raw_lines = [
        # (texte, start_ref, end_ref)
        ("ILS",        0.24, 0.46),
        ("RIRONT",     0.46, 0.88),
        ("DE",         0.88, 1.06),
        ("TES",        1.06, 1.22),
        ("AMBITIONS.", 1.22, 2.26),
        ("ILS",        2.26, 2.52),
        ("TE",         2.52, 2.68),
        ("DIRONT",     2.68, 2.98),
        ("QUE",        2.98, 3.18),
        ("TU",         3.18, 3.34),
        ("VISES",      3.34, 3.58),
        ("TROP",       3.58, 4.32),
        ("HAUT.",      4.32, 4.80),
        ("QUE",        4.80, 5.00),
        ("TU",         5.00, 5.14),
        ("DEVRAIS",    5.14, 5.44),
        ("ÊTRE",       5.44, 5.74),
        ("RÉALISTE.",  5.74, 6.80),
        ("NE",         6.80, 7.00),
        ("DISCUTE",    7.00, 7.42),
        ("PAS.",       7.42, 8.18),
        ("NE",         8.18, 8.34),
        ("TE",         8.34, 8.48),
        ("JUSTIFIE",   8.48, 9.00),
        ("JAMAIS.",    9.00, 10.04),
        ("LAISSE",    10.04, 10.32),
        ("TON",       10.32, 10.50),
        ("SUCCÈS",    10.50, 10.90),
        ("FAIRE",     10.90, 11.08),
        ("TOUT",      11.08, 11.18),
        ("LE",        11.18, 11.28),
        ("BRUIT",     11.28, 11.54),
        ("À",         11.54, 11.62),
        ("TA",        11.62, 11.78),
        ("PLACE.",    11.78, 12.80),
        ("TRAVAILLE", 12.80, 13.34),
        ("DANS",      13.34, 13.46),
        ("LE",        13.46, 13.56),
        ("SILENCE.",  13.56, 14.60),
        ("ET",        14.60, 14.82),
        ("DISPARAIS", 14.82, 15.70),
        ("JUSQU'À",   15.70, 16.14),
        ("CE",        16.14, 16.18),
        ("QUE",       16.18, 16.36),
        ("TU",        16.36, 16.44),
        ("SOIS",      16.44, 16.62),
        ("INTOUCHABLE.", 16.62, 17.48),
    ]
    
    with open(ASS_OUT, "w", encoding="utf-8-sig") as f:
        f.write(ASS_HEADER)
        for word, s, e in raw_lines:
            s2 = s * ratio
            e2 = e * ratio
            start_ass = float_to_ass_time(s2)
            end_ass = float_to_ass_time(e2)
            text_styled = f"{{\\fscx120\\fscy120\\t(0,100,\\fscx100\\fscy100)}}{word}"
            f.write(f"Dialogue: 0,{start_ass},{end_ass},Default,,0,0,0,,{text_styled}\n")
    
    print(f"ASS genere (timings manuels): {ASS_OUT}")

if __name__ == "__main__":
    if not main():
        fallback_manual()
