"""Narration for browser edits and optional, explicitly requested Wan shots."""
import io
import json
import os
import re
import tempfile
import threading
import urllib.error
import urllib.request
import wave
from urllib.parse import urlsplit

from flask import Blueprint, jsonify, render_template, request, send_file
from performance import RATE, dialogue
from providers import voice_paths

creative = Blueprint("creative", __name__)
speech_slot = threading.BoundedSemaphore(1)
QUEUE = "https://queue.fal.run/fal-ai/wan"


def enabled():
    return bool(os.getenv("FAL_KEY") and os.getenv("STUDIO_PASSWORD"))


@creative.get("/")
def desk():
    return render_template("desk.html", wan=enabled(), voices=voice_paths().keys())


@creative.post("/api/voice")
def voice():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Expected voice settings."), 400
    text, lang, actor = (data.get(k) for k in ("text", "language", "voice"))
    speed = data.get("speed", 140)
    if (not isinstance(text, str) or not 1 <= len(text.strip()) <= 450
            or actor not in ("male", "female") or lang not in ("Hindi", "English")
            or type(speed) is not int or not 85 <= speed <= 170):
        return jsonify(error="Check the voice settings and use 1–450 characters."), 400
    if not speech_slot.acquire(blocking=False):
        return jsonify(error="Voice engine busy. Try again shortly."), 429
    try:
        options = dict(language=lang, voice=actor, speed=speed,
                       neural=f"{lang}:{actor}" in voice_paths())
        buf = io.BytesIO()
        with tempfile.TemporaryDirectory() as folder, wave.open(buf, "wb") as track:
            track.setparams((1, 2, RATE, 0, "NONE", ""))
            for _, pcm, _, _ in dialogue([dict(text=text)], options, folder, 20):
                track.writeframes(pcm.tobytes())
        buf.seek(0)
        return send_file(buf, mimetype="audio/wav", download_name="voice.wav")
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    finally:
        speech_slot.release()


def fal(path, payload=None):
    req = urllib.request.Request(QUEUE + path,
        data=json.dumps(payload).encode() if payload else None,
        headers={"Authorization": "Key " + os.environ["FAL_KEY"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as response:
        return json.load(response)


@creative.errorhandler(OSError)
@creative.errorhandler(ValueError)
def provider_error(exc):
    return jsonify(error="Provider unavailable. Check the request and account before retrying."), 502


@creative.post("/api/shot")
def shot():
    if not enabled():
        return jsonify(error="Wan is not connected."), 503
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or data.get("confirm") is not True:
        return jsonify(error="Confirm the external generation first."), 400
    prompt, image = data.get("prompt"), data.get("image", "")
    ratio = data.get("ratio")
    if (not isinstance(prompt, str) or not 1 <= len(prompt.strip()) <= 1800
            or ratio not in ("16:9", "9:16", "1:1") or not isinstance(image, str)
            or (image and not re.fullmatch(r"data:image/jpeg;base64,[A-Za-z0-9+/=]{4,2000000}", image))):
        return jsonify(error="Check the prompt, image and format."), 400
    payload = dict(prompt=prompt, aspect_ratio=ratio, resolution="580p", num_frames=81,
                   enable_output_safety_checker=True, enable_prompt_expansion=True)
    if image:
        payload["image_url"] = image
    mode = "image" if image else "text"
    result = fal(f"/v2.2-5b/{mode}-to-video", payload)
    return jsonify(id=result["request_id"]), 202


@creative.get("/api/shot/<uuid:job>")
def check(job):
    if not enabled():
        return jsonify(error="Wan is not connected."), 503
    path = f"/requests/{job}"
    state = fal(path + "/status")["status"]
    if state != "COMPLETED":
        return jsonify(state=state)
    url = fal(path)["video"]["url"]
    parts = urlsplit(url)
    if parts.scheme != "https" or not (parts.hostname == "fal.media" or (parts.hostname or "").endswith(".fal.media")):
        return jsonify(error="Unexpected media address."), 502
    return jsonify(state=state, url=url)
