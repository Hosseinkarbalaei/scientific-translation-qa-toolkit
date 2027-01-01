"""Offline adapter behaviour and disclosure gates (synthetic data only)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from stqa.adapters import Adapter, FileAdapter, GlossaryAdapter, run_adapter
from stqa.cli import main
from stqa.jobs import create_job


def synthetic_job():
    return create_job({
        "kind": "docx_segments",
        "source": {"filename": "synthetic.docx", "sha256": "0" * 64, "size_bytes": 1},
        "segments": [
            {"id": "segment:body/paragraph[1]", "location": "body/paragraph[1]",
             "placeholder_text": "The donor density is 1e16 cm^-3.", "protected_ids": []},
            {"id": "segment:body/paragraph[2]", "location": "body/paragraph[2]",
             "placeholder_text": "Unrelated synthetic sentence.", "protected_ids": []},
        ],
    })


class AdapterTests(unittest.TestCase):
    def test_glossary_adapter_is_partial_and_resumable(self):
        job = synthetic_job()
        job["segments"][1]["target_text"] = "ترجمهٔ انسانی"
        result = run_adapter(job, GlossaryAdapter())
        self.assertFalse(result["disclosure"]["sends_data_externally"])
        self.assertEqual("ترجمهٔ انسانی", job["segments"][1]["target_text"])
        first = job["segments"][0]
        if first["target_text"]:
            self.assertEqual("draft", first["status"])
            self.assertIn("1e16", first["target_text"])
        self.assertEqual(1, len(job["adapter_history"]))

    def test_file_adapter_and_external_gate(self):
        job = synthetic_job()
        mapping = {"segment:body/paragraph[1]": "چگالی دهنده 1e16 cm^-3 است."}
        result = run_adapter(job, FileAdapter(mapping))
        self.assertEqual(1, result["filled_count"])

        class External(Adapter):
            name = "external-test"
            sends_data_externally = True
            def translate(self, texts, s, t):
                return texts
        with self.assertRaisesRegex(ValueError, "disclosure"):
            run_adapter(synthetic_job(), External())

    def test_cli_translate(self):
        with tempfile.TemporaryDirectory() as tmp:
            job_path = Path(tmp) / "job.json"
            out_path = Path(tmp) / "job-draft.json"
            job_path.write_text(json.dumps(synthetic_job()), encoding="utf-8")
            self.assertEqual(0, main(["job", "translate", str(job_path), "--out", str(out_path),
                                       "--adapter", "manual"]))
            job = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual("manual", job["adapter_history"][0]["adapter"])


if __name__ == "__main__":
    unittest.main()
