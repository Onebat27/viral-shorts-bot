"""
Script de téléchargement automatique de vidéos B-roll "dark cinematic motivation"
Source : Pexels API (gratuite et légale)

Fonctionnement :
1. Supprime les anciennes vidéos du dossier cible
2. Cherche 6 nouvelles vidéos correspondant aux mots-clés
3. Ne télécharge jamais 2 fois la même vidéo (historique conservé dans downloaded_history.json)
4. Place les fichiers dans le dossier Script2_Brolls

Configuration requise : une clé API Pexels gratuite -> https://www.pexels.com/api/
"""

import os
import json
import random
import requests

# ============ CONFIGURATION ============
PEXELS_API_KEY = os.environ.get("PEXELS_API_KEY", "")
DOWNLOAD_FOLDER = r"C:\Users\Onel Bat\Desktop\Aura_Mindset\Script2_Brolls"
HISTORY_FILE = os.path.join(DOWNLOAD_FOLDER, "downloaded_history.json")
NUMBER_OF_VIDEOS = 6

# Mots-clés utilisés pour la recherche (mélange aléatoire à chaque lancement)
KEYWORDS = [
    "dark cinematic",
    "moody motivation",
    "dark aesthetic",
    "silhouette dramatic",
    "night city cinematic",
    "storm clouds dark",
    "lone figure walking",
    "rain window dark mood",
    "fog forest cinematic",
    "dark sky motivation",
]

MIN_WIDTH = 1080  # qualité minimale acceptée (portrait ou paysage HD)


# ============ FONCTIONS ============

def load_history():
    """Charge la liste des IDs de vidéos déjà téléchargées."""
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()


def save_history(history):
    """Sauvegarde la liste des IDs téléchargés."""
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(list(history), f, ensure_ascii=False, indent=2)


def clear_old_videos():
    """Supprime toutes les vidéos existantes dans le dossier cible (garde l'historique JSON)."""
    if not os.path.exists(DOWNLOAD_FOLDER):
        os.makedirs(DOWNLOAD_FOLDER)
        return
    for filename in os.listdir(DOWNLOAD_FOLDER):
        if filename.lower().endswith((".mp4", ".mov", ".avi", ".mkv")):
            os.remove(os.path.join(DOWNLOAD_FOLDER, filename))
    print("Anciennes vidéos supprimées.")


def search_videos(query, per_page=15):
    """Cherche des vidéos sur Pexels pour un mot-clé donné."""
    url = "https://api.pexels.com/videos/search"
    headers = {"Authorization": PEXELS_API_KEY}
    params = {"query": query, "per_page": per_page, "orientation": "portrait"}
    response = requests.get(url, headers=headers, params=params, timeout=30)
    response.raise_for_status()
    return response.json().get("videos", [])


def pick_best_video_file(video):
    """Choisit le meilleur fichier vidéo (qualité HD, mp4) parmi les fichiers proposés."""
    candidates = [
        f for f in video.get("video_files", [])
        if f.get("file_type") == "video/mp4" and f.get("width", 0) >= MIN_WIDTH
    ]
    if not candidates:
        candidates = video.get("video_files", [])
    if not candidates:
        return None
    candidates.sort(key=lambda f: f.get("width", 0), reverse=True)
    return candidates[0]


def download_video(url, filepath):
    """Télécharge un fichier vidéo depuis une URL directe."""
    with requests.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        with open(filepath, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)


def main():
    if PEXELS_API_KEY == "COLLE_TA_CLE_API_ICI":
        print("ERREUR : tu dois d'abord coller ta clé API Pexels dans le script (variable PEXELS_API_KEY).")
        input("Appuie sur Entrée pour fermer...")
        return

    print("=== Démarrage du script B-roll ===")
    clear_old_videos()
    history = load_history()

    downloaded_count = 0
    attempts = 0
    max_attempts = 8
    shuffled_keywords = KEYWORDS.copy()
    random.shuffle(shuffled_keywords)

    keyword_index = 0

    while downloaded_count < NUMBER_OF_VIDEOS and attempts < max_attempts:
        keyword = shuffled_keywords[keyword_index % len(shuffled_keywords)]
        keyword_index += 1
        attempts += 1

        print(f"Recherche : '{keyword}'...")
        try:
            videos = search_videos(keyword)
        except Exception as e:
            print(f"Erreur de recherche pour '{keyword}': {e}")
            continue

        random.shuffle(videos)

        for video in videos:
            if downloaded_count >= NUMBER_OF_VIDEOS:
                break

            video_id = str(video["id"])
            if video_id in history:
                continue  # déjà téléchargée avant

            best_file = pick_best_video_file(video)
            if not best_file:
                continue

            filename = f"broll_{video_id}.mp4"
            filepath = os.path.join(DOWNLOAD_FOLDER, filename)

            try:
                print(f"Téléchargement : {filename}...")
                download_video(best_file["link"], filepath)
                history.add(video_id)
                downloaded_count += 1
                print(f"OK ({downloaded_count}/{NUMBER_OF_VIDEOS})")
            except Exception as e:
                print(f"Échec du téléchargement pour {video_id}: {e}")

    save_history(history)

    if downloaded_count < NUMBER_OF_VIDEOS:
        print(f"Attention : seulement {downloaded_count}/{NUMBER_OF_VIDEOS} vidéos téléchargées "
              f"(stock épuisé pour ces mots-clés, réessaie plus tard ou ajoute des mots-clés).")
    else:
        print(f"Terminé : {downloaded_count} nouvelles vidéos téléchargées dans {DOWNLOAD_FOLDER}")

    input("Appuie sur Entrée pour fermer...")


if __name__ == "__main__":
    main()
