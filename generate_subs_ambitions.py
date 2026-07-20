import codecs, sys
sys.stdout.reconfigure(encoding='utf-8')

ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial Black,85,&H0000FFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,8,4,2,10,10,450,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

def t(s):
    h = int(s // 3600)
    m = int((s % 3600) // 60)
    sec = s % 60
    return f"{h}:{m:02d}:{sec:05.2f}"

# Timings calibrés manuellement pour 25.33s de voix Charon
# Script: "Ils se moquent de toi. En face. Dans ton dos. 
# Ils disent que tu rêves trop grand. Que tu perds ton temps. Que t'es pas fait pour ça.
# Bien. Garde leur énergie comme carburant.
# Chaque heure que tu passes pendant qu'ils dorment, 
# chaque sacrifice que tu fais pendant qu'ils s'amusent, c'est de la distance.
# Tu crées un écart qu'ils ne pourront jamais rattraper.
# Le silence, c'est ton arme.
# Abonne-toi si tu choisis le silence."

words = [
    # "Ils se moquent de toi."
    ("ILS",       0.20, 0.42),
    ("SE",        0.42, 0.58),
    ("MOQUENT",   0.58, 1.00),
    ("DE",        1.00, 1.14),
    ("TOI.",      1.14, 1.70),
    # "En face."
    ("EN",        1.70, 1.88),
    ("FACE.",     1.88, 2.50),
    # "Dans ton dos."
    ("DANS",      2.50, 2.72),
    ("TON",       2.72, 2.90),
    ("DOS.",      2.90, 3.60),
    # "Ils disent que tu rêves trop grand."
    ("ILS",       3.60, 3.82),
    ("DISENT",    3.82, 4.14),
    ("QUE",       4.14, 4.30),
    ("TU",        4.30, 4.44),
    ("RÊVES",     4.44, 4.80),
    ("TROP",      4.80, 5.10),
    ("GRAND.",    5.10, 5.80),
    # "Que tu perds ton temps."
    ("QUE",       5.80, 5.98),
    ("TU",        5.98, 6.12),
    ("PERDS",     6.12, 6.46),
    ("TON",       6.46, 6.64),
    ("TEMPS.",    6.64, 7.40),
    # "Que t'es pas fait pour ça."
    ("QUE",       7.40, 7.58),
    ("T'ES",      7.58, 7.78),
    ("PAS",       7.78, 8.00),
    ("FAIT",      8.00, 8.22),
    ("POUR",      8.22, 8.42),
    ("ÇA.",       8.42, 9.20),
    # "Bien."
    ("BIEN.",     9.20, 10.00),
    # "Garde leur énergie comme carburant."
    ("GARDE",    10.00, 10.30),
    ("LEUR",     10.30, 10.50),
    ("ÉNERGIE",  10.50, 11.00),
    ("COMME",    11.00, 11.24),
    ("CARBURANT.", 11.24, 12.20),
    # "Chaque heure que tu passes pendant qu'ils dorment,"
    ("CHAQUE",   12.20, 12.52),
    ("HEURE",    12.52, 12.80),
    ("QUE",      12.80, 12.96),
    ("TU",       12.96, 13.08),
    ("PASSES",   13.08, 13.44),
    ("PENDANT",  13.44, 13.76),
    ("QU'ILS",   13.76, 14.00),
    ("DORMENT,", 14.00, 14.70),
    # "chaque sacrifice que tu fais pendant qu'ils s'amusent,"
    ("CHAQUE",   14.70, 15.02),
    ("SACRIFICE", 15.02, 15.56),
    ("QUE",      15.56, 15.70),
    ("TU",       15.70, 15.82),
    ("FAIS",     15.82, 16.06),
    ("PENDANT",  16.06, 16.38),
    ("QU'ILS",   16.38, 16.60),
    ("S'AMUSENT,", 16.60, 17.30),
    # "c'est de la distance."
    ("C'EST",    17.30, 17.54),
    ("DE",       17.54, 17.66),
    ("LA",       17.66, 17.78),
    ("DISTANCE.", 17.78, 18.60),
    # "Tu crées un écart qu'ils ne pourront jamais rattraper."
    ("TU",       18.60, 18.76),
    ("CRÉES",    18.76, 19.04),
    ("UN",       19.04, 19.18),
    ("ÉCART",    19.18, 19.50),
    ("QU'ILS",   19.50, 19.72),
    ("NE",       19.72, 19.84),
    ("POURRONT", 19.84, 20.20),
    ("JAMAIS",   20.20, 20.56),
    ("RATTRAPER.", 20.56, 21.40),
    # "Le silence, c'est ton arme."
    ("LE",       21.40, 21.56),
    ("SILENCE,", 21.56, 22.10),
    ("C'EST",    22.10, 22.34),
    ("TON",      22.34, 22.52),
    ("ARME.",    22.52, 23.30),
    # "Abonne-toi si tu choisis le silence."
    ("ABONNE-TOI", 23.30, 23.80),
    ("SI",        23.80, 23.94),
    ("TU",        23.94, 24.06),
    ("CHOISIS",   24.06, 24.40),
    ("LE",        24.40, 24.52),
    ("SILENCE.",  24.52, 25.30),
]

OUT = "subtitles_ambitions.ass"
with codecs.open(OUT, "w", "utf-8-sig") as f:
    f.write(ASS_HEADER)
    for word, s, e in words:
        text_styled = f"{{\\fscx120\\fscy120\\t(0,100,\\fscx100\\fscy100)}}{word}"
        f.write(f"Dialogue: 0,{t(s)},{t(e)},Default,,0,0,0,,{text_styled}\n")

print(f"Sous-titres generes: {OUT} ({len(words)} mots)")
