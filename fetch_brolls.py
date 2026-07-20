import os
import requests
import random
import sys

sys.stdout.reconfigure(encoding='utf-8')

def main():
    print("=" * 50)
    print("🔎 RECHERCHE AUTOMATIQUE DE B-ROLLS (PEXELS API)")
    print("=" * 50)
    
    api_key = os.environ.get("PEXELS_API_KEY", "")
    if not api_key:
        print("❌ Clé API Pexels manquante. Définissez la variable PEXELS_API_KEY.")
        sys.exit(1)
        
    output_dir = "Dark_Brolls"
    os.makedirs(output_dir, exist_ok=True)
    
    # Nettoyage de l'ancien dossier
    for file in os.listdir(output_dir):
        if file.endswith(".mp4"):
            os.remove(os.path.join(output_dir, file))
            
    # Mots-clés sombres aléatoires pour varier les vidéos à chaque exécution
    queries = ["dark aesthetic", "dark silhouette", "night street", "dark shadow", "night drive", "moody dark"]
    query = random.choice(queries)
    
    print(f"Recherche de vidéos avec le mot-clé : '{query}'...")
    
    valid_videos = []
    page = 1
    
    # Mots-clés de validation stricte (le "Gardien Automatique")
    # La vidéo DOIT contenir au moins l'un de ces mots dans son titre/URL pour être acceptée.
    strict_keywords = ["dark", "night", "black", "shadow", "silhouette", "moody", "rain", "storm", "gothic", "midnight"]
    
    while len(valid_videos) < 5 and page <= 3:
        url = f"https://api.pexels.com/videos/search?query={query}&orientation=portrait&size=medium&per_page=30&page={page}"
        headers = {"Authorization": api_key}
        
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code != 200:
            print(f"❌ Erreur API Pexels ({response.status_code}) : {response.text}")
            sys.exit(1)
            
        data = response.json()
        videos = data.get("videos", [])
        
        if not videos:
            break
            
        for video in videos:
            video_url = video.get("url", "").lower()
            
            # Vérification Automatique
            is_valid = any(kw in video_url for kw in strict_keywords)
            
            if is_valid and video not in valid_videos:
                valid_videos.append(video)
            
            if len(valid_videos) >= 5:
                break
                
        page += 1
    
    if len(valid_videos) < 5:
        print(f"⚠️ Seulement {len(valid_videos)} vidéos strictement validées ont été trouvées. Duplication pour atteindre 5.")
        if len(valid_videos) == 0:
            print("❌ Aucune vidéo correspondant aux critères stricts n'a été trouvée.")
            sys.exit(1)
        # On duplique pour atteindre 5
        while len(valid_videos) < 5:
            valid_videos.append(random.choice(valid_videos))
            
    print(f"✅ 5 vidéos approuvées par le Gardien Automatique. Début du téléchargement...")
    
    for i, video in enumerate(valid_videos):
        # Chercher le fichier vidéo avec la meilleure qualité (souvent sd 1080x1920 ou hd)
        video_files = video.get("video_files", [])
        # Filtrer pour les fichiers mp4
        video_files = [f for f in video_files if f.get("file_type") == "video/mp4"]
        
        # Prendre la plus haute qualité disponible
        video_files.sort(key=lambda x: x.get("width", 0) * x.get("height", 0), reverse=True)
        
        if not video_files:
            continue
            
        download_link = video_files[0]["link"]
        filepath = os.path.join(output_dir, f"scene_{i+1}.mp4")
        
        print(f"  ⬇️ Téléchargement {i+1}/5...")
        try:
            vid_resp = requests.get(download_link, stream=True, timeout=10)
            with open(filepath, "wb") as f:
                for chunk in vid_resp.iter_content(chunk_size=8192):
                    f.write(chunk)
        except Exception as e:
            print(f"  ❌ Erreur de téléchargement : {e}")
                
    print(f"\n✅ Les 5 vidéos 'Dark' ont été téléchargées dans le dossier {output_dir}/")

if __name__ == "__main__":
    main()
