import os
import asyncio
import edge_tts

TEXT = """Ils riront de tes ambitions.
Ils te diront que tu vises trop haut. 
Que tu devrais être réaliste.
Ne discute pas. Ne te justifie jamais.
Laisse ton succès faire tout le bruit à ta place.
Travaille dans le silence. 
Et disparais jusqu'à ce que tu sois intouchable."""

# fr-FR-HenriNeural est la voix française de Microsoft Azure (utilisée par Clipchamp)
# C'est une voix masculine, grave, de type "documentaire" parfaite pour la psychologie.
VOICE = "fr-FR-HenriNeural"

# On diminue un peu la vitesse pour donner un ton plus dramatique et posé.
RATE = "-10%" 

async def generate_voiceover():
    output_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'voix_off_le_poids_du_silence.mp3')
    print(f"Génération de la voix off avec Clipchamp (Azure TTS - Voix : {VOICE})...")
    
    communicate = edge_tts.Communicate(TEXT, VOICE, rate=RATE)
    await communicate.save(output_file)
    
    print(f"Succès ! L'audio a été sauvegardé dans : {output_file}")

if __name__ == "__main__":
    asyncio.run(generate_voiceover())
