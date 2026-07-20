import sys, os
from google import genai
from google.genai import types

def main():
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        print("ERREUR: Variable GEMINI_API_KEY manquante")
        sys.exit(1)

    client = genai.Client(api_key=api_key)
    text = "Test rapide"
    
    response = client.models.generate_content(
        model="gemini-2.5-flash-preview-tts",
        contents=text,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name="Fenrir"
                    )
                )
            )
        )
    )
    
    for part in response.candidates[0].content.parts:
        if part.inline_data:
            print(f"Mime type: {part.inline_data.mime_type}")
            return

if __name__ == "__main__":
    main()
