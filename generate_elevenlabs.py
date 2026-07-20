import os
import requests
import sys

sys.stdout.reconfigure(encoding='utf-8')

def main():
    print("=" * 50)
    print("🎙️ GÉNÉRATION DE LA VOIX OFF (ELEVENLABS - BOSS MODE)")
    print("=" * 50)
    
    api_key = os.environ.get("ELEVENLABS_API_KEY", "")
    if not api_key:
        print("❌ Clé API ElevenLabs manquante. Définissez la variable ELEVENLABS_API_KEY.")
        sys.exit(1)
        
    script_file = "script_le_poids_du_silence.txt"
    if not os.path.exists(script_file):
        print(f"❌ Fichier script introuvable : {script_file}")
        sys.exit(1)
        
    with open(script_file, "r", encoding="utf-8") as f:
        text = f.read().strip()
        
    # George Voice ID (Voix profonde et rauque)
    voice_id = "JBFqnCBsd6RMkjVDRZzb"
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    
    headers = {
        "Accept": "audio/mpeg",
        "Content-Type": "application/json",
        "xi-api-key": api_key
    }
    
    # eleven_multilingual_v2 est indispensable pour parler français
    data = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {
            "stability": 0.5,
            "similarity_boost": 0.75,
            "style": 0.5,  # 50% d'exagération du style (émotion)
            "use_speaker_boost": True
        }
    }
    
    print(f"Connexion à ElevenLabs (Voix : George - Profonde et émotive)...")
    
    response = requests.post(url, json=data, headers=headers)
    
    if response.status_code != 200:
        print(f"❌ Erreur API ElevenLabs ({response.status_code}) : {response.text}")
        sys.exit(1)
        
    output_file = "voix_off_le_poids_du_silence.mp3"
    with open(output_file, "wb") as f:
        for chunk in response.iter_content(chunk_size=1024):
            if chunk:
                f.write(chunk)
                
    print(f"✅ Voix générée avec succès : {output_file}")

if __name__ == "__main__":
    main()
