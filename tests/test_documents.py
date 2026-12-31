"""Native-document extraction and RTL audit regression tests."""
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from stqa.documents import read_pdf, read_docx
from make_fixtures import make_fixtures


class ExtractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.source, cls.target = make_fixtures(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_pdf_native_provenance_and_scan_warning(self):
        result = read_pdf(self.source)
        self.assertEqual("pdf", result["format"])
        self.assertEqual(2, result["metadata"]["page_count"])
        self.assertEqual(len(result["blocks"]), len(result["provenance"]))
        self.assertTrue(all(isinstance(x, str) for x in result["blocks"]))
        self.assertEqual([2], result["audit"]["scan_candidate_pages"])
        self.assertEqual(2, result["audit"]["image_occurrences"])
        self.assertTrue(any("1e16 cm^-3" in x for x in result["blocks"]))
        self.assertTrue(any("C = epsilon A / d" in x for x in result["blocks"]))
        self.assertTrue(any(w["code"] == "pdf_image_only_page" for w in result["warnings"]))
        for location in result["provenance"]:
            self.assertEqual(1, location["page"])
            self.assertEqual(4, len(location["bbox"]))
            x0, y0, x1, y1 = location["bbox"]
            self.assertLess(x0, x1)
            self.assertLess(y0, y1)

    def test_docx_body_tables_rtl_equations_and_images(self):
        result = read_docx(self.target)
        self.assertEqual("docx", result["format"])
        self.assertEqual(len(result["blocks"]), len(result["provenance"]))
        self.assertEqual(2, result["audit"]["table_count"])
        self.assertEqual(3, result["audit"]["unique_table_cells"])
        self.assertEqual(1, result["audit"]["omml_equation_count"])
        self.assertEqual(1, result["audit"]["image_occurrences"])
        self.assertTrue(any("1e15 cm^-2" in text for text in result["blocks"]))
        self.assertTrue(any("نانوفاراد" in text for text in result["blocks"]))
        p = next(x for x in result["audit"]["paragraphs"] if x["location"] == "body/paragraph[2]")
        self.assertIsNot(p["rtl"], True)
        self.assertEqual("left", p["alignment"])
        style_p = next(x for x in result["audit"]["paragraphs"]
                       if x["location"] == "body/table[1]/row[1]/cell[1]/paragraph[1]")
        self.assertIs(style_p["rtl"], True)
        self.assertEqual("both", style_p["alignment"])
        self.assertTrue(style_p["rtl_source"].startswith("style:"))
        table_bad = "body/table[1]/row[1]/cell[2]/paragraph[1]"
        self.assertTrue(any(i["location"] == table_bad and i["code"] == "docx_not_justified"
                            for i in result["audit"]["issues"]))
        self.assertTrue(any(i["location"] == table_bad and i["code"] == "docx_rtl_not_declared"
                            for i in result["audit"]["issues"]))
        self.assertTrue(any("/cell[2]/table[1]/row[1]/cell[1]/paragraph[1]" in p["location"]
                            for p in result["provenance"]))

    def test_archive_guard(self):
        invalid = Path(self.tmp.name) / "not-a-document.docx"
        with zipfile.ZipFile(invalid, "w") as z:
            z.writestr("other.txt", "hello")
        with self.assertRaisesRegex(ValueError, "main document"):
            read_docx(invalid)

    def test_inputs_not_modified(self):
        before = self.target.read_bytes(), self.source.read_bytes()
        read_docx(self.target)
        read_pdf(self.source)
        self.assertEqual(before, (self.target.read_bytes(), self.source.read_bytes()))


if __name__ == "__main__":
    unittest.main()

