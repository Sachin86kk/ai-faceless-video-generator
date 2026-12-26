"""Optional self-hosted neural speech and ComfyUI video adapters."""

import subprocess
import os, json, time, urllib.request, urllib.parse
from pathlib import Path

from functools import lru_cache


def voice_paths():
    root = Path(os.getenv("TOONFORGE_VOICES", "voices"))
    models = {"Hindi:female": root / "priyamvada.onnx", "Hindi:male": root / "pratham.onnx"}
    try:
        override = json.loads(os.getenv("PIPER_MODELS", "{}"))
        if isinstance(override, dict):
            models.update({key: Path(path) for key, path in override.items() if isinstance(path, str)})
    except ValueError:
        pass
    from importlib.util import find_spec

    if not find_spec("piper"):
        return {}
    return {k: v for k, v in models.items() if v.is_file() and Path(str(v) + ".json").is_file()}


def neural_available():
    return bool(voice_paths())


@lru_cache(maxsize=2)
def load_voice(path):
    from piper import PiperVoice

    if os.getenv("TOONFORGE_SMALL_HOST") == "1":
        import onnxruntime as ort
        from piper.config import PiperConfig

        settings = ort.SessionOptions()
        settings.intra_op_num_threads = 1
        settings.inter_op_num_threads = 1
        settings.enable_cpu_mem_arena = False
        settings.enable_mem_pattern = False
        cfg = PiperConfig.from_dict(json.loads(Path(str(path) + ".json").read_text()))
        session = ort.InferenceSession(str(path), sess_options=settings, providers=["CPUExecutionProvider"])
        return PiperVoice(session=session, config=cfg)
    return PiperVoice.load(path)


def narrate(text, options):
    """Piper's duration output already reflects voice speed, pauses and punctuation."""
    import numpy as np
    from piper import SynthesisConfig
    from performance import resample

    path = voice_paths().get(options["language"] + ":" + options["voice"])
    if not path:
        raise ValueError("No neural model installed for this voice.")
    voice = load_voice(path)
    cfg = SynthesisConfig(length_scale=voice.config.length_scale * 145 / options["speed"])
    samples, events, position = [], [], 0
    for chunk in voice.synthesize(text, cfg, include_alignments=True):
        ticks = position
        for token in chunk.phoneme_alignments or []:
            events.append([ticks / chunk.sample_rate, token.phoneme])
            ticks += int(token.num_samples)
        samples.append(chunk.audio_int16_array)
        position += len(samples[-1])
    if not samples:
        raise ValueError("Piper returned no speech.")
    return resample(np.concatenate(samples), voice.config.sample_rate), events


def gpu_available():
    return bool(os.getenv("COMFY_URL") and os.getenv("COMFY_WORKFLOW") and os.getenv("COMFY_VIDEO_NODE"))


def request(path, data=None, timeout=30):
    headers = {"Content-Type": "application/json"}
    if os.getenv("COMFY_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["COMFY_TOKEN"]
    return urllib.request.urlopen(
        urllib.request.Request(
            os.environ["COMFY_URL"].rstrip("/") + path,
            data=json.dumps(data).encode() if data is not None else None,
            headers=headers,
        ),
        timeout=timeout,
    )


def substitute(value, mapping):
    if isinstance(value, dict):
        return {k: substitute(v, mapping) for k, v in value.items()}
    if isinstance(value, list):
        return [substitute(v, mapping) for v in value]
    if isinstance(value, str):
        if value in mapping:
            return mapping[value]
        for key, item in mapping.items():
            value = value.replace(key, str(item))
    return value


def generate_clip(scene, options, path):
    template = json.loads(Path(os.environ["COMFY_WORKFLOW"]).read_text())
    prompt = (
        "Original cartoon animation, consistent young explorer with short dark hair, orange shirt and blue trousers. Style: "
        + options["style"]
        + ". Setting: "
        + scene["theme"]
        + ". Illustrate: "
        + scene["text"]
    )
    graph = substitute(template, {"__PROMPT__": prompt, "__SEED__": 123456})
    with request("/prompt", {"prompt": graph}) as response:
        pid = json.loads(response.read(1000000))["prompt_id"]
    deadline = time.monotonic() + 600
    while time.monotonic() < deadline:
        with request("/history/" + urllib.parse.quote(pid, safe="")) as response:
            job = json.loads(response.read(2000000)).get(pid)
        if job:
            node = job.get("outputs", {}).get(os.environ["COMFY_VIDEO_NODE"], {})
            for item in node.get("gifs", []) + node.get("videos", []) + node.get("images", []):
                if Path(item.get("filename", "")).suffix.lower() not in (".mp4", ".webm", ".mov", ".gif"):
                    continue
                query = urllib.parse.urlencode(
                    {k: item.get(k, "") for k in ("filename", "subfolder", "type")}
                )
                with request("/view?" + query, timeout=90) as response, open(path, "wb") as out:
                    total = 0
                    while True:
                        chunk = response.read(65536)
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > 100 * 1024 * 1024:
                            raise ValueError("GPU clip exceeds 100 MB.")
                        out.write(chunk)
                return
            raise ValueError("GPU workflow has no supported video output.")
        time.sleep(3)
    raise ValueError("GPU video generation timed out.")


def clip_frames(path, w, h, fps, count):
    proc = subprocess.Popen(
        [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-stream_loop",
            "-1",
            "-i",
            str(path),
            "-vf",
            f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps}",
            "-frames:v",
            str(count),
            "-threads",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "pipe:1",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(count):
            raw = proc.stdout.read(w * h * 3)
            if len(raw) != w * h * 3:
                raise ValueError("GPU video decode failed.")
            yield raw
    finally:
        proc.stdout.close()
        if proc.poll() is None:
            proc.kill()
        proc.wait()
