# ToonForge AI — CPU Animation Studio

A local-first content-to-video application. Write narration, select a style and generate a real MP4 with moving vector cartoon characters, themed scenery, synthetic speech, captions and an optional original synthesized score. No paid API is needed for Script mode.

## Run
Docker (recommended; includes fonts, FFmpeg and eSpeak NG):

    docker build -t toonforge .
    docker run --rm -p 127.0.0.1:8000:8000 toonforge

Open http://localhost:8000. For a native setup install Python 3.12, FFmpeg, eSpeak NG and Noto/DejaVu fonts; install requirements and run python app.py. Linux font paths are used by default.

## Optional AI storyboard
Run Ollama separately on a trusted machine, pull qwen2.5:3b (or another compatible model), and set OLLAMA_URL to its reachable base URL plus optional OLLAMA_MODEL. The AI mode expands content into structured narration and scene themes. Script mode works without an LLM and preserves the provided words. Do not expose Ollama directly to the public internet.

## What V0.1 supports
- Three original 2D palettes, six themed backgrounds plus meadow, procedural walking, gestures, blinking and audio-amplitude mouth movement.
- English, Hindi and experimental Hinglish via offline eSpeak NG male/female variants. Robotic speech is expected; this is not neural narration or phoneme-accurate lip sync.
- 9:16, 16:9, 1:1 MP4, 720p-class output (upscaled from vector raster frames), captions, synthesized ambient music.
- Live job progress, scene list, in-browser preview and MP4 download.
- Single render worker, bounded queue, max 2,200 input characters / 18 script scenes / 180 seconds of narration. Duration is based on speech.
- No generative 3D animation, image/video diffusion, multi-character acting, persistent accounts or project history yet.

## Hosting and security
For public or private hosted deployment set a strong STUDIO_PASSWORD environment variable before starting the service; use HTTPS. HTTP Basic Auth accepts any username with that password. This is a single-owner studio, not a multi-tenant service. Never commit secrets. Use a single Gunicorn worker as jobs are in process memory; restarts lose job metadata. Successful/failed jobs expire after an hour when a new job is submitted. Use ephemeral disk or regularly clean renders after restarts. CPU rendering can be slow and free hosting may not provide sufficient resources. No hosting or paid GPU is provisioned by this repository.

## Tests
    python -m unittest discover -s tests
    RUN_RENDER_TEST=1 python -m unittest discover -s tests

The optional integration test checks that FFmpeg produces both audio and video streams. Review captions, voice quality, generated story, and publishing rights before releasing videos. Original procedural assets do not guarantee absence of third-party claims on user content.

## Roadmap
Neural Hindi/English narration, character reference assets and consistent multi-character scenes, GPU image-to-video provider, phoneme-based lip sync, editing timeline, persistent project storage, and optional publishing integration.

## V0.2 optional providers and browser history
Saved stories and settings persist in browser localStorage; rendered videos still expire. The GPU selector requires COMFY_URL, COMFY_WORKFLOW (absolute path to a tested API-format workflow JSON with __PROMPT__ and optional __SEED__ placeholders), and COMFY_VIDEO_NODE (output node ID). COMFY_TOKEN is optional. Configure a trusted GPU worker yourself; no model or GPU is bundled. GPU scenes are looped to match narration, not guaranteed character-consistent or lip-synced. Neural speech requires Piper installed on the app host and PIPER_MODELS JSON mapping language:voice to local ONNX models (with config files). Neither optional provider is enabled on free CPU hosting. Review model licenses and generated assets.

## Story splitting fix
Long dialogue-rich scripts are automatically grouped into at most 18 render scenes without removing words. The 2,200-character input limit and 180-second narration limit still apply.

## V0.3 director studio
Editable storyboard with reorder/delete/add, scene location and motion, limited quick commands (not an LLM), 90–160 WPM presets, longer scene pauses, 20 fps, story-triggered rain and magic effects, and eSpeak phoneme event to viseme mapping for speaking characters. Speech helper runs in a subprocess with CLI fallback; lip sync remains approximate and is not applied to GPU clips. Hindi neural models are not bundled; select a properly licensed model if monetizing. No full generative cinematic engine or stock media library is included on CPU hosting.
