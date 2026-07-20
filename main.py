import argparse
import subprocess
import sys
import os

sys.stdout.reconfigure(encoding='utf-8')

def run_step(cmd, desc):
    print(f"\n[{desc}] En cours d'exécution...")
    result = subprocess.run(cmd)
    if result.returncode != 0:
        print(f"❌ Erreur lors de l'étape : {desc}")
        sys.exit(1)
    print(f"✅ {desc} terminé avec succès.")

def main():
    parser = argparse.ArgumentParser(description="Aura Mindset - Auto Pipeline")
    parser.add_argument("--mode", choices=["auto", "manuel"], default="manuel", help="Mode de génération (auto avec Pexels, ou manuel avec vos dossiers)")
    args = parser.parse_args()

    print("=" * 50)
    print("🚀 AURA MINDSET - PIPELINE DE GÉNÉRATION ULTIME")
    print(f"Mode sélectionné : {args.mode.upper()}")
    print("=" * 50)

    # Etape 0 : Generation Voix Off (Google Gemini - Charon)
    run_step([sys.executable, "generate_gemini_audio.py"], "Generation de la Voix Off (Gemini - Charon)")

    # Étape 1 : Synchro IA (Génération des sous-titres)
    run_step([sys.executable, "generate_ass_whisper.py"], "Synchronisation Mot-à-Mot (Whisper IA)")

    brolls_dir = "Script2_Brolls"
    
    # Étape 2 : Récupération des B-rolls si on est en mode auto
    if args.mode == "auto":
        run_step([sys.executable, "fetch_brolls.py"], "Recherche et Téléchargement des B-rolls (Pexels)")
        brolls_dir = "Dark_Brolls"
    else:
        print(f"\n[Mode Manuel] Utilisation des B-rolls présents dans le dossier '{brolls_dir}'...")

    # Étape 3 : Rendu FFmpeg Final
    run_step([sys.executable, "render_local_ffmpeg.py", "--brolls_dir", brolls_dir], "Montage Vidéo Final (FFmpeg)")

    print("\n" + "=" * 50)
    print(f"🎉 TOUT EST PRÊT ! (Mode: {args.mode})")
    print("👉 Le résultat final se trouve dans le fichier : le_poids_du_silence_LOCAL.mp4")
    print("=" * 50)

if __name__ == "__main__":
    main()
