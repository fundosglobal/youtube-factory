# ============================================================
# YouTube Factory — Configuration
# ============================================================
# Set your API keys in a .env file (copy .env.example → .env)

import os
import shutil
import sys
from dotenv import load_dotenv

load_dotenv()

# ---- API KEYS ----
# OpenAI (for script generation + DALL-E thumbnails/images)
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "YOUR_API_KEY_HERE")

# ElevenLabs (for voiceover generation)
ELEVENLABS_API_KEY = os.environ.get("ELEVENLABS_API_KEY", "YOUR_ELEVENLABS_KEY_HERE")

# Replicate (for AI video clip generation — optional)
REPLICATE_API_TOKEN = os.environ.get("REPLICATE_API_TOKEN", "YOUR_REPLICATE_TOKEN_HERE")

# ---- MODELS ----
MODEL = "gpt-4o"
IMAGE_MODEL = "dall-e-3"

# ---- CHANNEL BRANDING ----
CHANNEL_NAME = "How Everything Is Made"
CHANNEL_TAGLINE = "The hidden journey of everyday objects"

# ---- VIDEO SETTINGS ----
DEFAULT_VIDEO_LENGTH_MINUTES = 8
DEFAULT_STYLE = "cinematic documentary"  # Options: "cinematic documentary", "animated explainer", "illustrated"

# Visual mode: "images" (fast/cheap — AI images + Ken Burns motion) or "video" (slow/expensive — AI video clips)
VISUAL_MODE = "images"

# ---- VOICEOVER SETTINGS (ElevenLabs) ----
ELEVENLABS_VOICE_ID = "onwK4e9ZLuTAKqWW03F9"  # "Daniel" — change to your preferred voice ID
ELEVENLABS_MODEL = "eleven_multilingual_v2"
VOICE_STABILITY = 0.7
VOICE_SIMILARITY = 0.8
VOICE_STYLE = 0.0

# ---- EDITOR SETTINGS ----
# Background music file (put a royalty-free MP3 here, or set to None)
BACKGROUND_MUSIC_PATH = None  # e.g., os.path.join(os.path.dirname(__file__), "assets", "background.mp3")
BACKGROUND_MUSIC_VOLUME = 0.08  # 0.0 to 1.0 — keep low so narration is clear

# Fade between clips (seconds)
CLIP_CROSSFADE = 0.5

# Output resolution
OUTPUT_WIDTH = 1920
OUTPUT_HEIGHT = 1080

# ---- OUTPUT ----
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")


def validate_config():
    """Validate API keys and external dependencies at startup."""
    errors = []
    warnings = []

    # Check API keys
    if OPENAI_API_KEY == "YOUR_API_KEY_HERE":
        errors.append("OpenAI API key not set. Set OPENAI_API_KEY in .env file.")
    if ELEVENLABS_API_KEY == "YOUR_ELEVENLABS_KEY_HERE":
        warnings.append("ElevenLabs API key not set. Voiceover generation will be skipped.")
    if REPLICATE_API_TOKEN == "YOUR_REPLICATE_TOKEN_HERE":
        warnings.append("Replicate API token not set. Video mode will fall back to images.")

    # Check external dependencies
    if not shutil.which("ffmpeg"):
        errors.append("FFmpeg not found. Install FFmpeg and add to PATH for video assembly.")

    # Report issues
    if errors:
        print("\n[CONFIG ERRORS]")
        for error in errors:
            print(f"  ❌ {error}")
        print("\nFix these errors before running the pipeline.\n")
        sys.exit(1)

    if warnings:
        print("\n[CONFIG WARNINGS]")
        for warning in warnings:
            print(f"  ⚠️  {warning}")
        print()

    return True
