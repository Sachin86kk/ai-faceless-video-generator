import hmac
from animals import ANIMALS, cast_options
import os
import shutil
import threading
import time
import uuid
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from flask import Flask, abort, jsonify, render_template, request, send_file
from creative import creative
from engine import render, plan_script, STYLES, RATIOS, VOICES
from providers import voice_paths, gpu_available
from performance import RATE, MAX_SECONDS
import json

app = Flask(__name__)
app.register_blueprint(creative)
JSON_LIMIT = 24 * 1024
VOICE_LIMIT = RATE * MAX_SECONDS * 2
app.config["MAX_CONTENT_LENGTH"] = VOICE_LIMIT + JSON_LIMIT + 8192
app.config["MAX_FORM_PARTS"] = 2
CHARACTERS = (*ANIMALS, "guide", "explorer", "cup", "kettle")
COMPANIONS = (*CHARACTERS, "auto", "solo", "robot")
SPEAKERS = ("hero", "robot")
SHOTS = ("auto", "close", "wide", "pair")

ROOT = Path(os.getenv("RENDER_DIR", "renders")).resolve()
ROOT.mkdir(parents=True, exist_ok=True)
JOBS = {}
LOCK = threading.Lock()
EXEC = ThreadPoolExecutor(max_workers=1)
TOKEN = os.getenv("STUDIO_PASSWORD", "")
SMALL_HOST = os.getenv("TOONFORGE_SMALL_HOST") == "1"
MAX_ACTIVE = 2 if SMALL_HOST else 3


@app.before_request
def protect():
    if TOKEN and request.path != "/health":
        auth = request.authorization
        if (
            not auth
            or auth.type != "basic"
            or not hmac.compare_digest((auth.password or "").encode(), TOKEN.encode())
        ):
            return ("Studio login required", 401, {"WWW-Authenticate": 'Basic realm="ToonForge Studio"'})
    if request.endpoint == "create" and request.mimetype == "multipart/form-data":
        if request.headers.get("X-ToonForge") != "recording":
            return jsonify(error="Submit recorded audio through the studio."), 415
        return
    request.max_content_length = 2100000 if request.endpoint == "creative.shot" else JSON_LIMIT
    if request.method == "POST" and not request.is_json:
        return jsonify(error="JSON request required."), 415


@app.after_request
def headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/characters")
def home():
    return render_template(
        "index.html",
        animals=cast_options(),
        small_host=SMALL_HOST,
        ai=bool(os.getenv("OLLAMA_URL")),
        voices=sorted(voice_paths()),
        gpu=gpu_available(),
    )


@app.get("/health")
def health():
    ready = all(shutil.which(name) for name in ("ffmpeg", "espeak-ng"))
    return jsonify(
        studio="cutroom-dialogue-2",
        status="ok" if ready else "missing dependencies",
        engine="cpu-vector",
        visuals=["cpu", "3d"],
        animal_count=len(ANIMALS),
        neural_voices=sorted(voice_paths()),
        preview_default=SMALL_HOST,
    ), 200 if ready else 503


def sweep():
    now = time.time()
    for job_id, job in list(JOBS.items()):
        if job["state"] in ("ready", "failed") and now - job["updated"] > 3600:
            shutil.rmtree(ROOT / job_id, ignore_errors=True)
            del JOBS[job_id]


def update(job_id, **fields):
    with LOCK:
        JOBS[job_id].update(fields, updated=time.time())


def work(job_id, script, options):
    try:
        update(job_id, state="running")
        result = render(
            script, options, ROOT / job_id, lambda s, p: update(job_id, stage=s, progress=min(p, 99))
        )
        update(job_id, state="ready", stage="Video ready", progress=100, result=result)
    except Exception as exc:
        app.logger.exception("Render failed for %s", job_id)
        shutil.rmtree(ROOT / job_id, ignore_errors=True)
        msg = (
            str(exc)
            if isinstance(exc, ValueError)
            else "Rendering failed. Check server logs and installed dependencies."
        )
        update(job_id, state="failed", stage="Failed", error=msg)


@app.post("/api/storyboard")
def storyboard():
    data = request.get_json(silent=True)
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("script"), str)
        or not 1 <= len(data["script"].strip()) <= 2200
    ):
        return jsonify(error="Enter 1–2200 characters of story content."), 400
    return jsonify(scenes=plan_script(data["script"], "Hindi", False))


@app.post("/api/jobs")
def create():
    recording = None
    if request.mimetype == "multipart/form-data":
        # Only accept bounded, headerless PCM converted in the browser. Never
        # treat the user's filename as a path or give an upload to a decoder.
        meta = request.form.get("options", "")
        if len(meta.encode()) > JSON_LIMIT or "pcm" not in request.files:
            return jsonify(error="Missing audio or invalid options."), 400
        try:
            data = json.loads(meta)
        except (ValueError, RecursionError):
            return jsonify(error="Invalid options."), 400
        recording = request.files["pcm"].read(VOICE_LIMIT + 1)
        if len(recording) % 2 or not RATE * 2 // 3 <= len(recording) <= VOICE_LIMIT:
            return jsonify(error="Use 0.34 to 180 seconds of mono 24 kHz speech."), 400
    else:
        data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Invalid JSON."), 400
    script = data.get("script")
    if not isinstance(script, str) or not script.strip() or len(script) > 2200:
        return jsonify(error="Enter 1–2200 characters of story content."), 400
    if "preview" in data and type(data["preview"]) is not bool:
        return jsonify(error="Invalid preview setting."), 400
    options = {
        k: data.get(k, v)
        for k, v in {
            "language": "Hindi",
            "preview": SMALL_HOST,
            "ratio": "9:16",
            "style": "storybook",
            "voice": "female",
            "speed": 115,
            "captions": True,
            "music": True,
            "ai": False,
            "neural": False,
            "gpu": False,
        }.items()
    }
    for key, allowed in {
        "language": VOICES,
        "ratio": RATIOS,
        "style": STYLES,
        "voice": ("male", "female"),
    }.items():
        if not isinstance(options[key], str) or options[key] not in allowed:
            return jsonify(error="Invalid " + key), 400
    if type(options["speed"]) is not int or not 85 <= options["speed"] <= 170:
        return jsonify(error="Voice speed must be 85–170."), 400
    if any(type(options[k]) is not bool for k in ("captions", "music", "ai", "neural", "gpu")):
        return jsonify(error="Invalid toggle."), 400
    options["draft"] = data.get("draft") is True and options["preview"]
    options["visual"] = data.get("visual", "gpu" if options["gpu"] else "cpu")
    if options["visual"] not in ("cpu", "3d", "gpu") or (options["gpu"] and options["visual"] != "gpu"):
        return jsonify(error="Invalid visual mode."), 400
    options["gpu"] = options["visual"] == "gpu"
    options["speaker"] = data.get("speaker", "hero")
    options["character"] = data.get("character", "buffalo")
    options["syncMs"] = data.get("syncMs", 0)
    if options["speaker"] not in SPEAKERS or options["character"] not in CHARACTERS:
        return jsonify(error="Invalid cast."), 400
    if type(options["syncMs"]) is not int or not -250 <= options["syncMs"] <= 250:
        return jsonify(error="Lip offset must be within 250 ms."), 400
    if recording is not None:
        if options["neural"] or options["ai"] or options["visual"] != "3d":
            return jsonify(error="Use 3D and an exact script for a recorded voice."), 400
        options["_recording"] = recording
    edited = data.get("scenes")
    if edited is not None:
        if not isinstance(edited, list) or not 1 <= len(edited) <= 18:
            return jsonify(error="Invalid storyboard."), 400
        clean = []
        for s in edited:
            if (
                not isinstance(s, dict)
                or not isinstance(s.get("text"), str)
                or not 1 <= len(s["text"].strip()) <= 600
                or s.get("theme") not in ("forest", "village", "ocean", "city", "space", "mountain", "meadow")
                or s.get("action", "auto") not in ("auto", "talk", "walk", "still")
            ):
                return jsonify(error="Invalid scene."), 400
            cast = {k: s.get(k, options[k]) for k in ("speaker", "character")}
            if (
                cast["speaker"] not in SPEAKERS
                or cast["character"] not in CHARACTERS
                or s.get("shot", "auto") not in SHOTS
            ):
                return jsonify(error="Invalid scene direction."), 400
            if s.get("companion", "auto") not in COMPANIONS:
                return jsonify(error="Invalid companion."), 400
            cast["companion"] = s.get("companion", "auto")
            if "voice" in s and recording is None:
                if s["voice"] not in ("male", "female"):
                    return jsonify(error="Invalid scene voice."), 400
                cast["voice"] = s["voice"]
            if "cueMs" in s:
                if type(s["cueMs"]) is not int or not 0 <= s["cueMs"] <= 180000:
                    return jsonify(error="Invalid action cue."), 400
                cast["cueMs"] = s["cueMs"]
            if "lighting" in s:
                if s["lighting"] not in tuple(STYLES):
                    return jsonify(error="Invalid lighting."), 400
                cast["lighting"] = s["lighting"]
            clean.append(
                dict(
                    text=s["text"].strip(),
                    theme=s["theme"],
                    action=s.get("action", "auto"),
                    shot=s.get("shot", "auto"),
                    **cast,
                )
            )
        if sum(len(s["text"]) for s in clean) > 2200:
            return jsonify(error="Storyboard exceeds 2200 characters."), 400
        options["scenes"] = clean
    if options["neural"]:
        installed = voice_paths()
        for scene in options.get("scenes", [{}]):
            if options["language"] + ":" + scene.get("voice", options["voice"]) not in installed:
                return jsonify(error="Install a matching Piper model for every selected voice."), 400
    if options["gpu"] and not gpu_available():
        return jsonify(error="GPU video worker is not configured."), 400
    if options["ai"] and not os.getenv("OLLAMA_URL"):
        return jsonify(error="AI planner is not configured."), 400
    if not all(shutil.which(name) for name in ("ffmpeg", "espeak-ng")):
        return jsonify(error="FFmpeg and eSpeak NG are required."), 503
    with LOCK:
        sweep()
        if len(JOBS) >= 30 or sum(j["state"] in ("queued", "running") for j in JOBS.values()) >= MAX_ACTIVE:
            return jsonify(error="Studio is busy. Try again later."), 429
        job_id = uuid.uuid4().hex
        JOBS[job_id] = {"state": "queued", "stage": "Queued", "progress": 0, "updated": time.time()}
    EXEC.submit(work, job_id, script.strip(), options)
    return jsonify(id=job_id), 202


@app.get("/api/jobs/<job_id>")
def status(job_id):
    with LOCK:
        job = JOBS.get(job_id)
        if job is None:
            abort(404)
        result = {k: v for k, v in job.items() if k != "updated"}
    if result["state"] == "ready":
        result["video"] = "/api/jobs/" + job_id + "/video"
    return jsonify(result)


@app.get("/api/jobs/<job_id>/video")
def video(job_id):
    with LOCK:
        job = JOBS.get(job_id)
        if not job or job["state"] != "ready":
            abort(404)
    return send_file(
        ROOT / job_id / "video.mp4",
        mimetype="video/mp4",
        conditional=True,
        as_attachment=request.args.get("download") == "1",
        download_name="toonforge-video.mp4",
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "8000")), debug=False)
