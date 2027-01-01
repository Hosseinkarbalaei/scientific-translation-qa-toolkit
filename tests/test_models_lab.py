"""Live model physics and Paper-to-Lab generation (synthetic data only)."""
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from docx import Document
from docx.oxml import OxmlElement

from stqa.cli import main
from stqa.jobs import create_job
from stqa.lab import build_lab, build_lab_data, render_lab_html
from stqa.models import MODELS, detect_models, evaluate, public_catalog, sweep
from stqa.segments import segment_docx


class ModelTests(unittest.TestCase):
    def test_every_model_evaluates_and_sweeps(self):
        for model_id in MODELS:
            result = evaluate(model_id)
            self.assertTrue(math.isfinite(result["output"]["value"]), model_id)
            rows = sweep(model_id, points=25)
            self.assertEqual(25, len(rows))
            self.assertTrue(all(math.isfinite(r["y"]) for r in rows), model_id)

    def test_shockley_known_point_and_breakdown_warning(self):
        # At V=0 the diode current is exactly zero for any Is.
        self.assertEqual(0.0, evaluate("shockley_diode", {"voltage": 0.0})["output"]["value"])
        hot = evaluate("shockley_diode", {"voltage": 1.1})
        self.assertTrue(any("مدل می‌شکند" in w for w in hot["warnings"]))
        # Current grows with temperature at fixed forward bias via Vt.
        warm = evaluate("shockley_diode", {"voltage": 0.7, "temperature": 350})
        cool = evaluate("shockley_diode", {"voltage": 0.7, "temperature": 250})
        self.assertNotEqual(warm["output"]["value"], cool["output"]["value"])

    def test_capacitor_and_resonance_scaling_laws(self):
        base = evaluate("parallel_plate_capacitor")["output"]["value"]
        doubled_area = evaluate("parallel_plate_capacitor", {"area_mm2": 200})["output"]["value"]
        self.assertAlmostEqual(2 * base, doubled_area, places=15)
        f1 = evaluate("lc_resonance")["output"]["value"]
        f2 = evaluate("lc_resonance", {"capacitance_pf": 400})["output"]["value"]
        self.assertAlmostEqual(f1 / 2, f2, delta=f1 * 1e-9)

    def test_depletion_width_and_forward_bias_breakdown(self):
        zero = evaluate("pn_depletion")["output"]["value"]
        reverse = evaluate("pn_depletion", {"bias_voltage": -5})["output"]["value"]
        self.assertGreater(reverse, zero)
        forward = evaluate("pn_depletion", {"bias_voltage": 0.8, "built_in_voltage": 0.8})
        self.assertEqual(0.0, forward["output"]["value"])
        self.assertTrue(forward["warnings"])

    def test_ohm_power_and_invalid_inputs(self):
        self.assertAlmostEqual(0.25, evaluate("ohm_power", {"voltage": 5, "resistance": 100})["output"]["value"])
        with self.assertRaises(ValueError):
            evaluate("nope")
        with self.assertRaises(ValueError):
            evaluate("ohm_power", {"voltage": float("inf")})
        with self.assertRaises(ValueError):
            sweep("ohm_power", points=1)

    def test_detection_and_catalog(self):
        found = detect_models("The donor density and depletion width of the diode")
        self.assertIn("pn_depletion", found)
        self.assertIn("shockley_diode", found)
        catalog = public_catalog()
        self.assertEqual(len(MODELS), len(catalog))
        json.dumps(catalog)  # must stay JSON-safe for the HTML page


def make_source(path: Path) -> None:
    doc = Document()
    doc.add_paragraph("The donor density is 1e16 cm^-3 and the depletion width grows in reverse bias.")
    paragraph = doc.add_paragraph("Capacitance relation: ")
    math_el = OxmlElement("m:oMath")
    run = OxmlElement("m:r")
    text = OxmlElement("m:t")
    text.text = "C=epsilon*A/d"
    run.append(text)
    math_el.append(run)
    paragraph._p.append(math_el)
    doc.add_paragraph("At resonance the LC tank frequency is set by inductance and capacitance.")
    doc.save(path)


class LabTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.source = Path(self.tmp.name) / "source.docx"
        make_source(self.source)
        self.job = create_job(segment_docx(self.source))
        self.job["segments"][0]["target_text"] = "چگالی دهنده 1e16 cm^-3 است و پهنای ناحیهٔ تهی در بایاس معکوس بیشتر می‌شود."
        placeholder = self.job["segments"][1]["source_text"].split("Capacitance relation: ")[1]
        self.job["segments"][1]["target_text"] = "رابطهٔ ظرفیت: " + placeholder

    def tearDown(self):
        self.tmp.cleanup()

    def test_lab_data_models_glossary_and_validation(self):
        data = build_lab_data(self.source, self.job)
        self.assertIn("pn_depletion", data["models_used"])
        self.assertIn("parallel_plate_capacitor", data["models_used"])
        self.assertIn("lc_resonance", data["models_used"])
        self.assertEqual(3, len(data["segments"]))
        self.assertTrue(data["segments"][1]["protected"])

    def test_lab_html_is_offline_and_escaped(self):
        self.job["segments"][2]["target_text"] = "</script><b>رزونانس</b>"
        html_text = render_lab_html(build_lab_data(self.source, self.job))
        self.assertIn("Paper-to-Lab", html_text)
        self.assertNotIn("http://", html_text)
        self.assertNotIn("https://", html_text)
        self.assertNotIn("</script><b>", html_text)
        self.assertIn("dir=\"rtl\"", html_text)

    def test_lab_rejects_wrong_source_and_cli(self):
        bad = json.loads(json.dumps(self.job))
        bad["source"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            build_lab_data(self.source, bad)

        job_path = Path(self.tmp.name) / "job.json"
        job_path.write_text(json.dumps(self.job, ensure_ascii=False), encoding="utf-8")
        out = Path(self.tmp.name) / "lab.html"
        self.assertEqual(0, main(["lab", str(self.source), str(job_path), "--out", str(out)]))
        self.assertIn("Paper-to-Lab", out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
