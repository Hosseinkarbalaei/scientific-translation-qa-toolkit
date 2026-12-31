"""Create original, entirely synthetic fixtures for the QA toolkit."""
from pathlib import Path
import argparse
import datetime
import zipfile
from io import BytesIO

from PIL import Image, ImageDraw
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement


def rtl(p, justify=True):
    p._p.get_or_add_pPr().append(OxmlElement("w:bidi"))
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if justify else WD_ALIGN_PARAGRAPH.LEFT


def synthetic_png():
    # Original block pattern, no external images or fonts.
    image = Image.new("RGB", (80, 50), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((5, 5, 75, 45), outline="black", fill=(204, 230, 255))
    draw.line((40, 5, 40, 45), fill=(25, 50, 127), width=1)
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def make_fixtures(destination):
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    png = synthetic_png()
    pdf = Canvas(str(destination / "source.pdf"), pagesize=(595, 842), invariant=1)
    pdf.setAuthor("STQA synthetic fixture")
    pdf.setTitle("Synthetic PN and MOS examples")
    pdf.setSubject("Original demonstration; no external source material")
    pdf.setFont("Helvetica-Bold", 15)
    pdf.drawString(60, 772, "Synthetic PN and MOS examples")
    pdf.setFont("Helvetica", 11)
    pdf.drawString(60, 732, "A hypothetical PN junction has a donor density of 1e16 cm^-3.")
    pdf.drawString(60, 692, "At 300 K, the illustrative MOS capacitance is 12 pF.")
    pdf.drawString(60, 652, "For the idealized plate model, C = epsilon A / d.")
    pdf.drawImage(ImageReader(BytesIO(png)), 60, 549, width=100, height=63)
    pdf.showPage()
    pdf.drawImage(ImageReader(BytesIO(png)), 60, 682, width=140, height=90)
    pdf.showPage()
    pdf.save()


    doc = Document()
    p = doc.add_paragraph("یک پیوند فرضی پی‌ان دارای چگالی دهنده 1e15 cm^-2 است.")
    rtl(p)
    # Intentionally wrong value, wrong unit, and wrong direction/alignment.
    doc.add_paragraph("در دمای ۳۲۰ کلوین، ظرفیت نمونه ماس ۱۲ نانوفاراد است.").alignment = WD_ALIGN_PARAGRAPH.LEFT
    p = doc.add_paragraph("در مدل ساده صفحات موازی، رابطه ظرفیت به‌صورت زیر است.")
    rtl(p)
    math = OxmlElement("m:oMath")
    r = OxmlElement("m:r")
    t = OxmlElement("m:t")
    t.text = "C=εA/d"
    r.append(t)
    math.append(r)
    p._p.append(math)
    p = doc.add_paragraph()
    p.add_run().add_picture(BytesIO(png))
    style = doc.styles.add_style("Fixture Persian Inherited", WD_STYLE_TYPE.PARAGRAPH)
    style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    style.element.get_or_add_pPr().append(OxmlElement("w:bidi"))
    table = doc.add_table(rows=1, cols=2)
    cell = table.cell(0, 0)
    p = cell.paragraphs[0]
    p.style = style
    p.add_run("سلول با جهت و تراز ارث‌بری‌شده")
    cell = table.cell(0, 1)
    p = cell.paragraphs[0]
    p.text = "سلول بدون جهت"
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    nested = cell.add_table(rows=1, cols=1)
    q = nested.cell(0, 0).paragraphs[0]
    q.text = "سلول تودرتو"
    rtl(q)
    doc.core_properties.author = "STQA synthetic fixture"
    doc.core_properties.title = "Synthetic Persian translation QA example"
    doc.core_properties.subject = "Original demo; intentional review flags"
    doc.core_properties.created = datetime.datetime(2000, 1, 1, tzinfo=datetime.timezone.utc)
    doc.core_properties.modified = datetime.datetime(2000, 1, 1, tzinfo=datetime.timezone.utc)
    def save_deterministic(document,filename):
        raw=BytesIO();document.save(raw);raw.seek(0)
        with zipfile.ZipFile(raw) as source, zipfile.ZipFile(destination / filename, "w", zipfile.ZIP_DEFLATED) as target:
            for name in sorted(source.namelist()):
                info = zipfile.ZipInfo(name, (2000, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                target.writestr(info, source.read(name))
    save_deterministic(doc,"translation.docx")
    source_word=Document()
    source_word.core_properties.author="STQA synthetic fixture"
    source_word.core_properties.title="Synthetic English Word source"
    source_word.core_properties.subject="Original demo"
    source_word.core_properties.created=datetime.datetime(2000,1,1,tzinfo=datetime.timezone.utc)
    source_word.core_properties.modified=datetime.datetime(2000,1,1,tzinfo=datetime.timezone.utc)
    source_word.add_heading("Synthetic PN and MOS examples",level=1)
    source_word.add_paragraph("A hypothetical PN junction has a donor density of 1e16 cm^-3.")
    source_word.add_paragraph("At 300 K, the illustrative MOS capacitance is 12 pF.")
    source_word.add_paragraph("For the idealized plate model, C = epsilon A / d.")
    source_word.add_paragraph().add_run().add_picture(BytesIO(png))
    save_deterministic(source_word,"source.docx")
    return destination / "source.pdf", destination / "translation.docx"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "fixtures")
    args = parser.parse_args()
    for path in make_fixtures(args.output):
        print(path)

