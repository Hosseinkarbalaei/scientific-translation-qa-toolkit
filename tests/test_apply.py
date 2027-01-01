"""Applying reviewed jobs to a new DOCX (synthetic data only)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from docx import Document
from docx.oxml import OxmlElement

from stqa.apply import apply_job
from stqa.cli import main
from stqa.documents import read_docx
from stqa.jobs import create_job
from stqa.segments import segment_docx


def make_source(path: Path) -> None:
    doc = Document()
    doc.add_paragraph("The donor density is 1e16 cm^-3.")
    paragraph = doc.add_paragraph("Relation: ")
    math = OxmlElement("m:oMath")
    run = OxmlElement("m:r")
    text = OxmlElement("m:t")
    text.text = "C=epsilon*A/d"
    run.append(text)
    math.append(run)
    paragraph._p.append(math)
    table = doc.add_table(rows=1, cols=1)
    table.rows[0].cells[0].paragraphs[0].add_run("Synthetic cell")
    doc.save(path)


class ApplyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.source = Path(self.tmp.name) / "source.docx"
        make_source(self.source)
        self.job = create_job(segment_docx(self.source))
        self.job["segments"][0]["target_text"] = "چگالی دهنده برابر 1e16 cm^-3 است."
        self.job["segments"][0]["status"] = "approved"
        placeholder = self.job["segments"][1]["source_text"].split("Relation: ")[1]
        self.job["segments"][1]["target_text"] = "رابطه: " + placeholder
        self.job["segments"][1]["status"] = "reviewed"

    def tearDown(self):
        self.tmp.cleanup()

    def test_apply_preserves_equation_table_and_source(self):
        before = self.source.read_bytes()
        out = Path(self.tmp.name) / "translated.docx"
        report = apply_job(self.source, self.job, out)
        self.assertEqual(before, self.source.read_bytes())
        self.assertEqual(2, report["summary"]["applied_count"])
        self.assertEqual(1, report["summary"]["skipped_count"])

        result = read_docx(out)
        # The protected source equation plus the bare density expression,
        # which is now converted to a real Word equation as well.
        self.assertEqual(2, result["audit"]["omml_equation_count"])
        self.assertTrue(any("چگالی دهنده" in block for block in result["blocks"]))
        self.assertTrue(any("Synthetic cell" in block for block in result["blocks"]))
        rtl = [p for p in result["audit"]["paragraphs"] if p["arabic_script_text"]]
        self.assertTrue(rtl and all(p["rtl"] is True for p in rtl))

    def test_apply_rejects_wrong_source_and_cli_roundtrip(self):
        bad = json.loads(json.dumps(self.job))
        bad["source"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            apply_job(self.source, bad, Path(self.tmp.name) / "x.docx")

        job_path = Path(self.tmp.name) / "job.json"
        job_path.write_text(json.dumps(self.job, ensure_ascii=False), encoding="utf-8")
        out = Path(self.tmp.name) / "cli-out.docx"
        report_path = Path(self.tmp.name) / "report.json"
        self.assertEqual(0, main(["job", "apply", str(self.source), str(job_path),
                                   "--out", str(out), "--report", str(report_path)]))
        self.assertTrue(out.exists() and report_path.exists())


if __name__ == "__main__":
    unittest.main()
