"""
YouTube Factory — Video Editor (FFmpeg)
========================================
Stitches voiceover + visuals + music into a final MP4.

Supports two visual modes:
  - "images": DALL-E images with Ken Burns pan/zoom effect
  - "video": Pre-generated AI video clips
"""

import os
import subprocess
import json
import config


def get_audio_duration(audio_path):
    """Get duration of an audio file in seconds using ffprobe."""
    cmd = [
        "ffprobe", "-v", "quiet",
        "-show_entries", "format=duration",
        "-of", "json",
        audio_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    return float(data["format"]["duration"])


def build_image_clip(image_path, duration, output_path, index):
    """
    Create a video clip from a still image with Ken Burns pan/zoom effect.
    Alternates between zoom-in, zoom-out, pan-left, pan-right for variety.
    """
    w = config.OUTPUT_WIDTH
    h = config.OUTPUT_HEIGHT

    # Alternate between different Ken Burns effects
    effects = [
        # Slow zoom in from center
        f"scale=8000:-1,zoompan=z='min(zoom+0.0015,1.5)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={int(duration*25)}:s={w}x{h}:fps=25",
        # Slow zoom out
        f"scale=8000:-1,zoompan=z='if(lte(zoom,1.0),1.5,max(1.001,zoom-0.0015))':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={int(duration*25)}:s={w}x{h}:fps=25",
        # Pan left to right
        f"scale=8000:-1,zoompan=z='1.3':x='if(lte(on,1),0,min(x+2,iw-iw/zoom))':y='ih/2-(ih/zoom/2)':d={int(duration*25)}:s={w}x{h}:fps=25",
        # Pan right to left
        f"scale=8000:-1,zoompan=z='1.3':x='if(lte(on,1),iw-iw/zoom,max(x-2,0))':y='ih/2-(ih/zoom/2)':d={int(duration*25)}:s={w}x{h}:fps=25",
    ]

    effect = effects[index % len(effects)]

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1",
        "-i", image_path,
        "-vf", effect,
        "-t", str(duration),
        "-pix_fmt", "yuv420p",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "23",
        output_path,
    ]

    subprocess.run(cmd, capture_output=True, check=True)
    return output_path


def assemble_final_video(voiceover_results, visual_results, output_dir, visual_mode=None):
    """
    Assemble the final video:
    1. Match each voiceover clip with its corresponding visual
    2. Create video segments (image+Ken Burns for image mode, or use clips directly)
    3. Concatenate all segments
    4. Add background music if configured
    """
    visual_mode = visual_mode or config.VISUAL_MODE
    temp_dir = os.path.join(output_dir, "_temp")
    os.makedirs(temp_dir, exist_ok=True)

    print("    🔧 Building video segments...")

    # Build a lookup of visuals by index
    visual_lookup = {}
    for v in visual_results:
        visual_lookup[v["index"]] = v

    segment_paths = []

    for audio_item in voiceover_results:
        idx = audio_item["index"]
        audio_path = audio_item["audio_path"]
        section = audio_item["section"]

        # Get audio duration
        try:
            duration = get_audio_duration(audio_path)
        except Exception:
            duration = 8.0  # fallback

        visual = visual_lookup.get(idx)
        if not visual:
            print(f"      ⚠️  No visual for section {idx} ({section}), skipping")
            continue

        segment_path = os.path.join(temp_dir, f"segment_{idx:02d}.mp4")

        if visual_mode == "images":
            # Create Ken Burns clip from image
            image_path = visual["image_path"]
            video_clip = os.path.join(temp_dir, f"visual_{idx:02d}.mp4")

            print(f"      📎 Building segment: {section} ({duration:.1f}s)")
            try:
                build_image_clip(image_path, duration, video_clip, idx)
            except subprocess.CalledProcessError as e:
                print(f"      ⚠️  Ken Burns failed for {section}: {e}")
                continue

            # Combine video clip with audio
            cmd = [
                "ffmpeg", "-y",
                "-i", video_clip,
                "-i", audio_path,
                "-c:v", "copy",
                "-c:a", "aac",
                "-b:a", "192k",
                "-shortest",
                segment_path,
            ]
        else:
            # video mode — use the AI-generated clip + overlay audio
            clip_path = visual["clip_path"]
            print(f"      📎 Building segment: {section} ({duration:.1f}s)")

            cmd = [
                "ffmpeg", "-y",
                "-i", clip_path,
                "-i", audio_path,
                "-c:v", "libx264",
                "-preset", "medium",
                "-crf", "23",
                "-c:a", "aac",
                "-b:a", "192k",
                "-shortest",
                "-vf", f"scale={config.OUTPUT_WIDTH}:{config.OUTPUT_HEIGHT}:force_original_aspect_ratio=decrease,pad={config.OUTPUT_WIDTH}:{config.OUTPUT_HEIGHT}:(ow-iw)/2:(oh-ih)/2",
                segment_path,
            ]

        try:
            subprocess.run(cmd, capture_output=True, check=True)
            segment_paths.append(segment_path)
        except subprocess.CalledProcessError as e:
            print(f"      ⚠️  Failed to build segment {section}: {e}")
            continue

    if not segment_paths:
        print("    ❌ No segments were created!")
        return None

    # Create concat file
    concat_file = os.path.join(temp_dir, "concat.txt")
    with open(concat_file, "w") as f:
        for seg in segment_paths:
            # FFmpeg concat requires forward slashes or escaped backslashes
            safe_path = seg.replace("\\", "/")
            f.write(f"file '{safe_path}'\n")

    # Concatenate all segments
    print(f"    🎬 Concatenating {len(segment_paths)} segments...")
    concat_output = os.path.join(temp_dir, "concat_video.mp4")

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", concat_file,
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "22",
        "-c:a", "aac",
        "-b:a", "192k",
        concat_output,
    ]
    subprocess.run(cmd, capture_output=True, check=True)

    # Add background music if configured
    final_output = os.path.join(output_dir, "final_video.mp4")

    if config.BACKGROUND_MUSIC_PATH and os.path.exists(config.BACKGROUND_MUSIC_PATH):
        print("    🎵 Adding background music...")
        music_vol = config.BACKGROUND_MUSIC_VOLUME
        cmd = [
            "ffmpeg", "-y",
            "-i", concat_output,
            "-stream_loop", "-1",
            "-i", config.BACKGROUND_MUSIC_PATH,
            "-filter_complex",
            f"[1:a]volume={music_vol}[bg];[0:a][bg]amix=inputs=2:duration=first:dropout_transition=3[a]",
            "-map", "0:v",
            "-map", "[a]",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            final_output,
        ]
        subprocess.run(cmd, capture_output=True, check=True)
    else:
        # No background music — just copy
        os.replace(concat_output, final_output)

    # Clean up temp files (keep segments for debugging)
    print(f"    ✅ Final video: {final_output}")
    return final_output
