import sys, os
from google import genai
from google.genai import types

sys.stdout.reconfigure(encoding='utf-8')

SCRIPT_FILE = "script_ambitions.txt"
OUTPUT_FILE = "voix_off_ambitions.mp3"

api_key = os.environ.get("GEMINI_API_KEY", "")
if not api_key:
    print("ERREUR: Variable GEMINI_API_KEY manquante")
    sys.exit(1)

with open(SCRIPT_FILE, "r", encoding="utf-8") as f:
    text = f.read().strip()

print(f"Script ({len(text)} chars): {text[:80]}...")
print("Generation voix Charon...")

client = genai.Client(api_key=api_key)

response = client.models.generate_content(
    model='gemini-2.5-flash-preview-tts',
    contents=text,
    config=types.GenerateContentConfig(
        response_modalities=["AUDIO"],
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(
                    voice_name="Charon"
                )
            )
        )
    )
)

audio_data = None
for part in response.candidates[0].content.parts:
    if part.inline_data:
        audio_data = part.inline_data.data
        break

if not audio_data:
    print("ERREUR: pas de donnees audio")
    sys.exit(1)

temp_pcm = "temp_ambitions.pcm"
with open(temp_pcm, "wb") as f:
    f.write(audio_data)

os.system(f'ffmpeg -y -f s16le -ar 24000 -ac 1 -i {temp_pcm} -b:a 192k {OUTPUT_FILE} -loglevel error')
os.remove(temp_pcm)

# Get duration
import subprocess
result = subprocess.run(
    ["ffprobe", "-v", "error", "-show_entries", "format=duration",
     "-of", "default=noprint_wrappers=1:nokey=1", OUTPUT_FILE],
    capture_output=True, text=True
)
dur = float(result.stdout.strip())
with open("voice_duration_ambitions.txt", "w") as f:
    f.write(str(round(dur, 2)))

print(f"Voix generee: {OUTPUT_FILE} ({dur:.2f}s)")
