import sys
import os
import time
from google import genai
from google.genai import types

def main():
    with open("gemini_key.txt", "r") as f:
        api_key = f.read().strip()

    with open("script_gemini_tags.txt", "r", encoding="utf-8") as f:
        text = f.read().strip()

    client = genai.Client(api_key=api_key)
    
    # Voix masculines de Gemini
    voices = ["Fenrir", "Charon", "Puck"]
    
    for voice in voices:
        print(f"Generation voix : {voice}...")
        success = False
        response = None
        
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model="gemini-2.5-flash-preview-tts",
                    contents=text,
                    config=types.GenerateContentConfig(
                        response_modalities=["AUDIO"],
                        speech_config=types.SpeechConfig(
                            voice_config=types.VoiceConfig(
                                prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                    voice_name=voice
                                )
                            )
                        )
                    )
                )
                success = True
                break
            except Exception as e:
                print(f"Erreur {voice} (tentative {attempt+1}/3): {e}")
                time.sleep(3)
        
        if not success or response is None:
            print(f"ECHEC total pour {voice}, on passe a la suivante.")
            continue
        
        temp_pcm = f"temp_{voice}.pcm"
        output_mp3 = f"echantillon_gemini_{voice}.mp3"
        
        audio_data = None
        for part in response.candidates[0].content.parts:
            if part.inline_data:
                audio_data = part.inline_data.data
                break
        
        if audio_data:
            with open(temp_pcm, "wb") as f:
                f.write(audio_data)
            print(f"Conversion MP3 pour {voice}...")
            os.system(f'ffmpeg -y -f s16le -ar 24000 -ac 1 -i {temp_pcm} -b:a 192k {output_mp3} -loglevel error')
            os.remove(temp_pcm)
            print(f"Fichier cree : {output_mp3}")
        else:
            print(f"Aucune donnee audio pour {voice}")

if __name__ == "__main__":
    main()
