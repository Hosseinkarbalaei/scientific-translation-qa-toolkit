"""Advanced OMML structures, numbering and Persian typography."""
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
from stqa.equations import EquationError, build_equation, persian_typography
from stqa.jobs import create_job
from stqa.segments import segment_docx


def xml_of(element) -> str:
    return etree.tostring(element, encoding="unicode")


class AdvancedEquationTests(unittest.TestCase):
    def test_nary_limits_and_limit(self):
        integral = xml_of(build_equation(r"\int_{0}^{\infty} e^{-x} dx"))
        self.assertIn("nary", integral)
        self.assertIn("∫", integral)
        self.assertIn("∞", integral)
        total = xml_of(build_equation(r"\sum_{k=1}^{n} k^2"))
        self.assertIn("∑", total)
        self.assertIn("sSup", total)
        limit = xml_of(build_equation(r"\lim_{x \to 0} \frac{\sin x}{x}"))
        self.assertIn("limLow", limit)
        self.assertIn("→", limit)
        self.assertIn("sin", limit)

    def test_matrix_vector_absolute_degree_percent_brackets(self):
        matrix = xml_of(build_equation(r"\matrix{a & b; c & d}"))
        self.assertIn("<m:m>", matrix)
        self.assertEqual(2, matrix.count("<m:mr>"))
        vector = xml_of(build_equation(r"\vec{E} + \hat{n}"))
        self.assertIn("acc", vector)
        absolute = xml_of(build_equation("|x - y| + [a + b]"))
        self.assertIn("|", absolute)
        self.assertIn("[", absolute)
        marks = xml_of(build_equation("theta = 45° , eta = 92%"))
        self.assertIn("۴۵", marks)
        self.assertIn("°", marks)
        self.assertIn("٪", marks)

    def test_functions_units_and_si_prefixes(self):
        for source in [r"\ln(x)", r"\log_{10}(x)", r"\tan(\theta)",
                       "f = 2.4 GHz", "L = 10 uH", "t = 5 ns", "E = 1.12 eV"]:
            with self.subTest(source=source):
                self.assertIn("oMath", xml_of(build_equation(source)))

    def test_malformed_formulas_raise_clear_errors(self):
        for source in [r"\frac{1}", r"\unknown{x}", "(x + y", "x +", r"\matrix{a & b"]:
            with self.subTest(source=source):
                with self.assertRaises(EquationError):
                    build_equation(source)

    def test_persian_typography(self):
        self.assertEqual("این کار می‌شود و کتاب‌ها آماده‌اند.",
                         persian_typography("این کار می شود و کتاب ها آماده‌اند."))
        self.assertIn("300 کلوین", persian_typography("دمای300کلوین"))


class NumberingApplyTests(unittest.TestCase):
    def test_display_numbering_labels_refs_and_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.docx"
            doc = Document()
            doc.add_paragraph("First relation.")
            doc.add_paragraph("Second relation.")
            doc.add_paragraph("As shown earlier.")
            doc.save(source)
            job = create_job(segment_docx(source))
            job["segments"][0]["target_text"] = r"رابطهٔ نخست: $$C = \frac{\epsilon A}{d}$$ {#eq:cap}"
            job["segments"][1]["target_text"] = r"رابطهٔ دوم: $$f_0 = \frac{1}{2\pi\sqrt{LC}}$$ {#eq:res}"
            job["segments"][2]["target_text"] = r"همان‌طور که در رابطهٔ \eqref{cap} و \eqref{res} دیدیم، و \eqref{missing}."
            for segment in job["segments"]:
                segment["status"] = "approved"
            out = Path(tmp) / "out.docx"
            report = apply_job(source, job, out)
            self.assertEqual({"cap": 1, "res": 2}, report["equation_labels"])
            self.assertEqual(2, report["summary"]["equations_created"])
            self.assertEqual(1, report["summary"]["equation_warning_count"])
            self.assertEqual(["converted", "converted"],
                             [e["status"] for e in report["equations"]])
            with zipfile.ZipFile(out) as archive:
                xml = archive.read("word/document.xml").decode("utf-8")
            self.assertEqual(2, xml.count("<m:oMathPara>"))
            self.assertIn("(۱)", xml)
            self.assertIn("(۲)", xml)
            self.assertNotIn("eqref", xml)
            self.assertNotIn("{#eq:", xml)


if __name__ == "__main__":
    unittest.main()
