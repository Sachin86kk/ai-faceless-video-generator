import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from engine import split_script, theme, frame, render

class EngineTest(unittest.TestCase):
    def test_split(self):
        self.assertEqual(split_script("एक कहानी। फिर क्या हुआ?"),["एक कहानी।","फिर क्या हुआ?"])
        self.assertEqual(len(split_script("word "*45)),3)
    def test_long_dialogue_preserved(self):
        script = ' '.join('उसने कहा, "नमस्ते।"' for _ in range(30))
        scenes = split_script(script)
        self.assertLessEqual(len(scenes),18)
        self.assertEqual(" ".join(scenes),script)
        self.assertTrue(all(s.strip() not in ('"', "'") for s in scenes))
    def test_visemes(self):
        from engine import viseme_at
        events=[[0.1,"m"],[0.3,"a"],[0.6,"u"]]
        self.assertEqual(viseme_at(events,0.2),"closed")
        self.assertEqual(viseme_at(events,0.4),"open")
        self.assertEqual(viseme_at(events,0.7),"round")
    def test_themes(self):
        self.assertEqual(theme("A forest"),"forest")
        self.assertEqual(theme("सुंदर नदी"),"ocean")
    def test_motion(self):
        scene={"text":"Hello","theme":"village"}
        self.assertNotEqual(frame(360,640,scene,0,0,"storybook",True,0,1).tobytes(),
                            frame(360,640,scene,1,.2,"storybook",True,0,1).tobytes())
    @unittest.skipUnless(os.getenv("RUN_RENDER_TEST")=="1" and shutil.which("ffmpeg") and shutil.which("espeak-ng"),"opt-in render test")
    def test_video_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            result=render("Hello from the forest.",{"language":"English","ratio":"16:9","style":"storybook","voice":"female","speed":155,"captions":True,"music":True},tmp)
            self.assertGreater(result["duration"],0)
            probe=subprocess.check_output(["ffprobe","-v","error","-show_entries","stream=codec_type","-of","csv=p=0",str(Path(tmp)/"video.mp4")]).decode()
            self.assertIn("video",probe)
            self.assertIn("audio",probe)

if __name__=="__main__": unittest.main()
