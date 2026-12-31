"""Generate an original synthetic circuit schematic (no external assets)."""
from pathlib import Path
from PIL import Image, ImageDraw

def generate(output: str | Path) -> Path:
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    im = Image.new("RGB", (640, 360), "white")
    d = ImageDraw.Draw(im)
    # A simple source–resistor–capacitor loop, with a test point.
    def wire(*points):
        d.line(points, fill="black", width=5, joint="curve")
    wire((114,180),(114,83),(200,83))
    d.line([(200,83),(212,63),(230,103),(248,63),(266,103),(284,63),
            (302,103),(320,83)], fill="black", width=5, joint="curve")
    wire((320,83),(505,83),(505,165))
    wire((472,165),(538,165))
    wire((472,186),(538,186))
    wire((505,186),(505,280),(114,280),(114,235))
    d.ellipse((86,180,142,236),outline="black",width=5)
    wire((104,197),(124,197)); wire((114,188),(114,206))
    wire((105,220),(123,220))
    d.ellipse((394,77,406,89),fill="black")
    wire((400,83),(400,42))
    d.ellipse((390,22,410,42),outline="black",width=4)
    # Avoid external fonts: small built-in labels and deliberate small gaps.
    for text, pos in [("R", (250,35)), ("C", (543,167)), ("V", (47,201)), ("T", (420,24))]:
        d.text(pos,text,fill="black")
    im.save(output)
    return output

if __name__ == "__main__":
    generate(Path(__file__).with_name("line_art.png"))
