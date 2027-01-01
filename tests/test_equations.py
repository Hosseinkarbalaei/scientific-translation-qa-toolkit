"""Word OMML equations and Persian digits (synthetic data only)."""
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from docx import Document
from lxml import etree

from stqa.apply import apply_job
from stqa.equations import build_equation, persian_digits, split_math
from stqa.jobs import create_job
from stqa.segments import segment_docx

M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"


def xml_of(element) -> str:
    return etree.tostring(element, encoding="unicode")


class EquationUnitTests(unittest.TestCase):
    def test_fraction_power_subscript_root_and_greek(self):
        cases = [
            (r"C = \frac{\epsilon A}{d}", ["f", "num", "den", "ε"]),
            ("C = εA/d", ["f", "ε"]),
            (r"I = I_s(\exp(V/(nV_T)) - 1)", ["sSub", "f", "exp", "۱"]),
            (r"f_0 = 1/(2\pi\sqrt{LC})", ["sSub", "rad", "π"]),
            ("f0 = 1/(2π√(LC))", ["rad", "π"]),
            ("x^2 + y^{10}", ["sSup", "۲", "۱۰"]),
            ("R = 4.7 kΩ, μ = 1400 cm^2/(V s)", ["Ω", "μ", "۴٫۷", "sSup"]),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                rendered = xml_of(build_equation(source))
                for marker in expected:
                    self.assertIn(marker, rendered)

    def test_scientific_notation_and_latin_digit_option(self):
        rendered = xml_of(build_equation("1e16 cm^-3"))
        self.assertIn("۱۰", rendered)
        self.assertIn("۱۶", rendered)
        self.assertIn("−", rendered)
        self.assertIn("۳", rendered)
        latin = xml_of(build_equation("x = 12.5", digits="en"))
        self.assertIn("12.5", latin)
        self.assertNotIn("۱۲", latin)

    def test_display_equation(self):
        rendered = xml_of(build_equation("E = mc^2", display=True))
        self.assertIn("oMathPara", rendered)
        self.assertIn("oMath", rendered)

    def test_split_math_contract(self):
        chunks = split_math("ظرفیت $C = εA/d$ است و چگالی 1e16 cm^-3 می‌باشد.")
        kinds = [kind for kind, _ in chunks]
        self.assertEqual(["text", "math", "text", "math", "text"], kinds)
        plain = split_math("این یک جملهٔ فارسی معمولی است و فرمولی ندارد.")
        self.assertEqual([("text", "این یک جملهٔ فارسی معمولی است و فرمولی ندارد.")], plain)
        self.assertEqual("دمای ۳۰۰ کلوین و ۱٬۲۵۰٫۵", persian_digits("دمای 300 کلوین و 1,250.5"))


class EquationApplyTests(unittest.TestCase):
    def test_apply_builds_omml_persian_digits_and_survives_bad_formula(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.docx"
            doc = Document()
            doc.add_paragraph("Capacitance and diode current at 300 K.")
            doc.add_paragraph("Resonance and density.")
            doc.add_paragraph("A broken formula example.")
            doc.save(source)

            job = create_job(segment_docx(source))
            job["segments"][0]["target_text"] = (
                "در دمای 300 کلوین ظرفیت $C = \\frac{\\epsilon A}{d}$ و جریان "
                "$I = I_s(\\exp(V/(nV_T)) - 1)$ است."
            )
            job["segments"][1]["target_text"] = "فرکانس f0 = 1/(2π√(LC)) و چگالی 1e16 cm^-3 است."
            job["segments"][2]["target_text"] = "فرمول ناقص $C = \\frac{\\epsilon$ نباید سند را خراب کند."
            for segment in job["segments"]:
                segment["status"] = "approved"

            out = Path(tmp) / "translated.docx"
            report = apply_job(source, job, out)
            self.assertEqual(4, report["summary"]["equations_created"])
            self.assertEqual(1, report["summary"]["equation_warning_count"])

            with zipfile.ZipFile(out) as archive:
                document_xml = archive.read("word/document.xml").decode("utf-8")
            self.assertEqual(4, document_xml.count("<m:oMath>"))
            self.assertIn("<m:f>", document_xml)
            self.assertIn("<m:sSub>", document_xml)
            self.assertIn("<m:rad>", document_xml)
            self.assertIn("۳۰۰", document_xml)  # Persian prose digits
            self.assertIn("ε", document_xml)
            self.assertIn("π", document_xml)
            self.assertNotIn("300", document_xml)

            reopened = Document(out)
            self.assertEqual(3, len(reopened.paragraphs))
            self.assertIn("نباید سند را خراب کند", reopened.paragraphs[2].text)


if __name__ == "__main__":
    unittest.main()
