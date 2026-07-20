import os
import subprocess
import sys

import argparse

sys.stdout.reconfigure(encoding='utf-8')

def main():
    parser = argparse.ArgumentParser(description="Rendu vidéo FFmpeg")
    parser.add_argument("--brolls_dir", type=str, default="Script2_Brolls", help="Dossier contenant les B-rolls")
    args = parser.parse_args()

    print("=" * 50)
    print("🎬 GÉNÉRATION LOCALE - LE POIDS DU SILENCE (VERSION FINALE SYNCHRO + EXTENSION)")
    print("=" * 50)
    
    # Lecture de la durée de la voix (générée par Whisper)
    try:
        with open("voice_duration.txt", "r") as f:
            voice_duration = float(f.read().strip())
    except FileNotFoundError:
        print("❌ Fichier voice_duration.txt introuvable. Avez-vous lancé generate_ass_whisper.py ?")
        sys.exit(1)
        
    # Le son de fond continue 15 secondes de plus
    total_duration = voice_duration + 15.0
    print(f"Durée voix-off : {voice_duration:.2f}s")
    print(f"Durée totale de la vidéo (avec les 15s d'Aura) : {total_duration:.2f}s")
    
    # 1. Définition des fichiers sources
    brolls_dir = args.brolls_dir
    
    # Récupérer toutes les vidéos mp4 du dossier
    available_clips = [os.path.join(brolls_dir, f) for f in os.listdir(brolls_dir) if f.endswith(".mp4")]
    if not available_clips:
        print(f"❌ Aucune vidéo .mp4 trouvée dans {brolls_dir}.")
        sys.exit(1)
        
    clips = []
    # On a besoin de 5 clips pour la timeline
    for i in range(5):
        clips.append(available_clips[i % len(available_clips)])
    
    # On divise la durée totale équitablement entre les clips
    clip_duration = total_duration / len(clips)
    
    audio_voice = "voix_off_le_poids_du_silence.mp3"
    audio_bg = "phonk_bg.mp3"
    subtitles = "subtitles_word_by_word.ass"
    output_file = "le_poids_du_silence_LOCAL.mp4"
    
    # 2. Construction de la commande FFmpeg (Filter Complex)
    inputs = []
    for c in clips:
        # Loop 1 permet de boucler la vidéo si le clip est plus court que clip_duration
        inputs.extend(["-stream_loop", "-1", "-i", c])
    inputs.extend(["-i", audio_voice])
    inputs.extend(["-i", audio_bg])
    
    # Filtres vidéo
    filter_complex = []
    for i, c in enumerate(clips):
        # Chaque vidéo est redimensionnée à 1080x1920 (crop centré) puis coupée à clip_duration
        # Puisque les inputs ont -stream_loop -1, trim garantit qu'on prend juste la durée qu'on veut, même si ça boucle
        filter_complex.append(f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,trim=duration={clip_duration},setpts=PTS-STARTPTS[v{i}]")
        
    # Concaténation des clips vidéo
    concat_inputs = "".join([f"[v{i}]" for i in range(len(clips))])
    filter_complex.append(f"{concat_inputs}concat=n={len(clips)}:v=1:a=0[vout_raw]")
    
    # Application des sous-titres ASS sur la vidéo finale
    filter_complex.append(f"[vout_raw]ass='{subtitles}'[vout]")
    
    # Filtres audio
    idx_voice = len(clips)
    idx_music = len(clips) + 1
    
    # L'audio de la voix off est "pad" (apad) avec du silence pour ne pas couper prématurément le mix final
    filter_complex.append(f"[{idx_voice}:a]volume=1.0,apad[a1]")
    # La musique Phonk est baissée (0.15) et on ne garde que la durée totale de la vidéo (atrim)
    filter_complex.append(f"[{idx_music}:a]volume=0.15,atrim=duration={total_duration}[a2]")
    
    # On mixe les deux. duration=longest va prendre la durée la plus longue (la musique, qui fait total_duration)
    filter_complex.append("[a1][a2]amix=inputs=2:duration=longest:dropout_transition=2[aout]")
    
    filters_str = ";".join(filter_complex)
    
    # Commande finale
    cmd = [
        "ffmpeg", "-y",
    ] + inputs + [
        "-filter_complex", filters_str,
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-c:a", "aac",
        "-b:a", "192k",
        "-t", str(total_duration), # Forcer la durée finale
        output_file
    ]
    
    # 3. Exécution
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    
    for line in process.stdout:
        if "time=" in line:
            time_str = line.split("time=")[1].split()[0]
            print(f"Progression : {time_str}", end="\r")
            
    process.wait()
    
    print("\n\n" + "=" * 50)
    if process.returncode == 0:
        print("✅ MONTAGE TERMINÉ AVEC SUCCÈS !")
        print(f"👉 Le fichier est disponible : {os.path.abspath(output_file)}")
    else:
        print("❌ Une erreur est survenue lors du montage FFmpeg.")
    print("=" * 50)

if __name__ == "__main__":
    main()
