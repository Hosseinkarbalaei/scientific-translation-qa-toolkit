"""Figures, themes, covers and colour preservation (synthetic data only)."""
import sys
import tempfile
import unittest
import zipfile
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from docx import Document
from docx.shared import RGBColor
from PIL import Image, ImageDraw

from stqa.apply import apply_job
from stqa.graphics import THEMES, cover_svg, extract_figures
from stqa.jobs import create_job
from stqa.segments import segment_docx


def line_art_png() -> bytes:
    image = Image.new("RGB", (200, 140), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle([30, 30, 170, 110], outline="black", width=4)
    draw.line([30, 110, 170, 30], fill="black", width=3)
    draw.ellipse([80, 45, 120, 95], outline="black", width=3)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def make_source(path: Path) -> None:
    doc = Document()
    doc.add_heading("Semiconductor chapter", level=1)
    paragraph = doc.add_paragraph()
    run = paragraph.add_run("The capacitance relation holds at 300 K.")
    run.font.color.rgb = RGBColor(0xC0, 0x39, 0x2B)
    run.bold = True
    doc.add_paragraph().add_run().add_picture(BytesIO(line_art_png()))
    doc.add_paragraph("Note: check the units.")
    doc.save(path)


class GraphicsTests(unittest.TestCase):
    def test_extract_and_vectorize_figures(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.docx"
            make_source(source)
            figures = extract_figures(source, Path(tmp) / "figs")
            self.assertEqual(1, len(figures))
            self.assertIsNotNone(figures[0]["svg_file"])
            svg = (Path(tmp) / "figs" / figures[0]["svg_file"]).read_text(encoding="utf-8")
            self.assertIn("<svg", svg)
            self.assertIn("<path", svg)

    def test_apply_theme_cover_vector_and_colour_preservation(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.docx"
            make_source(source)
            job = create_job(segment_docx(source))
            targets = {
                0: "فصل نیمه‌رسانا",
                1: "رابطهٔ ظرفیت $C = \\frac{\\epsilon A}{d}$ در دمای 300 کلوین برقرار است.",
                3: "نکته: واحدها را بررسی کنید.",
            }
            for index, text in targets.items():
                job["segments"][index]["target_text"] = text
                job["segments"][index]["status"] = "approved"
            out = Path(tmp) / "book.docx"
            report = apply_job(source, job, out, theme="ocean",
                               cover_title="افزاره‌های نیمه‌رسانا",
                               cover_author="حسین کربلایی",
                               cover_subject="فیزیک و کاربرد",
                               vectorize_figures=True)
            self.assertTrue(report["graphics"]["cover"])
            self.assertEqual(1, len(report["graphics"]["figures"]))
            self.assertGreater(report["graphics"]["theme_counts"]["equations"], 0)

            with zipfile.ZipFile(out) as archive:
                names = archive.namelist()
                xml = archive.read("word/document.xml").decode("utf-8")
            self.assertTrue(any(name.endswith(".svg") for name in names))
            self.assertIn("svgBlip", xml)
            self.assertIn("افزاره‌های نیمه‌رسانا", xml)
            self.assertIn(THEMES["ocean"]["heading"], xml)
            # Original figure is still present beside the vector copy.
            self.assertTrue(any(name.startswith("word/media/") and name.endswith(".png")
                                for name in names))
            cover = Path(report["graphics"]["cover_svg"])
            self.assertTrue(cover.exists())
            self.assertIn("افزاره‌های نیمه‌رسانا", cover.read_text(encoding="utf-8"))
            reopened = Document(out)
            self.assertGreater(len(reopened.paragraphs), 4)

    def test_cover_svg_escapes_text(self):
        svg = cover_svg("A <B> & C", "نویسنده", "موضوع", "sunset")
        self.assertIn("&lt;B&gt;", svg)
        self.assertIn(THEMES["sunset"]["heading"], svg)


if __name__ == "__main__":
    unittest.main()
