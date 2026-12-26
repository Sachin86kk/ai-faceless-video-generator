"""Build the WebP contact atlas for the cast picker with the real character rigs."""

from pathlib import Path
from PIL import Image
from animals import ANIMALS
from stage import Stage

SIZE = 320
COLUMNS = 12


def make():
    stage = Stage(SIZE, SIZE)
    rows = (len(ANIMALS) + COLUMNS - 1) // COLUMNS
    sheet = Image.new("RGB", (SIZE * COLUMNS, SIZE * rows))
    try:
        for i, (kind, animal) in enumerate(ANIMALS.items()):
            theme = {
                "Farm": "village",
                "Water": "ocean",
                "Safari": "meadow",
                "Jungle": "forest",
                "Woodland": "mountain",
            }.get(animal.group, "forest")
            frame = stage.draw(
                {"theme": theme, "text": "Hello!", "shot": "close", "action": "talk"},
                "storybook",
                0.545,
                0.545,
                (0.52, 1.0, 0.02, 0.42, 0.53, 0.4),
                "hero",
                kind,
                0,
            )
            sheet.paste(frame, (SIZE * (i % COLUMNS), SIZE * (i // COLUMNS)))
    finally:
        stage.close()
    sheet.save(Path(__file__).with_name("static") / "animals.webp", quality=84, method=5)


if __name__ == "__main__":
    make()
