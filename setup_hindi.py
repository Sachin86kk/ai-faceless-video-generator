"""Install two optional Hindi Piper voices for local use, with phoneme durations."""

from hashlib import sha256
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import urllib.request

# rhasspy/piper-voices, Hindi medium. Review each MODEL_CARD before use.
SOURCES = {
    "priyamvada": (
        "aa63bcf2cd493b55a450f280e23cf77f03afc9af7015e6e5acd43b652f166c88",
        "5efc0ccf7529f3528996d46e0fac1f969f681d44a8e55bfa6236ff8841b5d52d",
    ),
    "pratham": (
        "169964b0871667f6793416d4b35e97357a68ba1ad01df8580c28048989ee7693",
        "b68edd2cd7950dd436314013b7cd12e9699e5a3f6fe5af5af94294cf6aa7b9fd",
    ),
}
DIRECTORY = Path(os.getenv("TOONFORGE_VOICES", "voices"))


def prepare(name, original, destination):
    import onnx

    model = onnx.load(original)
    # These two pinned VITS graphs compute the exact per-token frame counts
    # before expanding the alignment path. Publish that existing output to Piper.
    (duration,) = [n.output[0] for n in model.graph.node if n.op_type == "Ceil"]
    if not any(n.op_type == "CumSum" and n.input[0] == duration for n in model.graph.node):
        raise ValueError(f"Unexpected duration predictor in {name}")
    model.graph.output.append(
        onnx.helper.make_tensor_value_info(duration, onnx.TensorProto.FLOAT, [1, 1, None])
    )
    onnx.checker.check_model(model)
    onnx.save(model, destination)


def install(name):
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    base = f"https://huggingface.co/rhasspy/piper-voices/resolve/main/hi/hi_IN/{name}/medium/"
    with TemporaryDirectory(dir=DIRECTORY) as tmp:
        original = Path(tmp) / f"hi_IN-{name}-medium.onnx"
        config = original.with_suffix(".onnx.json")
        for path, digest in zip((original, config), SOURCES[name]):
            print(f"Fetching {path.name}", flush=True)
            with urllib.request.urlopen(base + path.name, timeout=180) as r, path.open("wb") as f:
                shutil.copyfileobj(r, f)
            if sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError("Voice changed. Review the source and model card before installing.")
        prepared = Path(tmp) / f"{name}.onnx"
        prepare(name, original, prepared)
        config.replace(DIRECTORY / f"{name}.onnx.json")
        prepared.replace(DIRECTORY / prepared.name)


if __name__ == "__main__":
    print("Model cards list CC BY-NC-SA 4.0 training data. Review rights before commercial use.")
    for voice in SOURCES:
        install(voice)
