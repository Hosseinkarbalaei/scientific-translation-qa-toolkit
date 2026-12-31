"""Synthetic-only checks; no customer source text or files."""
import json
import unittest

from stqa.compare import compare_documents, normalize_text


class CompareTests(unittest.TestCase):
    def compare(self, left, right):
        data = compare_documents(left, right)
        json.dumps(data, ensure_ascii=False)
        self.assertEqual(data["summary"]["finding_count"], len(data["findings"]))
        return data

    def assert_match(self, left, right):
        data = self.compare(left, right)
        self.assertEqual(data["status"], "no_token_differences_detected", data)
        return data

    def assert_flags(self, left, right, category):
        data = self.compare(left, right)
        self.assertEqual(data["status"], "review_candidates_found")
        self.assertTrue(any(x["category"] == category for x in data["findings"]), data)
        return data

    def test_persian_arabic_and_unicode_minuses(self):
        self.assertEqual(normalize_text("−۱۲٫٣۴"), "-12.34")
        self.assert_match(["−12.34 V"], ["-۱۲٫٣۴ V"])

    def test_scientific_notation(self):
        self.assert_match(["2 × 10⁻³ A"], ["۲e−۳ A"])
        self.assert_match(["2.50e3 Pa"], ["۲۵۰۰ Pa"])
        self.assert_match(["2 * 10^3 V"], ["۲۰۰۰ V"])
        self.assert_match(["10³ A"], ["۱۰۰۰ A"])
        self.assert_match(["10^-3 A"], ["۰٫۰۰۱ A"])

    def test_signed_numbers_not_equivalent(self):
        self.assert_flags(["-0.5 W"], ["۰٫۵ W"], "numeric_unit")

    def test_units_case_preserved(self):
        self.assert_flags(["1 mW"], ["۱ MW"], "numeric_unit")

    def test_recognized_units_literal_no_conversion(self):
        self.assert_flags(["1 m"], ["100 cm"], "numeric_unit")
        self.assert_flags(["2 V"], ["۲ A"], "numeric_unit")

    def test_unicode_micro_and_powers(self):
        self.assert_match(["5 μm"], ["۵ µm"])
        data = self.assert_match(["6 cm⁻³"], ["۶ cm^-3"])
        self.assertEqual(data["counts"]["source_numeric_literals"], 1)
        self.assertEqual(data["counts"]["target_numeric_literals"], 1)

    def test_exponent_precision_not_rounded(self):
        self.assert_flags(
            ["1234567890123456789012345678901 V"],
            ["1234567890123456789012345678902 V"], "numeric_unit"
        )

    def test_count_mismatch_and_evidence(self):
        d = self.assert_flags(["2 V", "2 V"], ["۲ V"], "numeric_unit")
        finding = d["findings"][0]
        self.assertEqual(len(finding["source"]), 2)
        self.assertEqual([x["block"] for x in finding["source"]], [0, 1])
        self.assertEqual(d["numeric_and_unit_comparison"]["unmatched_source"][0]["count"], 1)

    def test_reordering_is_not_omission(self):
        self.assert_match(["3 V", "2 A"], ["۲ A", "۳ V"])

    def test_ascii_commas_not_guessed(self):
        d = self.assert_flags(["1,234 V"], ["۱٫۲۳۴ V"], "ambiguous_numeric_notation")
        self.assertEqual(d["ambiguous_numbers"]["source"][0]["token"], "1,234")
        self.assert_match(["1234 V"], ["۱٬۲۳۴ V"])

    def test_operator_direction(self):
        self.assert_flags(["y < 5"], ["y > ۵"], "equation_token")

    def test_literal_normalization(self):
        self.assert_match(["v = i * r"], ["v=i*r"])
        self.assert_match(["x = a²"], ["x=a^2"])

    def test_algebra_not_guessed(self):
        self.assert_flags(["a = b + c"], ["a = c + b"], "equation_token")

    def test_reference_classification(self):
        d = self.assert_flags(["Figure 3"], ["شکل ۴"], "reference_candidate")
        self.assertEqual(d["summary"]["review_count"], 0)
        self.assert_match(["Table 2"], ["جدول ۲"])

    def test_empty_inputs_and_cautions(self):
        d = self.assert_match([], [])
        self.assertTrue(d["limitations"])
        with self.assertRaises(TypeError):
            compare_documents("bad", [])
        with self.assertRaises(TypeError):
            compare_documents([123], [])

    def test_unbounded_exponent_flag(self):
        self.assert_flags(["2e999999 V"], ["2 V"], "ambiguous_numeric_notation")


if __name__ == "__main__":
    unittest.main()
