import sys
import os
from google import genai
from google.genai import types

sys.stdout.reconfigure(encoding='utf-8')

def main():
    print("=" * 50)
    print("🎙️ GÉNÉRATION DE LA VOIX OFF (GOOGLE GEMINI-TTS)")
    print("=" * 50)
    
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        print("❌ Clé API Google Gemini manquante. Définissez la variable GEMINI_API_KEY.")
        sys.exit(1)
        
    script_file = "script_le_poids_du_silence.txt"
    if not os.path.exists(script_file):
        print(f"❌ Fichier script introuvable : {script_file}")
        sys.exit(1)
        
    with open(script_file, "r", encoding="utf-8") as f:
        text = f.read().strip()

    client = genai.Client(api_key=api_key)
    
    print(f"Connexion a Google Gemini (Voix : Charon - Dynamique et Naturelle)...")
    
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash-preview-tts',
            contents=text,
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(
                            voice_name="Charon"
                        )
                    )
                )
            )
        )
        
        output_file = "voix_off_le_poids_du_silence.mp3"
        temp_pcm = "temp_voice.pcm"
        
        audio_data = None
        for part in response.candidates[0].content.parts:
            if part.inline_data:
                audio_data = part.inline_data.data
                break
                
        if not audio_data:
            print("ERREUR : Aucune donnee audio retournee par Gemini.")
            sys.exit(1)
            
        # Sauvegarde du PCM brut
        with open(temp_pcm, "wb") as f:
            f.write(audio_data)
            
        # Conversion PCM brut (16-bit little-endian, 24kHz, mono) -> MP3
        print("Conversion du format brut PCM vers MP3...")
        os.system(f'ffmpeg -y -f s16le -ar 24000 -ac 1 -i {temp_pcm} -b:a 192k {output_file} -loglevel error')
        os.remove(temp_pcm)
        
        print(f"Voix generee avec succes : {output_file}")
    except Exception as e:
        print(f"ERREUR API Google Gemini : {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
