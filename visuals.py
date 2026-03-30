"""
YouTube Factory — Visual Generation
=====================================
Two modes:
  "images" — DALL-E images + Ken Burns pan/zoom (fast, cheap)
  "video"  — AI video clips via Replicate (slow, expensive)
"""

import os
import time
import requests
from openai import OpenAI
import config


def _get_openai_client():
    return OpenAI(api_key=config.OPENAI_API_KEY)


# ============================================================
# MODE 1: DALL-E Images (default — fast & cheap)
# ============================================================

def generate_image(prompt, output_path):
    """Generate a single image with DALL-E 3."""
    client = _get_openai_client()

    response = client.images.generate(
        model=config.IMAGE_MODEL,
        prompt=prompt,
        size="1792x1024",  # 16:9 landscape for YouTube
        quality="hd",
        n=1,
    )

    image_url = response.data[0].url
    img_data = requests.get(image_url, timeout=60).content

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "wb") as f:
        f.write(img_data)

    return output_path


def generate_all_images(video_prompts_data, output_dir):
    """Generate DALL-E images for every clip using fallback_image_prompt."""
    images_dir = os.path.join(output_dir, "images")
    os.makedirs(images_dir, exist_ok=True)

    results = []
    clips = video_prompts_data.get("clips", [])

    for i, clip in enumerate(clips):
        prompt = clip.get("fallback_image_prompt", clip.get("video_prompt", ""))
        section = clip.get("section_name", f"clip_{i}")
        safe_name = section.lower().replace(" ", "_").replace("/", "_")
        image_path = os.path.join(images_dir, f"{i:02d}_{safe_name}.png")

        print(f"    🎨 Generating image: {section}...")
        try:
            generate_image(prompt, image_path)
            results.append({
                "section": section,
                "image_path": image_path,
                "duration_seconds": clip.get("clip_duration_seconds", 8),
                "index": i,
            })
        except Exception as e:
            print(f"    ⚠️  Failed for {section}: {e}")
            continue

        # Delay to respect rate limits
        time.sleep(1)

    print(f"    ✅ Generated {len(results)} images")
    return results


# ============================================================
# MODE 2: AI Video Clips via Replicate (optional)
# ============================================================

def generate_video_clip_replicate(prompt, output_path, duration=5):
    """Generate a video clip using Replicate's API (Kling, SVD, etc.)."""
    import replicate

    # Using minimax/video-01 as a good default video model on Replicate
    # You can change this to any video model available on Replicate
    model_id = "minimax/video-01"

    print(f"      Submitting to Replicate ({model_id})...")
    output = replicate.run(
        model_id,
        input={
            "prompt": prompt,
        },
    )

    # output is typically a URL to the generated video
    if isinstance(output, str):
        video_url = output
    elif hasattr(output, "url"):
        video_url = output.url
    elif isinstance(output, list) and len(output) > 0:
        video_url = str(output[0])
    else:
        video_url = str(output)

    video_data = requests.get(video_url, timeout=300).content
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "wb") as f:
        f.write(video_data)

    return output_path


def generate_all_video_clips(video_prompts_data, output_dir):
    """Generate AI video clips for every scene via Replicate."""
    clips_dir = os.path.join(output_dir, "clips")
    os.makedirs(clips_dir, exist_ok=True)

    results = []
    clips = video_prompts_data.get("clips", [])

    for i, clip in enumerate(clips):
        prompt = clip.get("video_prompt", "")
        section = clip.get("section_name", f"clip_{i}")
        safe_name = section.lower().replace(" ", "_").replace("/", "_")
        duration = clip.get("clip_duration_seconds", 5)
        clip_path = os.path.join(clips_dir, f"{i:02d}_{safe_name}.mp4")

        print(f"    🎬 Generating video clip: {section} ({duration}s)...")
        try:
            generate_video_clip_replicate(prompt, clip_path, duration)
            results.append({
                "section": section,
                "clip_path": clip_path,
                "duration_seconds": duration,
                "index": i,
            })
        except Exception as e:
            print(f"    ⚠️  Failed for {section}: {e}")
            continue

        time.sleep(2)

    print(f"    ✅ Generated {len(results)} video clips")
    return results


# ============================================================
# Dispatcher
# ============================================================

def generate_visuals(video_prompts_data, output_dir, mode=None):
    """Generate visuals based on configured mode."""
    mode = mode or config.VISUAL_MODE

    if mode == "video":
        print("    (Using AI video generation via Replicate)")
        return generate_all_video_clips(video_prompts_data, output_dir)
    else:
        print("    (Using DALL-E images + Ken Burns motion)")
        return generate_all_images(video_prompts_data, output_dir)
