# Auto Video Poster

An end‑to‑end automation that:
- Generates an engaging short‑form video script from a prompt
- Synthesizes a natural voiceover (TTS)
- Sources B‑roll/stock visuals automatically
- Composes a 9:16 vertical video with animated captions and progress bar
- Uploads to YouTube Shorts (official API). Stubs for Instagram/TikTok are included.

## Features
- **AI script generation** using OpenAI
- **AI voiceover (TTS)** using OpenAI TTS (voices like `alloy`)
- **B‑roll sourcing** via Pexels API (optional; graceful fallback to generated backgrounds)
- **Composition** with MoviePy: title card, captions by sentence, zoom/pan, progress bar
- **Export** to H.264/AAC MP4 at 1080x1920
- **Upload** to YouTube via the YouTube Data API

## Quickstart

1) Prerequisites
- Python 3.10+
- FFmpeg installed on your system (required by MoviePy)
- OpenAI API key
- (Optional) Pexels API key for stock footage

On Debian/Ubuntu:
```bash
sudo apt-get update -y && sudo apt-get install -y ffmpeg
```

2) Setup
```bash
cd /workspace/auto-video-poster
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -r requirements.txt
```

3) Configure
- Copy `.env.example` to `.env` and set values:
  - `OPENAI_API_KEY` (required)
  - `PEXELS_API_KEY` (optional)
  - `OUTPUT_DIR` (optional, defaults to `outputs/`)
  - YouTube OAuth: place your client JSON at `secrets/youtube_client_secret.json` or set `YOUTUBE_CLIENT_SECRET_FILE`

```bash
cp .env.example .env
# edit .env
```

4) Generate a video
```bash
python -m auto_video_poster \
  --prompt "5 underrated productivity tips for busy founders" \
  --out_name tips.mp4
```
Outputs will appear in `outputs/`.

5) Upload to YouTube Shorts
First‑time auth requires a one‑time interactive flow:
```bash
python -m auto_video_poster --upload youtube --video outputs/tips.mp4 --title "5 Underrated Productivity Tips" --description "Quick tips for busy founders." --tags productivity,startups
```
You will be prompted with a URL to authorize; paste the verification code back when asked. Tokens are cached in `secrets/youtube_tokens.json`.

## CLI Usage
```bash
python -m auto_video_poster [options]

Options:
  --prompt "..."               Prompt/topic for the video
  --out_name FILE              Output filename (default: auto)
  --voice alloy                TTS voice (OpenAI) [default: alloy]
  --duration_s 60              Target duration in seconds (approx)
  --upload [youtube]           Upload platform
  --video PATH                 Path to existing video to upload (skip generation)
  --title "..."                Title for uploads
  --description "..."          Description for uploads
  --tags tag1,tag2             Comma‑separated tags for uploads
  --auth_youtube               Run only YouTube auth flow
```

## Notes on Instagram/TikTok
- Instagram Reels API posting is available for Business/Creator accounts via the Instagram Graph API. You will need a Facebook app with approved permissions. A stub module is provided to extend.
- TikTok Content Posting API access is limited and requires app approval. Direct posting stubs are included. For unsupported platforms, consider scheduled tools (Buffer/Hootsuite) or manual review workflows.

## Project Structure
```
auto-video-poster/
├─ auto_video_poster/
│  ├─ __init__.py
│  ├─ cli.py
│  ├─ config.py
│  ├─ generate_script.py
│  ├─ tts.py
│  ├─ assets.py
│  ├─ compose.py
│  └─ uploader/
│     ├─ __init__.py
│     └─ youtube.py
├─ outputs/
├─ secrets/
├─ .env.example
├─ requirements.txt
└─ README.md
```

## Extending
- Add new uploaders under `auto_video_poster/uploader/` implementing a common `upload(video_path, **kwargs)` signature.
- Replace or enhance `compose.py` for different visual styles (kinetic typography, emojis, templates).

## License
MIT