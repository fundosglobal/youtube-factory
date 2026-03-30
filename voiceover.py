"""
YouTube Factory — Voiceover Generation (ElevenLabs)
====================================================
Converts script narration text into MP3 audio files.
"""

import os
import time
import requests
import config


ELEVENLABS_API_URL = "https://api.elevenlabs.io/v1"


def generate_voiceover(narration_text, output_path):
    """Generate a single voiceover MP3 from narration text."""
    url = f"{ELEVENLABS_API_URL}/text-to-speech/{config.ELEVENLABS_VOICE_ID}"

    headers = {
        "xi-api-key": config.ELEVENLABS_API_KEY,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }

    payload = {
        "text": narration_text,
        "model_id": config.ELEVENLABS_MODEL,
        "voice_settings": {
            "stability": config.VOICE_STABILITY,
            "similarity_boost": config.VOICE_SIMILARITY,
            "style": config.VOICE_STYLE,
        },
    }

    response = requests.post(url, json=payload, headers=headers, timeout=120)
    response.raise_for_status()

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "wb") as f:
        f.write(response.content)

    return output_path


def generate_all_voiceovers(script_data, output_dir):
    """
    Generate voiceover MP3 for each script section + the teaser.
    Returns a list of dicts: [{"section": name, "audio_path": path, "narration": text}, ...]
    """
    audio_dir = os.path.join(output_dir, "audio")
    os.makedirs(audio_dir, exist_ok=True)

    results = []
    sections = script_data.get("sections", [])

    for i, section in enumerate(sections):
        narration = section.get("narration", "").strip()
        if not narration:
            continue

        section_name = section.get("section_name", f"section_{i}")
        safe_name = section_name.lower().replace(" ", "_").replace("/", "_")
        audio_path = os.path.join(audio_dir, f"{i:02d}_{safe_name}.mp3")

        print(f"    🎙️  Generating voiceover: {section_name}...")
        try:
            generate_voiceover(narration, audio_path)
            results.append({
                "section": section_name,
                "audio_path": audio_path,
                "narration": narration,
                "index": i,
            })
        except requests.exceptions.HTTPError as e:
            print(f"    ⚠️  Failed for {section_name}: {e}")
            continue

        # Small delay to respect rate limits
        time.sleep(0.5)

    # Generate teaser voiceover
    teaser = script_data.get("teaser", {})
    teaser_narration = teaser.get("narration", "").strip()
    if teaser_narration:
        print(f"    🎙️  Generating voiceover: TEASER...")
        teaser_path = os.path.join(audio_dir, f"{len(sections):02d}_teaser.mp3")
        try:
            generate_voiceover(teaser_narration, teaser_path)
            results.append({
                "section": "TEASER",
                "audio_path": teaser_path,
                "narration": teaser_narration,
                "index": len(sections),
            })
        except requests.exceptions.HTTPError as e:
            print(f"    ⚠️  Failed for teaser: {e}")

    print(f"    ✅ Generated {len(results)} voiceover clips")
    return results
