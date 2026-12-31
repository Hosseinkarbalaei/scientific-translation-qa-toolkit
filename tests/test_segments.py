"""DOCX segmentation and protected-node inventory tests (synthetic data only)."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

from stqa.cli import main
from stqa.segments import segment_docx


def make_synthetic_docx(path: Path) -> None:
    doc = Document()
    paragraph = doc.add_paragraph()
    paragraph.add_run("The donor density is ")
    paragraph.add_run("1e16 cm^-3")
    paragraph.add_run(" in this synthetic example.")

    equation_paragraph = doc.add_paragraph("Capacitance relation: ")
    math = OxmlElement("m:oMath")
    math_run = OxmlElement("m:r")
    math_text = OxmlElement("m:t")
    math_text.text = "C=epsilon*A/d"
    math_run.append(math_text)
    math.append(math_run)
    equation_paragraph._p.append(math)

    table = doc.add_table(rows=1, cols=1)
    table.rows[0].cells[0].paragraphs[0].add_run("Synthetic table cell")
    doc.save(path)


class SegmentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.source = Path(self.tmp.name) / "synthetic.docx"
        make_synthetic_docx(self.source)

    def tearDown(self):
        self.tmp.cleanup()

    def test_segments_runs_and_protected_equation(self):
        before = self.source.read_bytes()
        result = segment_docx(self.source)

        self.assertEqual("1.0", result["schema_version"])
        self.assertEqual(hashlib.sha256(before).hexdigest(), result["source"]["sha256"])
        self.assertEqual(before, self.source.read_bytes())

        first = result["segments"][0]
        self.assertEqual("segment:body/paragraph[1]", first["id"])
        self.assertEqual(
            ["body/paragraph[1]/run[1]", "body/paragraph[1]/run[2]", "body/paragraph[1]/run[3]"],
            [run["id"] for run in first["runs"]],
        )
        self.assertIn("1e16 cm^-3", first["text"])

        equation = result["segments"][1]
        self.assertEqual(1, len(equation["protected_ids"]))
        self.assertIn("{{protected:body/paragraph[2]/protected[1]}}", equation["placeholder_text"])
        inventory = result["protected_inventory"]
        self.assertEqual(["equation"], [item["kind"] for item in inventory])
        self.assertEqual(64, len(inventory[0]["xml_sha256"]))

        locations = [segment["location"] for segment in result["segments"]]
        self.assertIn("body/table[1]/row[1]/cell[1]/paragraph[1]", locations)
        self.assertEqual(len(result["segments"]), result["summary"]["segment_count"])

    def test_cli_segment_writes_json_and_refuses_input_overwrite(self):
        out = Path(self.tmp.name) / "segments.json"
        self.assertEqual(0, main(["segment", str(self.source), "--out", str(out)]))
        payload = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual("docx_segments", payload["kind"])

        self.assertEqual(2, main(["segment", str(self.source), "--out", str(self.source), "--force"]))


if __name__ == "__main__":
    unittest.main()
