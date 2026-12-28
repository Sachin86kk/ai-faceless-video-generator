# ToonForge AI · Cutroom and 3D Character Studio

Create a voiced cartoon short from a script or a recording on your own machine. Open /characters to direct a 3D performance. It includes 126 animal presets across nine groups, Dev and Mira as human performers, and Pip the robot. The cast is made from animated 3D meshes with expressive eyes, brows, articulated limbs, shadows and moving cameras. Related animals share parts of a rig. These are stylized characters.

## Run on your computer

Install Docker, start it, and open a terminal in the directory containing the Dockerfile. For basic local speech or a recording, run the following commands.

```sh
docker build -t toonforge-3d .
docker run --rm -p 127.0.0.1:8000:8000 toonforge-3d
```

Open [the studio](http://127.0.0.1:8000/characters). Select **Try the Hindi animal cast** to load five editable shots. This loads the scene directions and text. The voice you select supplies the sound. Choose **Use my own voice track** for natural delivery, or see the optional local models below. The basic eSpeak voice sounds robotic. The sample does not include a private voice or recording.

For native Linux, install Python 3.12, FFmpeg with H.264 and AAC, eSpeak NG, DejaVu and Noto fonts including Devanagari, and Mesa with EGL and OpenGL 3.3. The Dockerfile lists Debian package names. In a virtual environment, run `python -m pip install -r requirements.txt`, then `python app.py`. A dedicated GPU is optional. Mesa software rendering can take several minutes for a short clip. Try one line first. The classic 2D mode works without EGL.

## Direct a scene

1. Paste the script. Choose Hindi, English or experimental Hinglish. Build the editable storyboard. Editing the main script resets the storyboard.
2. Search by name or group in **Cast and lighting**. Try **elephant**, **haathi** or **हाथी**. The global character speaks on lines set to **default**.
3. Use **Match animals in my script** to fill unassigned lines. The first recognized animal is the speaker. The second is the listener. For example, “हाथी ने शेर से कहा।” casts Elephant and Lion. This is name matching. Check ambiguous sentences and select roles manually as needed.
4. In each line, select **On screen**, **Listener**, **Line voice**, setting, movement, light and camera. Pick **solo** to omit a listener. Use **pair** for a conversation or **close** to focus on the speaker. Walking uses wide framing. A recorded track already contains all speakers, so line voice is hidden.
5. To direct Pip, choose it as the listener. Use “बत्ती जलाओ” or “light” to illuminate the antenna, and “नाच” or “dance” for a dance. **Robot cue** sets the start in seconds from that scene's beginning. Leave it blank for an estimate. Arbitrary props and actions aren't inferred from speech.
6. Generate, preview and download the MP4. 3D exports run at 30 fps at 720×1280, 1280×720 or 720×720. Classic cartoons and optional ComfyUI clips run at 20 fps. Limits are 2,200 characters, 18 scenes and 180 seconds of output. Long dialogue is grouped to fit the scene limit.

## Voice and timing

**Your own recording** works in 3D script mode. Use a clear track in the same language and order as the script, including all lines. Choose a browser-decodable audio file such as WAV or MP3, up to 25 MB and 0.34–180 seconds. The browser decodes and mixes it to 24 kHz mono PCM. The studio aligns a phonetic guide to the track and chooses scene cuts near quiet frames. Input music, overlapping voices, mismatched text and noise reduce accuracy. No generated voice is mixed into the recording.

**Optional Hindi Piper voices** require one model download during setup. Review both model cards before use, especially for monetized content. The cards describe CC BY-NC-SA 4.0 training data. Check the terms for the model and your intended use independently. See [Priyamvada](https://huggingface.co/rhasspy/piper-voices/blob/main/hi/hi_IN/priyamvada/medium/MODEL_CARD) and [Pratham](https://huggingface.co/rhasspy/piper-voices/blob/main/hi/hi_IN/pratham/medium/MODEL_CARD). For a recording, use audio you have permission to publish.

```sh
docker build --build-arg HINDI_VOICES=1 -t toonforge-hindi .
docker run --rm -p 127.0.0.1:8000:8000 toonforge-hindi
```

For native installation run `python -m pip install onnx` and `python setup_hindi.py`. Restart the app. The installer verifies file hashes, then exposes the existing phoneme durations for these two specific models. You can set `TOONFORGE_VOICES` to a different directory or `PIPER_MODELS` to a JSON map such as `{"English:female":"/models/voice.onnx"}` with a neighboring .onnx.json config. The browser chooses neural speech when a matching model is available. Check the narrator for every line.

**Lip timing** moves the performance by up to 250 ms earlier or later. Jaw, width, rounding, teeth, emphasis and gestures use the dialogue track before the optional ambient score is mixed. The frame count comes from the actual speech samples. Playback and speech share a clock. Mouth shapes are estimates, especially on uploaded audio and voices without phoneme alignment. For unsupported alignments the jaw uses loudness. Only the speaking performer mouths the line.

## Storage and optional services

- The last 15 scripts, scene choices and settings are kept in browser localStorage. You can remove individual entries. Audio uploads are excluded from that history. Select the recording again when reopening a story.
- When self-hosting, the browser sends the script and any decoded audio to the host running this app. Local rendering writes `renders/<job-id>/video.mp4` and an encoder log on that host. Set `RENDER_DIR` to change this location. Temporary narration WAVs are removed after rendering. The MP4 contains the voice. Successful and failed jobs over one hour old are swept when another job is submitted. A restart loses the in-memory job index and may leave files on disk. Download your video before the container stops. Use a persistent volume if you want to keep the files. No cloud archive or social media upload runs automatically.
- One worker renders, with up to three jobs running or queued. Keep one Gunicorn worker. Bind locally for personal use. Set a strong `STUDIO_PASSWORD` and use HTTPS on a hosted instance. Basic Auth accepts any username with that password. The studio is single-owner.
- For optional story expansion, point `OLLAMA_URL` at a trusted Ollama server and optionally set `OLLAMA_MODEL` (default qwen2.5:3b). For ComfyUI, configure `COMFY_URL`, `COMFY_WORKFLOW` (absolute path to API-format JSON containing __PROMPT__ and optionally __SEED__) and `COMFY_VIDEO_NODE`. `COMFY_TOKEN` is optional. These services receive the relevant prompts when selected. ComfyUI clips loop to the narration and do not use the 3D rig.

## Development and tests

The API accepts `visual` set to `3d`, `cpu` or `gpu`. Older JSON clients default to 2D. The following request uses two speaking roles.

```json
{
  "script": "नमस्ते! कैसे हो?",
  "visual": "3d",
  "language": "Hindi",
  "music": false,
  "scenes": [
    {"text": "नमस्ते!", "theme": "forest", "character": "lion", "companion": "rabbit", "voice": "male", "shot": "pair"},
    {"text": "कैसे हो?", "theme": "forest", "character": "rabbit", "companion": "lion", "voice": "female", "shot": "pair"}
  ]
}
```

Post JSON to `/api/jobs`, poll `/api/jobs/<id>` and download from `/api/jobs/<id>/video?download=1`. The recording route instead accepts a multipart `options` JSON field, a `pcm` file with raw signed 16-bit little-endian mono speech at 24 kHz and an `X-ToonForge` header set to `recording`.

Edit `animals.py` to extend the preset catalog. Run `python make_cast.py` to regenerate previews from the rigs. `stage.py` and the GLSL files render meshes. `performance.py` drives the timing. For local tests run the following commands.

```sh
python -m unittest discover -s tests -v
RUN_RENDER_TEST=1 python -m unittest discover -s tests -v
```

The second command exercises the full cast and MP4 encoding. The Hindi conversation test runs when both models are installed.

## Small web hosts

Set `TOONFORGE_SMALL_HOST=1` and `LP_NUM_THREADS=1` on memory-limited servers. This uses one isolated process per neural line, releases model memory before 3D rendering and enables **Quick preview** by default. Quick preview renders at 20 fps in 360×640, 640×360 or 480×480. Turn the checkbox off for the standard 30 fps 3D output. Start with one line, especially on a shared CPU. The API also accepts a boolean `preview` option. Use the Docker build argument `HINDI_VOICES=1` if both Hindi models should be installed. Set `STUDIO_PASSWORD` as a private runtime environment variable before exposing a hosted studio. Use any username when prompted.

## Cutroom

Open `/` for the browser editor. Build a sequence from up to 40 lines, or import photos and short clips. Script mode maps keywords to five procedural animated backdrops. Choose AI shot for model-generated footage. Uploaded timeline media and microphone takes remain in browser memory. Narrate caption sends the selected line to the Flask speech endpoint. Export in a visible tab before navigation. MediaRecorder uses MP4 where supported or WebM otherwise. Browser exports run in real time and can drop frames on slow devices. Keep the original 3D MP4 for full-quality playback.

For optional paid Wan generation, configure `STUDIO_PASSWORD` and `FAL_KEY` as private server variables. Only enable this on a trusted private instance. Anyone with studio access can use your provider balance. Set provider spending limits first. Each confirmed shot sends the prompt and optional resized JPEG to fal.ai. The provider receives and hosts the resulting clip under its own retention policy. Check your provider history before resubmitting a timed-out job. No key is needed for the browser or character editors.

Run `TEST_EGL=1 python -m unittest discover -s tests` on a host with Mesa EGL and FFmpeg for the draft encoding test.
