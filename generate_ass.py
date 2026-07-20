import codecs

# Style pour Shorts : Centré, police Impact ou Arial Black, Jaune avec gros contour noir
ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial Black,85,&H0000FFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,8,4,5,10,10,10,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

# Format des temps: H:MM:SS.cs (ex: 0:00:03.50)
def float_to_ass_time(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    return f"{h}:{m:02d}:{s:05.2f}"

lines = [
    ("Ils riront de tes ambitions.", 0.0, 3.5),
    ("Ils te diront que tu vises trop haut.", 3.5, 7.0),
    ("Que tu devrais être réaliste.", 7.0, 10.0),
    ("Ne discute pas. Ne te justifie jamais.", 10.0, 14.0),
    ("Laisse ton succès faire tout le bruit à ta place.", 14.0, 18.0),
    ("Travaille dans le silence.", 18.0, 21.5),
    ("Et disparais jusqu'à ce que tu sois\\nintouchable.", 21.5, 28.0),
]

with codecs.open("subtitles.ass", "w", "utf-8-sig") as f:
    f.write(ASS_HEADER)
    
    for text, start, end in lines:
        duration = end - start
        words = text.split()
        time_per_word_cs = int((duration / len(words)) * 100) # en centièmes de seconde pour le tag \k
        
        start_ass = float_to_ass_time(start)
        end_ass = float_to_ass_time(end)
        
        # Effet Karaoke basique: chaque mot est coloré un par un
        # Au début, le texte utilise la couleur secondaire (blanc), et le tag \k le passe en primaire (jaune)
        # Mais pour simplifier et avoir juste le mot à mot classique de tiktok (affichage progressif):
        # On va créer une ligne séparée pour chaque mot qui s'ajoute
        
        pass

# Variante 2: Afficher mot par mot au centre, un seul mot à la fois (très agressif, parfait pour Shorts)
with codecs.open("subtitles_word_by_word.ass", "w", "utf-8-sig") as f:
    f.write(ASS_HEADER)
    for text, start, end in lines:
        duration = end - start
        words = text.split()
        time_per_word = duration / len(words)
        
        current_time = start
        for word in words:
            word_end = current_time + time_per_word
            
            # Nettoyer le mot (enlever les \n pour l'affichage un par un)
            display_word = word.replace('\\n', '')
            
            # Animation simple (zoom in): on peut utiliser \t pour animer, mais on va garder ça propre
            text_styled = f"{{\\fscx120\\fscy120\\t(0,100,\\fscx100\\fscy100)}}{display_word.upper()}"
            
            start_ass = float_to_ass_time(current_time)
            end_ass = float_to_ass_time(word_end)
            
            f.write(f"Dialogue: 0,{start_ass},{end_ass},Default,,0,0,0,,{text_styled}\n")
            
            current_time = word_end

print("Fichier ASS généré : subtitles_word_by_word.ass")
