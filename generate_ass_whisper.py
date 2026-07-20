import codecs
import json
import warnings
import sys

sys.stdout.reconfigure(encoding='utf-8')

# Ignorer les warnings de PyTorch
warnings.filterwarnings("ignore")

try:
    import whisper_timestamped as whisper
except ImportError:
    print("Erreur : whisper_timestamped n'est pas installé. Veuillez relancer après installation.")
    sys.exit(1)

# Style pour Shorts : Centré, police Impact ou Arial Black, Jaune avec gros contour noir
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

def main():
    audio_file = "voix_off_le_poids_du_silence.mp3"
    print(f"🔄 Chargement du modèle Whisper 'tiny' (très rapide)...")
    model = whisper.load_model("tiny", device="cpu")
    
    print(f"🎙️ Analyse audio de '{audio_file}' pour extraire les mots...")
    result = whisper.transcribe(model, audio_file, language="fr")
    
    # Récupérer tous les mots avec leurs timestamps
    all_words = []
    for segment in result["segments"]:
        for word in segment["words"]:
            text = word["text"].strip().upper()
            if text:
                all_words.append({
                    "text": text,
                    "start": word["start"],
                    "end": word["end"]
                })
                
    if not all_words:
        print("❌ Aucun mot détecté dans l'audio.")
        sys.exit(1)
        
    print(f"✅ {len(all_words)} mots détectés. Génération du fichier ASS...")
    
    output_ass = "subtitles_word_by_word.ass"
    with codecs.open(output_ass, "w", "utf-8-sig") as f:
        f.write(ASS_HEADER)
        
        for i, w in enumerate(all_words):
            word_start = w["start"]
            
            # Déterminer la fin de l'affichage du mot
            # S'il y a un mot suivant et que l'écart est court, on l'affiche jusqu'au mot suivant
            # Sinon, on l'affiche jusqu'à sa fin + 0.3s max
            if i < len(all_words) - 1:
                next_start = all_words[i+1]["start"]
                # Si le prochain mot arrive dans moins d'une seconde, on relie les deux
                if next_start - w["end"] < 1.0:
                    word_end = next_start
                else:
                    word_end = w["end"] + 0.3
            else:
                word_end = w["end"] + 0.3
                
            # Effet de Pop (Zoom-in) pour rendre l'apparition plus dynamique
            # \t(0,100,\fscx100\fscy100) : passe de 120% à 100% en 100ms
            text_styled = f"{{\\fscx120\\fscy120\\t(0,100,\\fscx100\\fscy100)}}{w['text']}"
            
            start_ass = float_to_ass_time(word_start)
            end_ass = float_to_ass_time(word_end)
            
            f.write(f"Dialogue: 0,{start_ass},{end_ass},Default,,0,0,0,,{text_styled}\n")
            
    print(f"✅ Fichier '{output_ass}' généré avec succès avec une synchro millimétrée !")
    
    # On sauvegarde la durée totale de la voix pour le script suivant
    voice_duration = all_words[-1]["end"]
    with open("voice_duration.txt", "w") as f:
        f.write(str(voice_duration))

if __name__ == "__main__":
    main()
