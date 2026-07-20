import random
import os
import json
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from db_connection import get_db_connection

HOOKS = {
    "mystere": {
        "title_template": "Ce Que Personne Ne Te Dit... 🔥 #shorts",
        "desc_template": "Le secret que tout le monde cache. 🖤 #AuraMindset",
        "instruction": "Ton : confidentiel, comme révéler un secret caché. Structure : Hook mystérieux 3s -> révélation 15s -> principes concrets 12s -> CTA 5s."
    },
    "agressif": {
        "title_template": "Arrête D'attendre Que Ça Change 🔥 #mindset",
        "desc_template": "Tu es le problème ET la solution. 🖤 #AuraMindset",
        "instruction": "Ton : frontal, sans pitié, assertif. Structure : Constat brutal 5s -> développement 15s -> solution actionnable 10s -> CTA 5s."
    },
    "story": {
        "title_template": "Redeviens Celui Que Tu Étais Censé Être 🐺 #shorts",
        "desc_template": "Ta véritable histoire commence maintenant. 🖤 #AuraMindset",
        "instruction": "Ton : émotionnel, narratif, qui donne des frissons. Structure : Question introspective 3s -> diagnostic 12s -> réveil intérieur 15s -> CTA 5s."
    },
    "philosophie": {
        "title_template": "Le Silence Est Ta Plus Grande Force 🖤 #stoicisme",
        "desc_template": "Le silence stratégique : l'arme des gagnants. 🔥 #AuraMindset",
        "instruction": "Ton : calme, puissant, stoïque. Chaque phrase frappe. Structure : Paradoxe 3s -> explication 15s -> principes 12s -> CTA abonnement 5s."
    }
}

def get_best_hook_for_channel(channel_name):
    """
    Récupère le hook le plus performant (en combinant vues + rétention) 
    pour une chaîne donnée dans la DB.
    """
    conn = get_db_connection()
    c = conn.cursor()
    # Score basique: vues * (retention_pct / 100)
    c.execute('''
        SELECT v.hook_type, AVG(a.views * (a.retention_pct / 100.0)) as score
        FROM videos v
        JOIN analytics a ON v.video_id = a.video_id
        WHERE v.channel_name = %s
        GROUP BY v.hook_type
        ORDER BY score DESC
        LIMIT 1
    ''', (channel_name,))
    row = c.fetchone()
    conn.close()
    
    if row and row[0] in HOOKS:
        return row[0]
    return random.choice(list(HOOKS.keys()))

def generate_prompt_for_channel(channel_name, mode):
    """
    Détermine le hook à utiliser selon le mode (exploration ou exploitation)
    et renvoie le dictionnaire de configuration du thème.
    """
    if mode == "exploitation":
        hook_key = get_best_hook_for_channel(channel_name)
        print(f"[ENGINE] Mode EXPLOITATION: Hook sélectionné = {hook_key}")
    else:
        hook_key = random.choice(list(HOOKS.keys()))
        print(f"[ENGINE] Mode EXPLORATION: Hook sélectionné aléatoirement = {hook_key}")

    hook_data = HOOKS[hook_key]
    
    prompt = (
        "Ecris un script motivationnel en francais pour un YouTube Short de 30-35 secondes.\n"
        f"{hook_data['instruction']}\n"
        "Ecris UNIQUEMENT le texte a lire a voix haute. Aucune annotation, aucune parenthese."
    )
    
    return {
        "title": hook_data["title_template"],
        "desc": hook_data["desc_template"],
        "prompt": prompt,
        "hook_type": hook_key
    }
