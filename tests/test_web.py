"""Exercise actual loopback HTTP routes without a public service."""
import base64
import json
from pathlib import Path
import re
import threading
import unittest
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from stqa.web import create_server
ROOT=Path(__file__).resolve().parents[1]
class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=create_server(0)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
        cls.url=f"http://127.0.0.1:{cls.server.server_port}"
        with urlopen(cls.url+"/",timeout=10) as f:cls.page=f.read().decode()
        cls.token=json.loads(re.search(r'const token=(".*?");',cls.page).group(1))
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join(timeout=5)
    def req(self,path,data=None,token=True):
        headers={"X-STQA-Token":self.token} if token else {}
        if data is not None:
            headers["Content-Type"]="application/json";data=json.dumps(data).encode()
        with urlopen(Request(self.url+path,data,headers=headers),timeout=15) as f:return json.load(f)
    def test_page_discloses_no_translation_engine(self):
        self.assertIn("not a translation engine",self.page.lower())
        self.assertIn("5 MiB",self.page)
    def test_search(self):
        r=self.req("/api/glossary?q=transistor")
        self.assertTrue(r["matches"])
    def test_api_denies_missing_token(self):
        with self.assertRaises(HTTPError) as ctx:self.req("/api/glossary?q=gate",token=False)
        self.assertEqual(403,ctx.exception.code)
    def test_real_upload_and_review(self):
        def enc(p):return {"name":p.name,"content":base64.b64encode(p.read_bytes()).decode()}
        r=self.req("/api/compare",{"source":enc(ROOT/"fixtures/source.pdf"),"target":enc(ROOT/"fixtures/translation.docx")})
        self.assertEqual(7,r["report"]["comparison"]["summary"]["finding_count"])
        self.assertIn("glossary",r["report"])
        self.assertIn("Bilingual term-bank advisory",r["html"])
    def test_word_source_upload(self):
        def enc(p):return {"name":p.name,"content":base64.b64encode(p.read_bytes()).decode()}
        r=self.req("/api/compare",{"source":enc(ROOT/"fixtures/source.docx"),"target":enc(ROOT/"fixtures/translation.docx")})
        self.assertEqual("docx",r["report"]["source"]["format"])
        self.assertGreater(r["report"]["glossary"]["summary"]["matched_entries"],0)
    def test_invalid_format_is_rejected(self):
        err={"name":"wrong.pdf","content":base64.b64encode(b"not pdf").decode()}
        with self.assertRaises(HTTPError) as ctx:self.req("/api/compare",{"source":err,"target":err})
        self.assertEqual(400,ctx.exception.code)
