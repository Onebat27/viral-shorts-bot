import requests
import sys

def main():
    with open("elevenlabs_key.txt", "r") as f:
        api_key = f.read().strip()
    
    headers = {"xi-api-key": api_key}
    res = requests.get('https://api.elevenlabs.io/v1/voices', headers=headers)
    if res.status_code == 200:
        voices = res.json().get('voices', [])
        for v in voices:
            if 'Adam' in v['name']:
                print(f"Found Adam! ID: {v['voice_id']}")
                sys.exit(0)
        # If not found, print first 5 voices to pick one
        print("Adam not found, here are some alternatives:")
        for v in voices[:5]:
            print(f"{v['name']}: {v['voice_id']}")
    else:
        print("Failed to fetch voices", res.status_code, res.text)

if __name__ == "__main__":
    main()
