import os
import sys
import urllib.request
import json

def generate_voiceover(api_key, text, output_file):
    print(f"Génération de la voix off avec Fish Audio...")
    
    url = "https://api.fish.audio/v1/tts"
    
    # Payload basique pour Fish Audio (peut nécessiter un voice_id spécifique selon leurs docs)
    data = {
        "text": text,
        # "reference_id": "VOICE_ID" # L'ID de la voix si vous en avez une spécifique
    }
    
    # Encodage en JSON
    json_data = json.dumps(data).encode('utf-8')
    
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json'
    }
    
    req = urllib.request.Request(url, data=json_data, headers=headers, method='POST')
    
    try:
        with urllib.request.urlopen(req) as response:
            audio_content = response.read()
            with open(output_file, 'wb') as f:
                f.write(audio_content)
            print(f"Succès ! L'audio a été sauvegardé dans : {output_file}")
    except urllib.error.HTTPError as e:
        print(f"Erreur HTTP {e.code}: {e.reason}")
        error_msg = e.read().decode('utf-8')
        print(f"Détails : {error_msg}")
    except Exception as e:
        print(f"Erreur inattendue : {e}")

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    
    API_KEY = os.environ.get("FISH_AUDIO_API_KEY", "")
    if not API_KEY:
        print("ERREUR : La variable d'environnement FISH_AUDIO_API_KEY est manquante.")
        sys.exit(1)
        
    if not API_KEY:
        print("ERREUR : La clé API Fish Audio est vide.")
        sys.exit(1)
        
    TEXT = """Ils riront de tes ambitions.
Ils te diront que tu vises trop haut. 
Que tu devrais être réaliste.
Ne discute pas. Ne te justifie jamais.
Laisse ton succès faire tout le bruit à ta place.
Travaille dans le silence. 
Et disparais jusqu'à ce que tu sois intouchable."""

    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'voix_off_le_poids_du_silence.mp3')
    
    generate_voiceover(API_KEY, TEXT, output_path)
