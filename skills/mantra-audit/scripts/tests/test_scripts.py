"""Run: python3 -m unittest discover -s skills/mantra-audit/scripts/tests"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
FIXTURE = Path(__file__).resolve().parent / "fixture" / "audit"
sys.path.insert(0, str(SCRIPTS))

import score  # noqa: E402
import site_check  # noqa: E402


def run(script, *args):
    return subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], capture_output=True, text=True, check=True)


class Pipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.audit = cls.tmp / "audit"
        shutil.copytree(FIXTURE, cls.audit)
        run("score.py", cls.audit, "--quiet")
        cls.res = json.loads((cls.audit / "results.json").read_text())
        cls.s = cls.res["summary"]

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def test_counts(self):
        self.assertEqual(self.s["answers"], 6)        # branded and empty answers excluded
        self.assertEqual(self.s["no_answer"], 1)
        self.assertEqual(self.s["brands"]["Northwind"]["named"], 2)
        self.assertEqual(self.s["brands"]["Rival L2"]["named"], 5)
        self.assertEqual(self.s["top_competitor"], "Rival L2")

    def test_order_position_and_citation(self):
        a = next(x for x in self.res["answers"] if x["key"] == "chatgpt/p01/1")
        self.assertEqual(a["named"], ["Rival L2", "Arcadechain", "Northwind"])
        self.assertEqual(a["position"], 3)
        self.assertTrue(a["own_cited"])
        self.assertIn("l2beat.com", a["domains"])

    def test_not_confused_with(self):
        a = next(x for x in self.res["answers"] if x["key"] == "chatgpt/p02/1")
        self.assertNotIn("Northwind", a["named"])

    def test_lost_and_open(self):
        self.assertEqual(self.s["lost"], ["p02", "p04"])
        self.assertEqual(self.s["up_for_grabs"], ["p03"])

    def test_samples_grouped(self):
        p01 = next(p for p in self.s["by_prompt"] if p["id"] == "p01")
        self.assertEqual(p01["answers"], 3)
        self.assertEqual(p01["you"], 2)

    def test_recommended_kept_on_rerun(self):
        res = json.loads((self.audit / "results.json").read_text())
        key = "chatgpt/p01/1"
        next(a for a in res["answers"] if a["key"] == key)["recommended"] = ["Rival L2"]
        (self.audit / "results.json").write_text(json.dumps(res))
        run("score.py", self.audit, "--quiet")
        again = json.loads((self.audit / "results.json").read_text())
        self.assertEqual(next(a for a in again["answers"] if a["key"] == key)["recommended"], ["Rival L2"])
        self.assertIn("recommended_rate", again["summary"]["brands"]["Rival L2"])

    def test_paste_pack(self):
        run("paste_pack.py", self.audit, "--core")
        pack = (self.audit / "paste-pack.md").read_text()
        self.assertIn("audit/answers/chatgpt/p01.md", pack)
        self.assertNotIn("p03", pack)  # not a core prompt

    def test_report_escapes_and_orders(self):
        run("render_report.py", self.audit)
        html = (self.audit / "report.html").read_text()
        self.assertNotIn("<script>alert", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertLess(html.index("Northwind vs Rival L2"), html.index("DefiLlama"))  # P1 before P2
        self.assertIn("Quick mode", html)


class Units(unittest.TestCase):
    def test_domains_survive_sentence_split(self):
        m = score.brand_matchers({"brand": "X", "domain": "rival.xyz", "competitors": []})
        self.assertEqual(score.first_mention("Try rival.xyz. It is fast.", m["X"]), 4)

    def test_page_parser(self):
        p = site_check.parse('<html><head><title>T</title><meta name="description" content="d">'
                             '<link rel="canonical" href="/x"><script type="application/ld+json">{"@type":"Organization"}</script>'
                             '<script>var hidden = 1</script></head><body><h1>Hi</h1><p>one two three</p></body></html>')
        self.assertEqual(p.title, "T")
        self.assertEqual(p.canonical, "/x")
        self.assertEqual(p.schema_types(), ["Organization"])
        self.assertEqual(p.words, 4)
        self.assertEqual(p.h1, 1)

    def test_fetch_stays_on_site(self):
        site_check.SITE["host"] = "example.com"
        self.assertFalse(site_check.allowed("file:///etc/passwd"))
        self.assertFalse(site_check.allowed("http://127.0.0.1/admin"))
        self.assertFalse(site_check.allowed("http://169.254.169.254/latest/meta-data"))
        self.assertFalse(site_check.allowed("https://evil.test/x"))
        self.assertEqual(site_check.fetch("file:///etc/passwd")[0], 0)

    def test_gzip_bomb_capped(self):
        import gzip, io
        bomb = gzip.compress(b"0" * (site_check.MAX_BYTES * 4))

        class R:
            headers = {"Content-Encoding": "gzip"}
            def read(self, n): return bomb[:n]
        self.assertLessEqual(len(site_check.read_body(R())), site_check.MAX_BYTES)


if __name__ == "__main__":
    unittest.main()
