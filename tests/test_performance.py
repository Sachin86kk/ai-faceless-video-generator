"""Regression checks for casting, performance timing, and final exports."""

import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image

import app
import engine
import providers
from animals import ANIMALS, CATALOG
from make_cast import COLUMNS, SIZE
from performance import RATE, dialogue, fit_recording, movement, viseme

OPTIONS = dict(
    visual="3d",
    language="Hindi",
    ratio="9:16",
    voice="female",
    speed=140,
    captions=True,
    music=False,
    style="storybook",
)


def tone(seconds=1.0):
    return (np.sin(np.arange(int(RATE * seconds)) * 440 * 2 * np.pi / RATE) * 2150).astype("<i2")


class PerformanceTest(unittest.TestCase):
    def test_consonants_and_round_vowels(self):
        for symbol in ("m", "p", "b", "bʰ", "$", ""):
            self.assertEqual(viseme(symbol), "closed")
        self.assertEqual(viseme("ˈuː"), "round")
        self.assertEqual(viseme("ɛ̃"), "wide")
        self.assertEqual(viseme("ʃ"), "teeth")

    def test_speech_and_silence(self):
        x = tone()
        x[-8000:] = 0
        poses = movement(x, [(0, "m"), (0.2, "a"), (0.45, "u")], 30)
        self.assertEqual(poses.shape, (30, 6))
        self.assertEqual(poses[2, 0], 0)
        self.assertGreater(poses[10, 0], 0.8)
        self.assertGreater(poses[16, 2], 0.9)
        np.testing.assert_allclose(poses[-1], [0, 0.82, 0, 0, 0, 0])

    def test_lip_offset(self):
        p = tone()
        p[:8000] = 0

        def start(ms):
            return np.flatnonzero(movement(p, [], 30, ms)[:, 0])[0]

        self.assertEqual(start(100) - start(0), 3)
        self.assertEqual(start(0) - start(-100), 3)

    def test_recording_preserves_samples(self):
        audio = np.r_[tone(0.47), np.zeros(4015, dtype="<i2"), tone(0.63)]
        refs = [(audio[:13000], [(0.1, "a")]), (audio[13000:], [(0.1, "i")])]
        parts = list(fit_recording(refs, audio.tobytes(), 30))
        np.testing.assert_equal(np.concatenate([p for p, _ in parts]), audio)
        self.assertEqual(len(parts[0][0]) % 800, 0)
        self.assertLess(abs(len(parts[0][0]) - 13000), 2300)
        with patch("performance.reference", side_effect=refs):
            track = list(
                dialogue([{"text": "a"}, {"text": "i"}], dict(OPTIONS, _recording=audio.tobytes()), ".", 30)
            )
        mixed = np.concatenate([np.asarray(p) for _, p, _, _ in track])
        np.testing.assert_equal(mixed[: len(audio)], audio)
        self.assertLess(len(mixed) - len(audio), 800)
        self.assertEqual(len(mixed), sum(n for _, _, n, _ in track) * 800)
        self.assertFalse(mixed[len(audio) :].any())

    def test_no_voice(self):
        with self.assertRaisesRegex(ValueError, "audible"):
            list(fit_recording([(tone(), [])], bytes(RATE * 2), 30))
        with self.assertRaisesRegex(ValueError, "matches"):
            list(fit_recording([(tone(), [])], tone(5).tobytes(), 30))

    def test_per_scene_voice(self):
        with patch("providers.narrate", return_value=(tone(), [])) as speak:
            list(
                dialogue([{"text": "a"}, {"text": "b", "voice": "male"}], dict(OPTIONS, neural=True), ".", 30)
            )
        self.assertEqual([c.args[1]["voice"] for c in speak.call_args_list], ["female", "male"])

    def test_atlas(self):
        self.assertGreaterEqual(len(ANIMALS), 126)
        self.assertEqual(len(ANIMALS), sum(bool(row and row[0] != "[") for row in CATALOG.splitlines()))
        with Image.open(Path(__file__).resolve().parents[1] / "static" / "animals.webp") as sheet:
            self.assertEqual(sheet.size, (COLUMNS * SIZE, ((len(ANIMALS) + COLUMNS - 1) // COLUMNS) * SIZE))
        self.assertTrue({"tiger", "rabbit", "elephant", "panda", "lion", "buffalo"} <= set(ANIMALS))


class EndpointTest(unittest.TestCase):
    def setUp(self):
        self.client = app.app.test_client()
        for p in (
            patch.object(app, "TOKEN", ""),
            patch.object(app, "JOBS", {}),
            patch("app.shutil.which", return_value="yes"),
        ):
            p.start()
            self.addCleanup(p.stop)
        stub = patch.object(app.EXEC, "submit")
        self.submit = stub.start()
        self.addCleanup(stub.stop)

    def test_old_clients(self):
        response = self.client.post("/api/jobs", json={"script": "Hello"})
        self.assertEqual(response.status_code, 202)
        self.assertEqual(self.submit.call_args.args[-1]["visual"], "cpu")

    def test_small_host_defaults_to_preview(self):
        with patch.object(app, "SMALL_HOST", True):
            self.client.post("/api/jobs", json={"script": "Hello", "visual": "3d"})
            self.assertTrue(self.submit.call_args.args[-1]["preview"])
            self.client.post("/api/jobs", json={"script": "Hello", "visual": "3d", "preview": False})
            self.assertFalse(self.submit.call_args.args[-1]["preview"])
            r = self.client.post("/api/jobs", json={"script": "Hello", "preview": "false"})
            self.assertEqual(r.status_code, 400)

    def test_cast_validation(self):
        scene = dict(
            text="Hey!",
            theme="forest",
            character="tiger",
            companion="panda",
            shot="pair",
            voice="male",
            cueMs=20,
        )
        for bad in (
            dict(character="../bad"),
            dict(companion="unknown"),
            dict(shot=1),
            dict(cueMs=-1),
            dict(voice=[]),
        ):
            r = self.client.post("/api/jobs", json=dict(OPTIONS, script="hi", scenes=[dict(scene, **bad)]))
            self.assertEqual(r.status_code, 400)
        for delta in (True, 251, -251):
            self.assertEqual(
                self.client.post("/api/jobs", json=dict(OPTIONS, script="hi", syncMs=delta)).status_code, 400
            )
        self.submit.assert_not_called()
        r = self.client.post("/api/jobs", json=dict(OPTIONS, script="hi", scenes=[scene]))
        self.assertEqual(r.status_code, 202)
        self.assertEqual(self.submit.call_args.args[-1]["scenes"][0]["companion"], "panda")

    def test_pcm_restrictions_and_privacy(self):
        def post(pcm, header=True, **extra):
            return self.client.post(
                "/api/jobs",
                data={
                    "options": json.dumps({**OPTIONS, "script": "Hey", **extra}),
                    "pcm": (io.BytesIO(pcm), "voice.pcm"),
                },
                headers={"X-ToonForge": "recording"} if header else {},
            )

        voice = tone().tobytes()
        self.assertEqual(post(voice, False).status_code, 415)
        for r in (
            post(voice[:-1]),
            post(voice[:90]),
            post(voice, visual="cpu"),
            post(voice, ai=True),
            post(voice, neural=True),
        ):
            self.assertEqual(r.status_code, 400)
        r = post(voice)
        self.assertEqual(r.status_code, 202)
        self.assertEqual(self.submit.call_args.args[-1]["_recording"], voice)
        self.assertNotIn("_recording", self.client.get("/api/jobs/" + r.json["id"]).get_data(as_text=True))


@unittest.skipUnless(os.getenv("RUN_RENDER_TEST") == "1", "opt-in Mesa/FFmpeg integration")
class RenderTest(unittest.TestCase):
    def test_all_rigs_speak(self):
        from stage import Stage

        for _ in range(2):
            studio = Stage(144, 192)
            studio.close()
        studio = Stage(180, 240)
        self.addCleanup(studio.close)
        for kind in [*ANIMALS, "guide", "explorer", "robot"]:
            with self.subTest(kind=kind):

                def draw(jaw):
                    frame = studio.draw(
                        dict(text="Hi", theme="forest", shot="close"),
                        "storybook",
                        0.2,
                        0.2,
                        [jaw, 1, 0, 0.4, 0.5, 0.4],
                        "robot" if kind == "robot" else "hero",
                        kind,
                        0,
                    )
                    return np.array(frame)

                self.assertGreater(np.count_nonzero(draw(0.95) != draw(0.05)), 10)

    def test_encoding(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Small frames for CI. Full-size encoding uses the same FFmpeg path.
            with patch.dict(engine.RATIOS, {"9:16": (180, 320, 180, 320)}):
                result = engine.render("Hi", dict(OPTIONS, language="English", character="peacock"), tmp)
            self.assertEqual(result["fps"], 30)
            self.assertFalse((Path(tmp) / "narration.wav").exists())
            data = json.loads(
                subprocess.check_output(
                    ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(Path(tmp) / "video.mp4")]
                )
            )
            streams = {s["codec_type"]: s for s in data["streams"]}
            self.assertEqual(streams["video"]["avg_frame_rate"], "30/1")
            self.assertLess(
                abs(float(streams["audio"]["duration"]) - float(streams["video"]["duration"])), 1 / 30
            )

    def test_small_host_preview(self):
        if "Hindi:female" not in providers.voice_paths():
            self.skipTest("Run setup_hindi.py to check neural preview")
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, TOONFORGE_SMALL_HOST="1"):
            result = engine.render("नमस्ते।", dict(OPTIONS, character="tiger", preview=True, neural=True), tmp)
            self.assertEqual((result["resolution"], result["fps"]), ("360x640", 20))
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), ["ffmpeg.log", "video.mp4"])

    def test_hindi_conversation(self):
        if not {"Hindi:male", "Hindi:female"} <= set(providers.voice_paths()):
            self.skipTest("Run setup_hindi.py to check Hindi models")
        scenes = [
            dict(text="नमस्ते।", character="lion", companion="rabbit", voice="male", theme="forest"),
            dict(text="नमस्ते।", character="rabbit", companion="lion", voice="female", theme="forest"),
        ]
        with tempfile.TemporaryDirectory() as tmp, patch.dict(engine.RATIOS, {"9:16": (180, 320, 180, 320)}):
            for line in scenes:
                samples, events = providers.narrate(line["text"], dict(OPTIONS, voice=line["voice"]))
                self.assertGreater(len(events), 3)
                self.assertLessEqual(events[-1][0], len(samples) / RATE + 0.01)
            result = engine.render("", dict(OPTIONS, neural=True, scenes=scenes), tmp)
            self.assertGreater(result["duration"], 1)


if __name__ == "__main__":
    unittest.main()
