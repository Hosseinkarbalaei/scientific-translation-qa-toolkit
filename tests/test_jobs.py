"""Translation job creation and validation tests (synthetic data only)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from stqa.cli import main
from stqa.jobs import create_job, validate_job


def synthetic_segments():
    return {
        "kind": "docx_segments",
        "source": {"filename": "synthetic.docx", "sha256": "0" * 64, "size_bytes": 123},
        "segments": [
            {
                "id": "segment:body/paragraph[1]",
                "location": "body/paragraph[1]",
                "placeholder_text": "Density is 1e16 cm^-3 at 300 K.",
                "protected_ids": [],
            },
            {
                "id": "segment:body/paragraph[2]",
                "location": "body/paragraph[2]",
                "placeholder_text": "Relation: {{protected:body/paragraph[2]/protected[1]}}",
                "protected_ids": ["body/paragraph[2]/protected[1]"],
            },
        ],
    }


class JobTests(unittest.TestCase):
    def test_create_and_validate_complete_job(self):
        job = create_job(synthetic_segments())
        self.assertEqual("translation_job", job["kind"])
        self.assertEqual(2, len(job["segments"]))

        job["segments"][0]["target_text"] = "چگالی در دمای ۳۰۰ کلوین برابر 1e16 cm^-3 است."
        job["segments"][0]["status"] = "reviewed"
        job["segments"][1]["target_text"] = "رابطه: {{protected:body/paragraph[2]/protected[1]}}"
        job["segments"][1]["status"] = "draft"

        result = validate_job(job)
        self.assertTrue(result["valid"], result)
        self.assertEqual(100.0, result["summary"]["coverage_percent"])
        self.assertEqual([], result["warnings"])

    def test_placeholder_loss_is_error_and_number_change_is_warning(self):
        job = create_job(synthetic_segments())
        job["segments"][0]["target_text"] = "چگالی در دمای 320 کلوین است."
        job["segments"][1]["target_text"] = "رابطه حذف شد."

        result = validate_job(job)
        self.assertFalse(result["valid"])
        self.assertEqual("protected_placeholder_mismatch", result["errors"][0]["code"])
        self.assertEqual("numeric_values_changed", result["warnings"][0]["code"])

    def test_cli_job_init_and_validate(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = ROOT / "fixtures" / "source.docx"
            job_path = Path(tmp) / "job.json"
            report_path = Path(tmp) / "validation.json"
            self.assertEqual(0, main(["job", "init", str(source), "--out", str(job_path)]))
            job = json.loads(job_path.read_text(encoding="utf-8"))
            self.assertGreater(len(job["segments"]), 0)
            self.assertEqual(0, main(["job", "validate", str(job_path), "--out", str(report_path)]))
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertTrue(report["valid"])
            self.assertEqual(0, report["summary"]["translated_count"])


if __name__ == "__main__":
    unittest.main()
