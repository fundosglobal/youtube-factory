# ============================================================
# YouTube Factory — LLM Prompts
# ============================================================

RESEARCH_PROMPT = """You are an expert researcher specializing in manufacturing processes and industrial production.

Research how "{object}" is made. Provide ACCURATE, DETAILED manufacturing steps.

Return a JSON object with this EXACT structure:
{{
  "object": "{object}",
  "raw_materials": [
    {{"name": "material name", "source": "where it comes from", "purpose": "why it's needed"}}
  ],
  "manufacturing_steps": [
    {{"step_number": 1, "title": "Step title", "description": "Detailed description of what happens", "key_detail": "One specific interesting technical detail"}}
  ],
  "fun_facts": [
    "Interesting fact 1",
    "Interesting fact 2",
    "Interesting fact 3",
    "Interesting fact 4",
    "Interesting fact 5"
  ],
  "related_objects": [
    {{"name": "related object 1", "hook": "One-line teaser about why its manufacturing is mind-blowing"}},
    {{"name": "related object 2", "hook": "One-line teaser"}},
    {{"name": "related object 3", "hook": "One-line teaser"}}
  ],
  "annual_production": "How many are made per year globally",
  "surprising_connection": "One surprising fact connecting this object to something unexpected"
}}

IMPORTANT: Be factually accurate. Real manufacturing processes only. No hallucination."""


SCRIPT_PROMPT = """You are an elite YouTube scriptwriter for a documentary channel called "{channel_name}".
Your style: captivating, clear, slightly awe-inspiring. Like a calm documentary narrator who makes everyday things feel extraordinary.

Write a FULL YouTube script for "How {object} Is Made" using this research data:

{research_data}

RULES:
- Target length: {video_length} minutes of narration (~150 words per minute)
- Every section needs [VISUAL] directions AND [NARRATION] text
- Open with an irresistible HOOK (first 15 seconds must grab attention)
- Use the manufacturing steps in order — walk the viewer through the full journey
- Include 2-3 fun facts naturally woven into narration (don't just list them)
- Build a sense of wonder — make the viewer feel amazed by something they took for granted
- End with a powerful "you'll never look at this the same way" closing line

TEASER REQUIREMENT (CRITICAL):
After the closing line, include a "COMING NEXT" teaser section. Pick the BEST option from the related objects and write a 15-second teaser that makes viewers DESPERATE to see the next video.
Format:
[TEASER]
VISUAL: Preview shots of next object being manufactured
NARRATION: "Next week, we're stepping inside a place where [dramatic setup]... [object name]. [Intriguing question]. Subscribe so you don't miss it."

OUTPUT FORMAT — return JSON:
{{
  "title": "Video title",
  "sections": [
    {{
      "timestamp_start": "0:00",
      "timestamp_end": "0:20",
      "section_name": "HOOK",
      "visual_direction": "Detailed visual description for AI video generation",
      "narration": "Exact words the narrator says",
      "on_screen_text": "Any text overlays (or null)"
    }}
  ],
  "teaser": {{
    "next_object": "Name of next video's object",
    "next_object_hook": "The teaser hook line",
    "visual_direction": "Visual direction for the teaser",
    "narration": "Teaser narration text"
  }},
  "total_word_count": 1200,
  "estimated_duration_minutes": 8
}}"""


VIDEO_PROMPTS_PROMPT = """You are an expert AI video prompt engineer. You create prompts for AI video generation tools (Sora, Kling, Runway, Vidu).

For each section of this YouTube script, write an optimized AI video generation prompt.

SCRIPT SECTIONS:
{sections_data}

For EACH section, write a prompt that will generate a 5-15 second video clip.

PROMPT RULES:
- Start with camera angle/movement
- Describe the scene in detail: subject, environment, lighting, mood
- Specify style: "{style}"
- End with quality tags: "4K, cinematic lighting, smooth motion, documentary style"
- Avoid text in the video (AI video tools struggle with text)
- Each prompt should be self-contained (the AI tool has no context of other clips)

Return JSON:
{{
  "clips": [
    {{
      "section_name": "Section name from script",
      "clip_duration_seconds": 8,
      "video_prompt": "The full AI video generation prompt",
      "fallback_image_prompt": "A simpler prompt for AI image generation if video fails",
      "suggested_tool": "kling" | "sora" | "runway"
    }}
  ]
}}"""


THUMBNAIL_PROMPT = """Generate 3 AI image prompts for YouTube thumbnails for a video titled "{title}" about how {object} is made.

Thumbnail rules:
- Must be visually striking at small sizes
- Show the object in a dramatic/unusual context (cross-section, exploded view, factory setting)
- Strong contrast and bold colors
- NO text in the image (text is added separately in editing)
- Photography style, hyper-detailed, studio lighting

Return JSON:
{{
  "thumbnails": [
    {{
      "concept": "Brief description of the concept",
      "image_prompt": "Full AI image generation prompt",
      "text_overlay_suggestion": "What text to add on top in editing"
    }}
  ]
}}"""


SEO_PROMPT = """Generate YouTube SEO metadata for a video about how {object} is made.

Channel: {channel_name}
Video title: {title}

Return JSON:
{{
  "titles": [
    "Main title (already provided)",
    "Alternative title 1 (more clickbait-y)",
    "Alternative title 2 (more search-friendly)"
  ],
  "description": "Full YouTube description (300+ words) with timestamps, keywords, and subscribe CTA",
  "tags": ["tag1", "tag2", "...up to 30 tags"],
  "hashtags": ["#hashtag1", "#hashtag2", "#hashtag3"],
  "category": "YouTube category",
  "target_keywords": ["primary keyword", "secondary keywords"]
}}"""
