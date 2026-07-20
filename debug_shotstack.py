import urllib.request, json

SHOTSTACK_API_KEY  = "C1p3pXey8Mu3fx5xtSMNFf4JiYHrXYkKThs1pVyW"
EDIT_BASE = "https://api.shotstack.io/edit/stage"

payload = {
  "timeline": {
    "background": "#000000",
    "tracks": [
      {
        "clips": [
          {
            "asset": {
              "type": "html",
              "html": "<p>Ils riront de tes ambitions.</p>",
              "css": "p { font-family: 'Montserrat', sans-serif; font-weight: 900; font-size: 62px; color: #FFFFFF; text-align: center; text-shadow: 3px 3px 8px rgba(0,0,0,0.9); line-height: 1.3; }",
              "width": 960,
              "height": 400
            },
            "start": 0.0,
            "length": 3.5,
            "position": "bottom",
            "offset": {
              "y": 0.15
            }
          },
          {
            "asset": {
              "type": "html",
              "html": "<p>Ils te diront que tu vises trop haut.</p>",
              "css": "p { font-family: 'Montserrat', sans-serif; font-weight: 900; font-size: 62px; color: #FFFFFF; text-align: center; text-shadow: 3px 3px 8px rgba(0,0,0,0.9); line-height: 1.3; }",
              "width": 960,
              "height": 400
            },
            "start": 3.5,
            "length": 3.5,
            "position": "bottom",
            "offset": {
              "y": 0.15
            }
          },
          {
            "asset": {
              "type": "html",
              "html": "<p>Que tu devrais \u00eatre r\u00e9aliste.</p>",
              "css": "p { font-family: 'Montserrat', sans-serif; font-weight: 900; font-size: 62px; color: #FFFFFF; text-align: center; text-shadow: 3px 3px 8px rgba(0,0,0,0.9); line-height: 1.3; }",
              "width": 960,
              "height": 400
            },
            "start": 7.0,
            "length": 3.0,
            "position": "bottom",
            "offset": {
              "y": 0.15
            }
          },
          {
            "asset": {
              "type": "html",
              "html": "<p>Ne discute pas. Ne te justifie jamais.</p>",
              "css": "p { font-family: 'Montserrat', sans-serif; font-weight: 900; font-size: 62px; color: #FFFFFF; text-align: center; text-shadow: 3px 3px 8px rgba(0,0,0,0.9); line-height: 1.3; }",
              "width": 960,
              "height": 400
            },
            "start": 10.0,
            "length": 4.0,
            "position": "bottom",
            "offset": {
              "y": 0.15
            }
          },
          {
            "asset": {
              "type": "html",
              "html": "<p>Laisse ton succ\u00e8s faire tout le bruit.</p>",
              "css": "p { font-family: 'Montserrat', sans-serif; font-weight: 900; font-size: 62px; color: #FFFFFF; text-align: center; text-shadow: 3px 3px 8px rgba(0,0,0,0.9); line-height: 1.3; }",
              "width": 960,
              "height": 400
            },
            "start": 14.0,
            "length": 4.0,
            "position": "bottom",
            "offset": {
              "y": 0.15
            }
          },
          {
            "asset": {
              "type": "html",
              "html": "<p>Travaille dans le silence.</p>",
              "css": "p { font-family: 'Montserrat', sans-serif; font-weight: 900; font-size: 62px; color: #FFFFFF; text-align: center; text-shadow: 3px 3px 8px rgba(0,0,0,0.9); line-height: 1.3; }",
              "width": 960,
              "height": 400
            },
            "start": 18.0,
            "length": 3.5,
            "position": "bottom",
            "offset": {
              "y": 0.15
            }
          },
          {
            "asset": {
              "type": "html",
              "html": "<p>Et disparais jusqu'\u00e0 ce que tu sois\nintouchable.</p>",
              "css": "p { font-family: 'Montserrat', sans-serif; font-weight: 900; font-size: 62px; color: #FFFFFF; text-align: center; text-shadow: 3px 3px 8px rgba(0,0,0,0.9); line-height: 1.3; }",
              "width": 960,
              "height": 400
            },
            "start": 21.5,
            "length": 6.5,
            "position": "bottom",
            "offset": {
              "y": 0.15
            }
          }
        ]
      },
      {
        "clips": [
          {
            "asset": {
              "type": "audio",
              "src": "https://shotstack-ingest-api-stage-sources.s3.ap-southeast-2.amazonaws.com/yl0ycpq0wd/zzz01kx2-38h6n-d13rm-ywn2e-bk2wf8/source.mp3"
            },
            "start": 0,
            "length": 30
          }
        ]
      },
      {
        "clips": [
          {
            "asset": {
              "type": "video",
              "src": "https://shotstack-ingest-api-stage-sources.s3.ap-southeast-2.amazonaws.com/yl0ycpq0wd/zzz01kx2-36kq3-vp7hg-fc9w2-9xek3q/source.mp4",
              "trim": 0,
              "volume": 0
            },
            "start": 0,
            "length": 4,
            "fit": "cover",
            "transition": {
              "in": "fade",
              "out": "fade"
            }
          },
          {
            "asset": {
              "type": "video",
              "src": "https://shotstack-ingest-api-stage-sources.s3.ap-southeast-2.amazonaws.com/yl0ycpq0wd/zzz01kx2-2nk7z-qjjwp-qfzjf-8pdd1f/source.mp4",
              "trim": 0,
              "volume": 0
            },
            "start": 4,
            "length": 6,
            "fit": "cover",
            "transition": {
              "in": "fade",
              "out": "fade"
            }
          },
          {
            "asset": {
              "type": "video",
              "src": "https://shotstack-ingest-api-stage-sources.s3.ap-southeast-2.amazonaws.com/yl0ycpq0wd/zzz01kx2-36kq3-vp7hg-fc9w2-9xek3q/source.mp4",
              "trim": 0,
              "volume": 0
            },
            "start": 10,
            "length": 6,
            "fit": "cover",
            "transition": {
              "in": "fade",
              "out": "fade"
            }
          },
          {
            "asset": {
              "type": "video",
              "src": "https://shotstack-ingest-api-stage-sources.s3.ap-southeast-2.amazonaws.com/yl0ycpq0wd/zzz01kx2-31wmq-p1qk1-ef82p-h1jgtf/source.mp4",
              "trim": 0,
              "volume": 0
            },
            "start": 16,
            "length": 6,
            "fit": "cover",
            "transition": {
              "in": "fade",
              "out": "fade"
            }
          },
          {
            "asset": {
              "type": "video",
              "src": "https://shotstack-ingest-api-stage-sources.s3.ap-southeast-2.amazonaws.com/yl0ycpq0wd/zzz01kx2-2tqmj-kca95-esmn4-e2jssa/source.mp4",
              "trim": 0,
              "volume": 0
            },
            "start": 22,
            "length": 8,
            "fit": "cover",
            "transition": {
              "in": "fade",
              "out": "fade"
            }
          }
        ]
      }
    ]
  },
  "output": {
    "format": "mp4",
    "resolution": "custom",
    "size": {
      "width": 1080,
      "height": 1920
    },
    "fps": 30
  }
}

req = urllib.request.Request(
    f"{EDIT_BASE}/render",
    data=json.dumps(payload).encode("utf-8"),
    method="POST",
    headers={
        "x-api-key": SHOTSTACK_API_KEY,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
)
try:
    with urllib.request.urlopen(req) as resp:
        print(resp.read().decode("utf-8"))
except urllib.error.HTTPError as e:
    print(e.read().decode("utf-8"))
