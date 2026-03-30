"""
YouTube Factory — Thumbnail Generation (DALL-E)
================================================
Generates thumbnail images for the video.
"""

import os
import requests
from openai import OpenAI
import config


def generate_thumbnail(thumbnail_data, output_dir):
    """Generate thumbnail images from the prompt options."""
    thumb_dir = os.path.join(output_dir, "thumbnails")
    os.makedirs(thumb_dir, exist_ok=True)

    client = OpenAI(api_key=config.OPENAI_API_KEY)
    results = []

    thumbnails = thumbnail_data.get("thumbnails", [])
    for i, thumb in enumerate(thumbnails):
        prompt = thumb.get("image_prompt", "")
        concept = thumb.get("concept", f"option_{i}")
        output_path = os.path.join(thumb_dir, f"thumbnail_{i+1}.png")

        print(f"    🖼️  Generating thumbnail {i+1}: {concept}...")
        try:
            response = client.images.generate(
                model=config.IMAGE_MODEL,
                prompt=prompt,
                size="1792x1024",  # Close to YouTube's 1280x720, DALL-E supported size
                quality="hd",
                n=1,
            )

            image_url = response.data[0].url
            img_data = requests.get(image_url, timeout=60).content

            with open(output_path, "wb") as f:
                f.write(img_data)

            results.append({
                "concept": concept,
                "image_path": output_path,
                "text_overlay": thumb.get("text_overlay_suggestion", ""),
            })
        except Exception as e:
            print(f"    ⚠️  Failed for thumbnail {i+1}: {e}")
            continue

    print(f"    ✅ Generated {len(results)} thumbnail options")
    return results
