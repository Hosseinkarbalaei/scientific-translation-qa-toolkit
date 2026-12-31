"""Integration tests against the actual public CLI; all fixtures are synthetic."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest
import os
ROOT=Path(__file__).resolve().parents[1]
FIX=ROOT/"fixtures"
class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.out=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def stqa(self,*args):
        env=os.environ.copy();env["PYTHONPATH"]=str(ROOT/"src")
        return subprocess.run([sys.executable,"-m","stqa",*map(str,args)],cwd=self.out,env=env,capture_output=True,text=True,timeout=60)
    def test_compare_end_to_end_and_no_input_overwrite(self):
        before=(FIX/"translation.docx").read_bytes()
        r=self.stqa("compare",FIX/"source.pdf",FIX/"translation.docx","--out",self.out/"review.json","--html",self.out/"review.html")
        self.assertEqual(0,r.returncode,r.stderr)
        data=json.loads((self.out/"review.json").read_text())
        self.assertEqual([2],data["source"]["audit"]["scan_candidate_pages"])
        self.assertEqual(7,data["comparison"]["summary"]["finding_count"])
        self.assertEqual(4,len(data["target"]["audit"]["issues"]))
        self.assertNotIn("blocks",data["source"])
        self.assertNotIn("metadata",data["target"])
        self.assertIn("application/json",(self.out/"review.html").read_text())
        r=self.stqa("compare",FIX/"source.pdf",FIX/"translation.docx","--out",FIX/"translation.docx","--force")
        self.assertNotEqual(0,r.returncode)
        self.assertEqual(before,(FIX/"translation.docx").read_bytes())
    def test_batch_manifest(self):
        m=self.out/"manifest.json"
        m.write_text(json.dumps([{"id":"sample","source":str(FIX/"source.pdf"),"target":str(FIX/"translation.docx")}]))
        r=self.stqa("batch",m,"--out-dir",self.out/"reports")
        self.assertEqual(0,r.returncode,r.stderr)
        self.assertEqual("complete",json.loads((self.out/"reports/index.json").read_text())["jobs"][0]["status"])
        self.assertTrue((self.out/"reports/sample.html").exists())
        q=self.stqa("batch",m,"--out-dir",self.out/"reports")
        self.assertNotEqual(0,q.returncode)
    def test_manifest_rejects_traversal_and_reserved_names(self):
        for id in ("../escape","index","a/b"):
            m=self.out/"manifest.json"
            m.write_text(json.dumps([{"id":id,"source":"x","target":"y"}]))
            q=self.stqa("batch",m,"--out-dir",self.out/"reports")
            self.assertNotEqual(0,q.returncode)
    def test_trace_end_to_end(self):
        r=self.stqa("trace",FIX/"line_art.png","--out",self.out/"trace.svg","--metrics",self.out/"trace.json")
        self.assertEqual(0,r.returncode,r.stderr)
        m=json.loads((self.out/"trace.json").read_text())
        self.assertTrue(m["vector_validation"]["vector_only"])
        self.assertGreater(m["contours"],0)
        self.assertEqual("not_requested",m["similarity"]["status"])
    def test_glossary_cli_roundtrip_and_advisory(self):
        out=self.out/"terms.csv"
        r=self.stqa("glossary","export","--format","csv","--out",out)
        self.assertEqual(0,r.returncode,r.stderr)
        r=self.stqa("glossary","validate","--glossary-file",out)
        self.assertEqual(0,r.returncode,r.stderr)
        r=self.stqa("glossary","search","threshold voltage","--json","--glossary-file",out)
        self.assertEqual(0,r.returncode,r.stderr);self.assertTrue(json.loads(r.stdout)["matches"])
        q=self.out/"advisory.json"
        r=self.stqa("glossary","check",FIX/"source.pdf",FIX/"translation.docx","--out",q)
        self.assertEqual(0,r.returncode,r.stderr);self.assertGreater(json.loads(q.read_text())["summary"]["matched_entries"],0)
    def test_word_source_and_glossary_opt_out(self):
        out=self.out/"word-review.json"
        r=self.stqa("compare",FIX/"source.docx",FIX/"translation.docx","--out",out,"--no-glossary")
        self.assertEqual(0,r.returncode,r.stderr)
        d=json.loads(out.read_text());self.assertEqual("docx",d["source"]["format"]);self.assertNotIn("glossary",d)
    def test_dashboard_escapes_script_terminator(self):
        sys.path.insert(0,str(ROOT/"src"))
        from stqa.report import render_html
        html=render_html({"source":{"block_count":0},"target":{"block_count":0},"comparison":{"findings":[{"message":"</script><script>alert(1)</script>"}]}})
        self.assertNotIn("</script><script>alert(1)",html)
        self.assertIn(r"\u003c/script\u003e",html)
if __name__=="__main__":unittest.main()
