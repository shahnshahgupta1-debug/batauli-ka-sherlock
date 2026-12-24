# Batauli ka Sherlock — Automated Comic Video Pipeline

Replicating the **Anadi** zero-laptop automated comic video architecture for **Batauli ka Sherlock** (`shahnshahgupta1@gmail.com`).

## Target Platforms
- **Facebook:** Viraat Gupta (ID & Page)
- **Instagram:** `@Viraat1111`

## Pipeline Architecture
1. **Script (`episodes/<ep>/script.json`)**: Shot-by-shot dialogue, narration, kinetic text, SFX, ambience, and BGM cues.
2. **Voices (`scripts/generate_voices.py`)**: Gemini Flash TTS (`GEMINI_API_KEY`) generates natural conversational Hindi audio and exact timing.
3. **Images (`scripts/generate_images.py`)**: Cloudflare Workers AI (`CF_API_TOKEN`, `CF_ACCOUNT_ID`) generates 9:16 comic frames with character consistency, followed by `color-matcher` palette harmonization.
4. **Assembly (`scripts/assemble_video.py`)**: FFmpeg + Pillow renders Ken Burns motion, comic speech bubbles, subtitles, kinetic text, visual overlays (film grain, flash cuts, glow), corner logo, 10s end plate, and ducked multi-layer audio.
5. **Cloud Automation (`.github/workflows/generate_episode.yml`)**: Runs end-to-end on GitHub Actions without needing a local computer.
