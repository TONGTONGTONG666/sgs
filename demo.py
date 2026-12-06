"""Generate an original star chart and recover its approved portrait crop."""
import argparse
import random
from pathlib import Path

from PIL import Image, ImageDraw

from registration import locate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("demo-output"))
    folder = parser.parse_args().out
    folder.mkdir(parents=True, exist_ok=True)
    rng = random.Random(35)
    sky = Image.new("RGB", (1280, 720), "#12222d")
    draw = ImageDraw.Draw(sky)
    for number in range(700):
        left, top = rng.randrange(1280), rng.randrange(720)
        radius = rng.randint(2, 7)
        ink = rng.choice(["#f1d99f", "#729995", "#96b3c4"])
        draw.ellipse((left-radius, top-radius, left+radius, top+radius), outline=ink, width=2)
        if number % 5 == 0:
            draw.line((left, top, left+radius*3, top-radius), fill=ink, width=2)
    expected = (512, 40, 971, 685)
    reference = sky.crop(expected)
    trim = ImageDraw.Draw(reference)
    trim.rectangle((0, 560, 458, 644), fill="#7b443c")
    trim.text((20, 590), "ATLAS / FIELD PLATE 035", fill="#fbefce")
    box = locate(sky, reference)
    if box is None or max(abs(a-b) for a, b in zip(box, expected)) > 3:
        raise RuntimeError(f"Unexpected crop: {box}")
    sky.save(folder / "source.png")
    reference.save(folder / "reference.png")
    sky.crop(box).save(folder / "result.png")
    print(f"{folder}: {box}")


if __name__ == "__main__":
    main()
