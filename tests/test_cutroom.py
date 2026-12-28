import array
import os
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

import app
import engine
from performance import RATE


class Cutroom(unittest.TestCase):
    def setUp(self):
        self.client = app.app.test_client()

    def test_routes(self):
        self.assertIn(b"Cutroom", self.client.get("/").data)
        self.assertIn(b"Fast draft", self.client.get("/characters").data)
        with patch.object(app, "TOKEN", "private"):
            for route in ("/", "/characters", "/static/desk.js"):
                self.assertEqual(self.client.get(route).status_code, 401)

    def test_voice(self):
        self.assertEqual(self.client.post("/api/voice", json={}).status_code, 400)
        with patch("creative.dialogue", return_value=[({}, array.array("h", [0]*RATE), 20, [])]):
            response = self.client.post("/api/voice", json=dict(text="Hello", language="English", voice="male"))
            self.assertTrue(response.data.startswith(b"RIFF"))

    def test_provider(self):
        payload = dict(prompt="Sunrise", ratio="9:16")
        with patch.dict(os.environ, FAL_KEY=""):
            self.assertEqual(self.client.post("/api/shot", json=payload).status_code, 503)
        job = str(uuid4())
        with patch("creative.enabled", return_value=True), patch("creative.fal") as fal:
            self.assertEqual(self.client.post("/api/shot", json=payload).status_code, 400)
            payload.update(confirm=True, image="https://example.com")
            self.assertEqual(self.client.post("/api/shot", json=payload).status_code, 400)
            fal.assert_not_called()
            payload.pop("image")
            fal.return_value = {"request_id":job}
            self.assertEqual(self.client.post("/api/shot", json=payload).json["id"], job)
            self.assertTrue(fal.call_args.args[0].endswith("/text-to-video"))
            payload.update(image="data:image/jpeg;base64,YWJj")
            self.assertEqual(self.client.post("/api/shot", json=payload).status_code, 202)
            self.assertTrue(fal.call_args.args[0].endswith("/image-to-video"))
            fal.side_effect = [{"status":"COMPLETED"}, {"video":{"url":"https://v3.fal.media/output.mp4"}}]
            self.assertIn("url", self.client.get("/api/shot/"+job).json)

    @unittest.skipUnless(os.getenv("TEST_EGL"), "Set TEST_EGL=1 for Mesa/FFmpeg render")
    def test_draft(self):
        options = dict(visual="3d", language="Hindi", ratio="9:16", voice="female",
                       speed=140, captions=True, music=False, style="storybook", preview=True, draft=True)
        pcm = array.array("h", [0]*(RATE//2))
        with tempfile.TemporaryDirectory() as tmp, patch("engine.dialogue", return_value=[
            (dict(text="Hi", theme="forest"), pcm, 6, [(0.1,"a")])
        ]):
            result = engine.render("Hi", options, tmp)
            self.assertEqual((result["resolution"], result["fps"]), ("180x320", 12))
