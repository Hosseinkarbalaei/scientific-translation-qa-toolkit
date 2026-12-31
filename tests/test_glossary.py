"""Independent original term-bank and advisory tests."""
from pathlib import Path
import tempfile
import unittest
import json
from stqa.glossary import (load_glossary,validate_entries,glossary_search,glossary_check,
                           export_glossary,normalize_fa,GLOSSARY_VERSION)
def item(id,term,fa,domain="semiconductor",aliases=None,alternatives=None):
    return dict(id=id,domain=domain,term_en=term,aliases_en=aliases or [],preferred_fa=fa,
        alternatives_fa=alternatives or [],definition_en="Original artificial test term description.",
        notes_fa="نمونهٔ ساختگی برای آزمون.",context_en="Test context.")
class GlossaryTests(unittest.TestCase):
    def test_builtin_domains_and_schema(self):
        entries=load_glossary()
        self.assertGreaterEqual(len(entries),200)
        self.assertEqual(len(entries),len({x["id"] for x in entries}))
        self.assertEqual(GLOSSARY_VERSION,"0.2.0")
        self.assertGreaterEqual(len({x["domain"] for x in entries}),8)
    def test_exact_bilingual_search_and_domain(self):
        e=validate_entries([item("x-sem","gain",["بهره"],aliases=["Amplification"]),item("x-circuit","gain",["تقویت"],"circuits")])
        self.assertEqual(2,len(glossary_search(e,"gain")))
        self.assertEqual("x-sem",glossary_search(e,"بهره")[0]["id"])
        self.assertEqual("x-circuit",glossary_search(e,"gain",["circuits"])[0]["id"])
    def test_persian_normalization_and_alternatives(self):
        e=validate_entries([item("x-sem","carrier","حامل بار".split("|"),alternatives=["حامل‌بار"])])
        r=glossary_check(["Carrier in a semiconductor."],["حامل بار در نیمه‌رسانا"],e)
        self.assertEqual(1,r["summary"]["preferred_seen"])
        self.assertEqual(normalize_fa("ميكرو‌وات"),normalize_fa("میکرو وات"))
    def test_ambiguity_and_non_validator_status(self):
        e=validate_entries([item("x-a","gain",["بهره"]),item("x-b","gain",["تقویت"],"circuits")])
        r=glossary_check(["gain"],["بهره"],e)
        self.assertEqual(2,r["summary"]["context_ambiguous"])
        self.assertEqual(1,r["summary"]["no_listed_candidate_seen"])
        self.assertIn("not evidence",r["limitations"][0])
    def test_acronym_boundary_case_and_reordering(self):
        e=validate_entries([item("x-ac","AC",["جریان متناوب"],"power")])
        self.assertEqual(0,glossary_check(["ac circuit and MAC"],["جریان متناوب"],e)["summary"]["matched_entries"])
        self.assertEqual(1,glossary_check(["AC source"],["متن دیگر","جریان متناوب"],e)["summary"]["preferred_seen"])
    def test_roundtrip_editable_json_csv(self):
        e=validate_entries([item("x-sem","wafer",["ویفر"],alternatives=["قرص نیمه‌رسانا"])])
        with tempfile.TemporaryDirectory() as d:
            for fmt in ("json","csv"):
                p=Path(d)/("term."+fmt)
                p.write_text(export_glossary(e,fmt),encoding="utf-8")
                self.assertEqual(e,load_glossary(p))
    def test_invalid_duplicate_and_schema(self):
        e=item("x-sem","wafer",["ویفر"])
        with self.assertRaises(ValueError):validate_entries([e,e])
        with self.assertRaises(ValueError):validate_entries([dict(e,domain="invalid")])
        with self.assertRaises(ValueError):validate_entries([dict(e,preferred_fa=[])])
    def test_alternative_is_advisory_not_error(self):
        e=validate_entries([item("x-sem","gate",["گیت"],alternatives=["دروازه"])])
        r=glossary_check(["gate"],["دروازه"],e)
        self.assertEqual("alternative_candidate_seen",r["advisories"][0]["status"])
