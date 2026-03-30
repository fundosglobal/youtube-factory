# YouTube Factory

AI-powered "How It's Made" video pipeline. One command generates a complete YouTube video from research to final MP4.

## What It Does

```
python factory.py "pencil"
```

This runs 9 automated steps:

| Step | What happens | Tool used |
|------|-------------|-----------|
| 1. Research | Gathers real manufacturing process | OpenAI GPT-4o |
| 2. Script | Writes timestamped narration + visual directions | OpenAI GPT-4o |
| 3. Video Prompts | Creates AI video/image generation prompts | OpenAI GPT-4o |
| 4. Thumbnail Prompts | Designs 3 thumbnail concepts | OpenAI GPT-4o |
| 5. SEO | Generates title, description, tags, keywords | OpenAI GPT-4o |
| 6. Voiceover | Converts narration to speech | ElevenLabs |
| 7. Visuals | Generates scene images or video clips | DALL-E 3 / Replicate |
| 8. Thumbnails | Creates thumbnail images | DALL-E 3 |
| 9. Assembly | Stitches everything into final MP4 | FFmpeg |

Every video ends with a **"Coming Next"** teaser to drive subscriptions, and the tool suggests the next object to generate.

## Setup

### Prerequisites
- Python 3.10+
- FFmpeg installed and on PATH ([download](https://ffmpeg.org/download.html))
- API keys for: OpenAI, ElevenLabs (and optionally Replicate for AI video clips)

### Install

```powershell
# Clone (first time only)
git clone https://github.com/fundosglobal/youtube-factory.git
cd youtube-factory

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Mac/Linux

# Install dependencies
pip install -r requirements.txt
```

### Configure API Keys

```powershell
Copy-Item .env.example .env
```

Edit `.env` and add your keys:

```
OPENAI_API_KEY=sk-your-key-here
ELEVENLABS_API_KEY=your-elevenlabs-key-here
REPLICATE_API_TOKEN=your-replicate-token-here
```

The `.env` file is gitignored and never pushed to the repo.

### Get API Keys

| Service | URL | What for |
|---------|-----|----------|
| OpenAI | https://platform.openai.com/api-keys | Scripts, images, thumbnails |
| ElevenLabs | https://elevenlabs.io/app/settings/api-keys | Voiceover |
| Replicate | https://replicate.com/account/api-tokens | AI video clips (optional) |

## Usage

```powershell
# Full pipeline → final MP4 video
python factory.py "pencil"

# Script + prompts only (no media API costs)
python factory.py "pencil" --script-only

# Generate all assets but don't assemble video
python factory.py "pencil" --skip-video

# Use AI video clips instead of images (needs Replicate key)
python factory.py "pencil" --visual-mode video

# Longer video
python factory.py "glass bottle" --length 12

# Different visual style
python factory.py "zipper" --style "animated explainer"

# Save raw JSON data for custom processing
python factory.py "pencil" --output-json
```

## Output

Each run creates a folder in `output/` with:

```
output/pencil_20260330_1500/
├── production_package.txt    # Full script + prompts + SEO metadata
├── audio/                    # Voiceover MP3 clips per section
│   ├── 00_hook.mp3
│   ├── 01_raw_materials.mp3
│   └── ...
├── images/                   # DALL-E scene images (or clips/ for video mode)
│   ├── 00_hook.png
│   ├── 01_raw_materials.png
│   └── ...
├── thumbnails/               # 3 thumbnail options
│   ├── thumbnail_1.png
│   ├── thumbnail_2.png
│   └── thumbnail_3.png
└── final_video.mp4           # Ready-to-upload video
```

## Visual Modes

| Mode | Set in config.py | Cost | Speed | Quality |
|------|-----------------|------|-------|---------|
| `images` (default) | `VISUAL_MODE = "images"` | ~$0.50/video | Fast | DALL-E images + Ken Burns pan/zoom |
| `video` | `VISUAL_MODE = "video"` | ~$5-15/video | Slow | AI-generated video clips via Replicate |

## Configuration

All settings are in `config.py`:

- **Channel branding** — name, tagline
- **Video defaults** — length, style, resolution
- **Voiceover** — voice ID, stability, speed
- **Editor** — background music, crossfade, resolution
- **Visual mode** — images vs video clips

## Content Chain

The tool automatically suggests the next video topic at the end of each run:

```
🎬 NEXT VIDEO: Glass Bottle
Run: python factory.py "glass bottle"
```

This creates a natural content chain where each video teases the next, keeping viewers subscribed.

## Updating

If you already cloned the repo, pull the latest changes:

```powershell
cd youtube-factory
git pull
.venv\Scripts\activate
pip install -r requirements.txt
```

## Project Files

| File | Purpose |
|------|---------|
| `factory.py` | Main pipeline orchestrator |
| `config.py` | All settings + API key loading |
| `prompts.py` | LLM prompts for research/script/SEO |
| `voiceover.py` | ElevenLabs text-to-speech |
| `visuals.py` | DALL-E images or Replicate video clips |
| `thumbnail_gen.py` | Thumbnail image generation |
| `editor.py` | FFmpeg video assembly |
| `.env.example` | Template for API keys |
