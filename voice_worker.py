"""Synthesize one line in isolation on memory-limited hosts."""

import json
from pathlib import Path
import sys

from providers import narrate

if __name__ == "__main__":
    folder = Path(sys.argv[1])
    request = json.load(sys.stdin)
    pcm, events = narrate(request.pop("text"), request)
    pcm.astype("<i2", copy=False).tofile(folder / "line.pcm")
    (folder / "cues.json").write_text(json.dumps(events))
