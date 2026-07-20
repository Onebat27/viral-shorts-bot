"""
Script de configuration initiale des 3 chaines dans la base de donnees.
A executer UNE SEULE FOIS apres le demarrage du Dashboard.
"""
import os
import json
import sys
import psycopg2

# Ajouter le dossier racine au sys.path pour importer db_connection
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from db_connection import get_db_connection

# Fix encodage Windows
sys.stdout.reconfigure(encoding='utf-8')

CHANNELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "channels")

# Configuration des 3 chaines
CHANNELS = [
    {
        "channel_name": "Aura Mindset",
        "niche": "Dark Motivation",
        "language": "fr",
        "maturity": "exploitation",
        "voice_name": "Charon"
    },
    {
        "channel_name": "Beyond Human",
        "niche": "Dark Motivation",
        "language": "fr",
        "maturity": "exploration",
        "voice_name": "Fenrir"
    },
    {
        "channel_name": "NextMind",
        "niche": "Dark Motivation",
        "language": "fr",
        "maturity": "exploration",
        "voice_name": "Puck"
    }
]

def seed():
    conn = get_db_connection()
    c = conn.cursor()

    print("Insertion des chaines dans la base de donnees...")
    print("=" * 50)

    for ch in CHANNELS:
        try:
            c.execute("""
                INSERT INTO channels (channel_name, niche, language, maturity, voice_name)
                VALUES (%s, %s, %s, %s, %s)
            """, (ch["channel_name"], ch["niche"], ch["language"], ch["maturity"], ch["voice_name"]))
            print(f"OK - '{ch['channel_name']}' ajoutee (Mode: {ch['maturity'].upper()}, Voix: {ch['voice_name']})")
        except psycopg2.IntegrityError:
            conn.rollback() # Important dans postgres en cas d'erreur
            c.execute("""
                UPDATE channels SET niche=%s, language=%s, maturity=%s, voice_name=%s
                WHERE channel_name=%s
            """, (ch["niche"], ch["language"], ch["maturity"], ch["voice_name"], ch["channel_name"]))
            print(f"UPDATE - '{ch['channel_name']}' deja presente -> mise a jour.")

        # Synchroniser config.json du dossier physique
        channel_dir = os.path.join(CHANNELS_DIR, ch["channel_name"])
        os.makedirs(channel_dir, exist_ok=True)
        config_path = os.path.join(channel_dir, "config.json")
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump({
                "maturity": ch["maturity"],
                "niche": ch["niche"],
                "language": ch["language"],
                "voice_name": ch["voice_name"]
            }, f, indent=2, ensure_ascii=False)
        print(f"   config.json synchronise")

    conn.commit()
    conn.close()

    print("=" * 50)
    print("Configuration terminee ! Rafraichis le Dashboard.")

if __name__ == "__main__":
    seed()
