#!/usr/bin/env python3
"""
YouTube Factory — AI Content Pipeline (Full Video)
====================================================
Generate complete "How It's Made" videos from a single command.

Usage:
    python factory.py "pencil"                          # Full pipeline → MP4
    python factory.py "glass bottle" --script-only      # Script + prompts only (no API costs)
    python factory.py "zipper" --skip-video             # Everything except final video assembly
    python factory.py "pencil" --visual-mode video      # Use AI video clips instead of images
"""

import argparse
import json
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path

from openai import OpenAI

import config
import prompts
from voiceover import generate_all_voiceovers
from visuals import generate_visuals
from thumbnail_gen import generate_thumbnail
from editor import assemble_final_video

# Global cache for LLM responses (for development/testing)
LLM_CACHE = {}
ENABLE_CACHE = os.environ.get("ENABLE_LLM_CACHE", "false").lower() == "true"

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("youtube_factory.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def create_client():
    """Create OpenAI client."""
    api_key = config.OPENAI_API_KEY
    if api_key == "YOUR_API_KEY_HERE":
        print("\n[ERROR] Set your OpenAI API key in config.py or OPENAI_API_KEY env var")
        sys.exit(1)
    return OpenAI(api_key=api_key)


def call_llm(client, prompt, step_name, max_retries=3):
    """Call the LLM and parse JSON response with retry logic and caching."""
    cache_key = f"{step_name}:{hash(prompt)}"
    
    # Check cache first
    if ENABLE_CACHE and cache_key in LLM_CACHE:
        logger.info(f"Using cached response for {step_name}")
        return LLM_CACHE[cache_key]
    
    print(f"  ⏳ {step_name}...")
    logger.info(f"Starting {step_name}")
    start = time.time()
    
    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model=config.MODEL,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant. Always respond with valid JSON only. No markdown, no code fences, no explanation — just the JSON object."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                response_format={"type": "json_object"}
            )
            
            content = response.usage
            elapsed = time.time() - start
            result_text = response.choices[0].message.content
            
            try:
                result = json.loads(result_text)
            except json.JSONDecodeError:
                # Try to extract JSON from the response
                start_idx = result_text.find("{")
                end_idx = result_text.rfind("}") + 1
                if start_idx != -1 and end_idx > start_idx:
                    result = json.loads(result_text[start_idx:end_idx])
                else:
                    logger.error(f"Failed to parse JSON for {step_name}: {result_text[:500]}")
                    raise ValueError(f"Invalid JSON response for {step_name}")
            
            tokens = response.usage.total_tokens if response.usage else "?"
            print(f"  ✅ {step_name} done ({elapsed:.1f}s, {tokens} tokens)")
            logger.info(f"Completed {step_name} in {elapsed:.1f}s")
            
            # Cache the result
            if ENABLE_CACHE:
                LLM_CACHE[cache_key] = result
            
            return result
            
        except Exception as e:
            logger.warning(f"Attempt {attempt + 1} failed for {step_name}: {e}")
            if attempt < max_retries - 1:
                wait_time = 2 ** attempt  # Exponential backoff
                logger.info(f"Retrying {step_name} in {wait_time}s")
                time.sleep(wait_time)
            else:
                logger.error(f"All retries failed for {step_name}")
                raise


def step_research(client, object_name):
    """Step 1: Research the manufacturing process."""
    prompt = prompts.RESEARCH_PROMPT.format(object=object_name)
    return call_llm(client, prompt, "Researching manufacturing process")


def step_script(client, object_name, research_data, video_length):
    """Step 2: Generate the full video script with teaser."""
    prompt = prompts.SCRIPT_PROMPT.format(
        channel_name=config.CHANNEL_NAME,
        object=object_name,
        research_data=json.dumps(research_data, indent=2),
        video_length=video_length
    )
    return call_llm(client, prompt, "Writing video script")


def step_video_prompts(client, script_data, style):
    """Step 3: Generate AI video prompts for each scene."""
    sections_text = json.dumps(script_data.get("sections", []), indent=2)
    prompt = prompts.VIDEO_PROMPTS_PROMPT.format(
        sections_data=sections_text,
        style=style
    )
    return call_llm(client, prompt, "Generating video prompts")


def step_thumbnail(client, title, object_name):
    """Step 4: Generate thumbnail prompts."""
    prompt = prompts.THUMBNAIL_PROMPT.format(
        title=title,
        object=object_name
    )
    return call_llm(client, prompt, "Creating thumbnail prompts")


def step_seo(client, title, object_name):
    """Step 5: Generate SEO metadata."""
    prompt = prompts.SEO_PROMPT.format(
        object=object_name,
        channel_name=config.CHANNEL_NAME,
        title=title
    )
    return call_llm(client, prompt, "Generating SEO metadata")


def format_script_readable(script_data):
    """Convert script JSON into a readable script document."""
    lines = []
    lines.append("=" * 70)
    lines.append(f"SCRIPT: {script_data.get('title', 'Untitled')}")
    lines.append(f"Duration: ~{script_data.get('estimated_duration_minutes', '?')} minutes")
    lines.append(f"Word count: ~{script_data.get('total_word_count', '?')}")
    lines.append("=" * 70)
    lines.append("")

    for section in script_data.get("sections", []):
        ts = f"[{section['timestamp_start']} - {section['timestamp_end']}]"
        lines.append(f"{ts} {section['section_name']}")
        lines.append("-" * 50)
        lines.append(f"  VISUAL: {section['visual_direction']}")
        lines.append("")
        lines.append(f"  NARRATION: \"{section['narration']}\"")
        if section.get("on_screen_text"):
            lines.append(f"  ON SCREEN: {section['on_screen_text']}")
        lines.append("")

    # Teaser
    teaser = script_data.get("teaser", {})
    if teaser:
        lines.append("=" * 70)
        lines.append(f"🎬 COMING NEXT: {teaser.get('next_object', '???')}")
        lines.append("=" * 70)
        lines.append(f"  VISUAL: {teaser.get('visual_direction', '')}")
        lines.append(f"  NARRATION: \"{teaser.get('narration', '')}\"")
        lines.append("")

    return "\n".join(lines)


def format_video_prompts_readable(video_data):
    """Format video prompts for easy copy-paste into AI tools."""
    lines = []
    lines.append("=" * 70)
    lines.append("AI VIDEO GENERATION PROMPTS")
    lines.append("=" * 70)
    lines.append("")

    for i, clip in enumerate(video_data.get("clips", []), 1):
        lines.append(f"--- CLIP {i}: {clip['section_name']} ({clip['clip_duration_seconds']}s) ---")
        lines.append(f"Tool: {clip.get('suggested_tool', 'any')}")
        lines.append("")
        lines.append(f"VIDEO PROMPT:")
        lines.append(clip["video_prompt"])
        lines.append("")
        lines.append(f"FALLBACK IMAGE PROMPT:")
        lines.append(clip["fallback_image_prompt"])
        lines.append("")

    return "\n".join(lines)


def format_full_output(object_name, research, script, video_prompts, thumbnails, seo):
    """Combine everything into one production document."""
    divider = "\n" + "█" * 70 + "\n"

    parts = []

    # Header
    parts.append("█" * 70)
    parts.append(f"  YOUTUBE FACTORY — PRODUCTION PACKAGE")
    parts.append(f"  Object: {object_name.upper()}")
    parts.append(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    parts.append(f"  Channel: {config.CHANNEL_NAME}")
    parts.append("█" * 70)

    # PART 1: Research
    parts.append(divider)
    parts.append("PART 1: RESEARCH")
    parts.append(divider)
    parts.append(f"Annual production: {research.get('annual_production', 'N/A')}")
    parts.append(f"Surprising connection: {research.get('surprising_connection', 'N/A')}")
    parts.append("")
    parts.append("RAW MATERIALS:")
    for mat in research.get("raw_materials", []):
        parts.append(f"  • {mat['name']} — {mat['source']} ({mat['purpose']})")
    parts.append("")
    parts.append("MANUFACTURING STEPS:")
    for step in research.get("manufacturing_steps", []):
        parts.append(f"  {step['step_number']}. {step['title']}")
        parts.append(f"     {step['description']}")
        parts.append(f"     💡 {step['key_detail']}")
    parts.append("")
    parts.append("FUN FACTS:")
    for fact in research.get("fun_facts", []):
        parts.append(f"  • {fact}")
    parts.append("")
    parts.append("RELATED OBJECTS (future video ideas):")
    for obj in research.get("related_objects", []):
        parts.append(f"  → {obj['name']}: {obj['hook']}")

    # PART 2: Script
    parts.append(divider)
    parts.append("PART 2: VIDEO SCRIPT")
    parts.append(divider)
    parts.append(format_script_readable(script))

    # PART 3: Video Prompts
    parts.append(divider)
    parts.append("PART 3: AI VIDEO PROMPTS")
    parts.append(divider)
    parts.append(format_video_prompts_readable(video_prompts))

    # PART 4: Thumbnails
    parts.append(divider)
    parts.append("PART 4: THUMBNAIL PROMPTS")
    parts.append(divider)
    for i, thumb in enumerate(thumbnails.get("thumbnails", []), 1):
        parts.append(f"--- THUMBNAIL OPTION {i}: {thumb['concept']} ---")
        parts.append(f"IMAGE PROMPT: {thumb['image_prompt']}")
        parts.append(f"TEXT OVERLAY: {thumb['text_overlay_suggestion']}")
        parts.append("")

    # PART 5: SEO
    parts.append(divider)
    parts.append("PART 5: SEO & METADATA")
    parts.append(divider)
    parts.append("TITLE OPTIONS:")
    for t in seo.get("titles", []):
        parts.append(f"  • {t}")
    parts.append("")
    parts.append(f"CATEGORY: {seo.get('category', 'N/A')}")
    parts.append("")
    parts.append("TAGS:")
    parts.append(", ".join(seo.get("tags", [])))
    parts.append("")
    parts.append("HASHTAGS:")
    parts.append(" ".join(seo.get("hashtags", [])))
    parts.append("")
    parts.append("TARGET KEYWORDS:")
    for kw in seo.get("target_keywords", []):
        parts.append(f"  • {kw}")
    parts.append("")
    parts.append("DESCRIPTION:")
    parts.append(seo.get("description", ""))

    # PART 6: Next video teaser summary
    teaser = script.get("teaser", {})
    if teaser:
        parts.append(divider)
        parts.append("PART 6: NEXT VIDEO TEASER")
        parts.append(divider)
        parts.append(f"NEXT OBJECT: {teaser.get('next_object', '???')}")
        parts.append(f"HOOK: {teaser.get('next_object_hook', '')}")
        parts.append(f"TEASER NARRATION: \"{teaser.get('narration', '')}\"")
        parts.append("")
        parts.append("👉 Run this next:")
        parts.append(f'   python factory.py "{teaser.get("next_object", "")}"')

    parts.append("")
    parts.append("█" * 70)
    parts.append("  END OF PRODUCTION PACKAGE")
    parts.append("█" * 70)

    return "\n".join(parts)


def main():
    # Validate configuration at startup
    config.validate_config()
    
    parser = argparse.ArgumentParser(
        description="YouTube Factory — Generate complete 'How It's Made' videos"
    )
    parser.add_argument("object", help="The object to make a video about (e.g., 'pencil', 'glass bottle')")
    parser.add_argument("--style", default=config.DEFAULT_STYLE, help="Visual style for video prompts")
    parser.add_argument("--length", type=int, default=config.DEFAULT_VIDEO_LENGTH_MINUTES, help="Target video length in minutes")
    parser.add_argument("--visual-mode", choices=["images", "video"], default=config.VISUAL_MODE, help="Visual generation mode")
    parser.add_argument("--script-only", action="store_true", help="Only generate script + prompts (no media generation)")
    parser.add_argument("--skip-video", action="store_true", help="Generate all assets but skip final video assembly")
    parser.add_argument("--output-json", action="store_true", help="Also save raw JSON data")
    parser.add_argument("--enable-cache", action="store_true", help="Enable LLM response caching for development")

    args = parser.parse_args()
    object_name = args.object.strip()

    # Enable cache if requested
    global ENABLE_CACHE
    ENABLE_CACHE = args.enable_cache or ENABLE_CACHE

    logger.info(f"Starting YouTube Factory for object: {object_name}")
    
    print(f"\n{'='*60}")
    print(f"  🏭 YOUTUBE FACTORY — FULL PIPELINE")
    print(f"  Object: {object_name.upper()}")
    print(f"  Style: {args.style} | Length: {args.length} min")
    print(f"  Visual mode: {args.visual_mode}")
    if ENABLE_CACHE:
        print(f"  Cache: ENABLED")
    if args.script_only:
        print(f"  Mode: SCRIPT ONLY (no media generation)")
    elif args.skip_video:
        print(f"  Mode: ASSETS ONLY (no final video assembly)")
    print(f"{'='*60}\n")

    client = create_client()

    # Create output directory for this object
    safe_name = object_name.lower().replace(" ", "_").replace("/", "_")
    date_str = datetime.now().strftime("%Y%m%d_%H%M")
    project_dir = Path(config.OUTPUT_DIR) / f"{safe_name}_{date_str}"
    project_dir.mkdir(parents=True, exist_ok=True)

    total_steps = 5 if args.script_only else 9

    # ============================================================
    # PHASE 1: CONTENT GENERATION (LLM)
    # ============================================================
    logger.info("Starting Phase 1: Content Generation")
    print(f"[1/{total_steps}] RESEARCH")
    research = step_research(client, object_name)

    print(f"\n[2/{total_steps}] SCRIPT")
    script = step_script(client, object_name, research, args.length)
    title = script.get("title", f"How {object_name.title()} Is Made")

    print(f"\n[3/{total_steps}] VIDEO PROMPTS")
    video_prompts = step_video_prompts(client, script, args.style)

    print(f"\n[4/{total_steps}] THUMBNAIL PROMPTS")
    thumbnails = step_thumbnail(client, title, object_name)

    print(f"\n[5/{total_steps}] SEO METADATA")
    seo = step_seo(client, title, object_name)

    # Save production document + raw JSON
    full_output = format_full_output(object_name, research, script, video_prompts, thumbnails, seo)
    prod_file = project_dir / "production_package.txt"
    prod_file.write_text(full_output, encoding="utf-8")
    print(f"\n  📄 Production package saved: {prod_file}")

    if args.output_json:
        raw_data = {
            "object": object_name,
            "generated_at": datetime.now().isoformat(),
            "research": research,
            "script": script,
            "video_prompts": video_prompts,
            "thumbnails": thumbnails,
            "seo": seo,
        }
        json_file = project_dir / "raw_data.json"
        json_file.write_text(json.dumps(raw_data, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"  📄 Raw JSON saved: {json_file}")

    if args.script_only:
        print(f"\n  🎉 Script-only mode complete! Files in: {project_dir}\n")
        _print_teaser(script)
        return

    # ============================================================
    # PHASE 2: MEDIA GENERATION (API calls)
    # ============================================================
    logger.info("Starting Phase 2: Media Generation")
    print(f"\n{'='*60}")
    print(f"  🎬 PHASE 2: GENERATING MEDIA ASSETS")
    print(f"{'='*60}\n")

    # Voiceover
    print(f"[6/{total_steps}] VOICEOVER (ElevenLabs)")
    if config.ELEVENLABS_API_KEY == "YOUR_ELEVENLABS_KEY_HERE":
        print("  ⚠️  ElevenLabs API key not set — skipping voiceover")
        print("  Set ELEVENLABS_API_KEY in config.py to enable")
        voiceover_results = []
    else:
        voiceover_results = generate_all_voiceovers(script, str(project_dir))

    # Visuals (images or video clips)
    print(f"\n[7/{total_steps}] VISUALS ({args.visual_mode.upper()} mode)")
    if args.visual_mode == "video" and config.REPLICATE_API_TOKEN == "YOUR_REPLICATE_TOKEN_HERE":
        print("  ⚠️  Replicate API token not set — falling back to image mode")
        args.visual_mode = "images"
    visual_results = generate_visuals(video_prompts, str(project_dir), mode=args.visual_mode)

    # Thumbnails
    print(f"\n[8/{total_steps}] THUMBNAIL IMAGES")
    thumbnail_results = generate_thumbnail(thumbnails, str(project_dir))

    if args.skip_video:
        print(f"\n  🎉 Assets generated! Files in: {project_dir}")
        print(f"  Voiceover clips: {len(voiceover_results)}")
        print(f"  Visual assets: {len(visual_results)}")
        print(f"  Thumbnails: {len(thumbnail_results)}")
        _print_teaser(script)
        return

    # ============================================================
    # PHASE 3: VIDEO ASSEMBLY (FFmpeg)
    # ============================================================
    logger.info("Starting Phase 3: Video Assembly")
    print(f"\n{'='*60}")
    print(f"  🎬 PHASE 3: ASSEMBLING FINAL VIDEO")
    print(f"{'='*60}\n")

    print(f"[9/{total_steps}] FINAL VIDEO")
    if not voiceover_results:
        print("  ❌ Cannot assemble video without voiceover clips.")
        print("  Set your ElevenLabs API key and re-run, or use --skip-video")
    elif not visual_results:
        print("  ❌ Cannot assemble video without visual assets.")
    else:
        try:
            final_video = assemble_final_video(
                voiceover_results, visual_results,
                str(project_dir), visual_mode=args.visual_mode
            )
            if final_video:
                print(f"\n  🎉 FINAL VIDEO READY: {final_video}")
        except FileNotFoundError:
            print("  ❌ FFmpeg not found! Install FFmpeg and add it to your PATH.")
            print("  Download: https://ffmpeg.org/download.html")
        except Exception as e:
            print(f"  ❌ Video assembly failed: {e}")

    # ============================================================
    # SUMMARY
    # ============================================================
    print(f"\n{'='*60}")
    print(f"  📁 ALL FILES: {project_dir}")
    print(f"{'='*60}")
    _print_project_summary(project_dir)
    _print_teaser(script)
    print()


def _print_teaser(script):
    """Print the next video suggestion."""
    teaser = script.get("teaser", {})
    if teaser:
        print(f"\n{'='*60}")
        print(f"  🎬 NEXT VIDEO: {teaser.get('next_object', '???')}")
        print(f"  Teaser: {teaser.get('next_object_hook', '')}")
        print(f"  Run: python factory.py \"{teaser.get('next_object', '')}\"")
        print(f"{'='*60}")


def _print_project_summary(project_dir):
    """Print a summary of generated files."""
    project_path = Path(project_dir)
    for item in sorted(project_path.rglob("*")):
        if item.is_file() and not item.parent.name.startswith("_"):
            size_kb = item.stat().st_size / 1024
            rel = item.relative_to(project_path)
            print(f"    {rel} ({size_kb:.0f} KB)")


if __name__ == "__main__":
    main()
