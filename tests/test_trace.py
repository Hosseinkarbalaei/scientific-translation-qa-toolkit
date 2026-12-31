"""Genuine path tracing and render checks on synthetic original fixtures."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import shutil
from xml.etree import ElementTree as ET

import numpy as np
from PIL import Image
from stqa.trace import trace_image, assert_vector_svg

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "line_art.png"

class TraceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def save_mask(self, mask, name="input.png"):
        p = self.root / name
        Image.fromarray(np.where(mask, 0, 255).astype(np.uint8)).save(p)
        return p

    def test_closed_paths_no_raster(self):
        dst = self.root / "circuit.svg"
        report = trace_image(FIXTURE, dst, threshold=127)
        root = ET.parse(dst).getroot()
        tags = [node.tag.split("}")[-1] for node in root.iter()]
        self.assertEqual(tags.count("path"),1)
        self.assertNotIn("image", tags)
        self.assertTrue(report["vector_validation"]["vector_only"])
        self.assertGreater(report["contours"], 3)
        self.assertGreater(report["foreground_pixels"], 100)
        self.assertNotIn("base64", dst.read_text())
        self.assertTrue(assert_vector_svg(dst)["vector_only"])

    def test_diagonal_and_hole_render(self):
        mask = np.zeros((32, 32), dtype=bool)
        mask[2:15, 2:15] = True
        mask[5:12, 5:12] = False
        mask[18, 18] = mask[19, 19] = True
        dst = self.root / "topology.svg"
        report = trace_image(self.save_mask(mask), dst, threshold=127, verify=True)
        self.assertEqual(report["contours"], 4) # ring's 2 boundaries + 2 diagonal points
        self.assertEqual(report["foreground_pixels"], int(mask.sum()))
        self.assertEqual(report["vertices"], 16)
        if shutil.which("inkscape"):
            self.assertEqual(report["similarity"]["status"], "rendered", report["similarity"])
            self.assertGreaterEqual(report["similarity"]["foreground_iou"], .9999)

    def test_original_fixture_raster_rehearsal(self):
        dst = self.root / "render.svg"
        report = trace_image(FIXTURE, dst, verify=True)
        self.assertEqual(report["threshold_method"], "otsu")
        if shutil.which("inkscape"):
            self.assertGreaterEqual(report["similarity"]["foreground_iou"], .99, report)
            self.assertGreaterEqual(report["similarity"]["pixel_agreement"], .999, report)
        else:
            self.assertEqual(report["similarity"]["status"], "unavailable")

    def test_simplification_warning_and_determinism(self):
        a, b = self.root / "a.svg", self.root / "b.svg"
        r1 = trace_image(FIXTURE, a, simplify=.6)
        r2 = trace_image(FIXTURE, b, simplify=.6)
        self.assertEqual(a.read_bytes(), b.read_bytes())
        self.assertEqual(r1, r2)
        self.assertLessEqual(r1["vertices"], r1["vertices_before_simplify"])
        self.assertTrue(any("simplification" in w for w in r1["warnings"]))

    def test_invert_empty_and_safety_limits(self):
        p = self.save_mask(np.zeros((10,10), dtype=bool))
        blank = trace_image(p, self.root / "empty.svg", verify=True)
        self.assertEqual(blank["foreground_pixels"], 0)
        self.assertEqual(blank["contours"], 0)
        solid = trace_image(p, self.root / "solid.svg", invert=True)
        self.assertEqual(solid["foreground_pixels"],100)
        self.assertEqual(solid["contours"],1)
        with self.assertRaises(ValueError):
            trace_image(p,p)
        with self.assertRaises(ValueError):
            trace_image(p,self.root / "test.svg",max_pixels=50)
        with self.assertRaises(ValueError):
            trace_image(p,self.root / "test.svg",threshold=256)
        with self.assertRaises(ValueError):
            trace_image(p,self.root / "test.svg",simplify=float("nan"))

    @unittest.skipUnless(shutil.which("inkscape"), "Inkscape not installed")
    def test_seeded_topology_rehearsal(self):
        rng = np.random.default_rng(17)
        for i, probability in enumerate([.1, .25, .5, .75, .9]):
            with self.subTest(probability=probability):
                mask = rng.random((28, 38)) < probability
                p = self.save_mask(mask, f"noise{i}.png")
                report = trace_image(p, self.root / f"noise{i}.svg", verify=True)
                self.assertEqual(report["similarity"]["foreground_iou"], 1.0)

    def test_reject_embedded_raster(self):
        p = self.root / "bad.svg"
        p.write_text('<svg xmlns="http://www.w3.org/2000/svg"><image href="data:image/png;base64,AA=="/></svg>')
        with self.assertRaises(ValueError):
            assert_vector_svg(p)

if __name__ == "__main__":
    unittest.main()
