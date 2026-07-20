import sys
from google import genai
from google.genai import types

def main():
    with open("gemini_key.txt", "r") as f:
        api_key = f.read().strip()

    client = genai.Client(api_key=api_key)
    
    models_to_test = [
        "gemini-2.5-flash-preview-tts",
        "gemini-3.1-flash-tts-preview",
        "gemini-2.5-flash-native-audio-latest"
    ]
    
    text = "Test de voix audio."
    
    for model_name in models_to_test:
        print(f"Testing model: {model_name}...")
        try:
            response = client.models.generate_content(
                model=model_name,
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
            
            audio_data = None
            for part in response.candidates[0].content.parts:
                if part.inline_data:
                    audio_data = part.inline_data.data
                    break
            
            if audio_data:
                print(f"✅ Success with {model_name}! Data length: {len(audio_data)}")
                return
            else:
                print(f"❌ No audio data returned by {model_name}")
        except Exception as e:
            print(f"❌ Error with {model_name}: {e}")

if __name__ == "__main__":
    main()
