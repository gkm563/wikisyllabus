"""
Test suite for WikiSyllabus
Tests parser, Wikidata resolver, sitelink engine, and end-to-end integration.
"""

import unittest
from core.parser import SyllabusParser
from core.sitelinks import SitelinkResolver
from core.wikidata import WikidataResolver
from core.engine import WikiSyllabusEngine

class TestWikiSyllabus(unittest.TestCase):
    def setUp(self):
        self.parser = SyllabusParser()
        self.sitelinks = SitelinkResolver()
        self.wikidata = WikidataResolver()
        self.engine = WikiSyllabusEngine()

    def test_parser_units_and_topics(self):
        text = """
        Unit 1: Quantum Physics
        Wave-particle duality, Schrödinger equation
        
        Unit 2: Classical Mechanics
        Newton's laws of motion
        """
        units = self.parser.parse(text)
        self.assertEqual(len(units), 2)
        self.assertEqual(units[0]["unit_title"], "Unit 1: Quantum Physics")
        self.assertIn("Wave-particle duality", units[0]["topics"])
        self.assertIn("Schrödinger equation", units[0]["topics"])
        self.assertEqual(units[1]["unit_title"], "Unit 2: Classical Mechanics")
        self.assertIn("Newton's laws of motion", units[1]["topics"])

    def test_parser_complex_ocr_and_boilerplate(self):
        complex_text = """
        Department of Physics - Semester III
        Course Code: PHY301 Credits: 4
        Unit 1: Quantum Mechanics (12 Hours)
        • Wave-particle duality • de Broglie wavelength • Heisenberg uncertainty principle
        Unit 2: Thermodynamics
        1. First Law of Thermodynamics 2. Carnot Engine 3. Entropy
        Textbooks:
        1. Griffiths, Quantum Mechanics
        """
        units = self.parser.parse(complex_text)
        self.assertEqual(len(units), 2)
        self.assertEqual(units[0]["unit_title"], "Unit 1: Quantum Mechanics")
        self.assertIn("Wave-particle duality", units[0]["topics"])
        self.assertIn("de Broglie wavelength", units[0]["topics"])
        self.assertIn("Heisenberg uncertainty principle", units[0]["topics"])
        self.assertEqual(units[1]["unit_title"], "Unit 2: Thermodynamics")
        self.assertIn("First Law of Thermodynamics", units[1]["topics"])
        self.assertIn("Carnot Engine", units[1]["topics"])
        self.assertIn("Entropy", units[1]["topics"])

    def test_sitelink_exact_match(self):
        mock_sitelinks = {
            "enwiki": {"title": "Photosynthesis"},
            "hiwiki": {"title": "प्रकाश-संश्लेषण"},
            "enwiktionary": {"title": "photosynthesis"}
        }
        res = self.sitelinks.resolve(mock_sitelinks, "hi", "en")
        self.assertEqual(res["article_title"], "प्रकाश-संश्लेषण")
        self.assertEqual(res["status"], "EXACT_MATCH")
        self.assertFalse(res["is_fallback"])
        self.assertIsNotNone(res["wiktionary"])

    def test_sitelink_fallback_match(self):
        mock_sitelinks = {
            "enwiki": {"title": "Quantum chromodynamics"},
            "enwikibooks": {"title": "Modern Physics/QCD"}
        }
        res = self.sitelinks.resolve(mock_sitelinks, "hi", "en")
        self.assertEqual(res["article_title"], "Quantum chromodynamics")
        self.assertEqual(res["status"], "FALLBACK_MATCH")
        self.assertTrue(res["is_fallback"])
        self.assertIsNotNone(res["wikibooks"])

    def test_universal_multilingual_reading_fallback(self):
        # Concept exists only in French, target is Hindi, fallback is Marathi
        mock_sitelinks = {
            "frwiki": {"title": "Mécanique quantique"}
        }
        res = self.sitelinks.resolve(mock_sitelinks, "hi", "mr")
        self.assertEqual(res["article_title"], "Mécanique quantique")
        self.assertEqual(res["status"], "FALLBACK_MATCH")
        self.assertEqual(res["active_lang"], "fr")
        self.assertEqual(res["status_text"], "Available in French")
        self.assertTrue(res["is_fallback"])

    def test_wikidata_search_real(self):
        import os
        from unittest.mock import patch

        if os.environ.get("RUN_LIVE_TESTS") == "1":
            res = self.wikidata.search_entity("Photosynthesis")
            self.assertIsNotNone(res)
            self.assertEqual(res["id"], "Q11982")
            return

        fake_wp_response = {
            "query": {
                "pages": {
                    "25484": {
                        "pageid": 25484,
                        "title": "Photosynthesis",
                        "index": 0,
                        "description": "biological process in plants",
                        "pageprops": {"wikibase_item": "Q11982"},
                    }
                }
            }
        }
        with patch.object(self.wikidata, "_fetch_json", return_value=fake_wp_response):
            res = self.wikidata.search_entity("Photosynthesis")
        self.assertIsNotNone(res)
        self.assertEqual(res["id"], "Q11982")

    def _run_with_mocked_wikimedia(self, fn):
        import os
        from unittest.mock import patch

        if os.environ.get("RUN_LIVE_TESTS") == "1":
            return fn()

        sample_qids = {
            "Photosynthesis": ("Q11982", "Biological process"),
            "Quantum mechanics": ("Q944", "Branch of physics"),
            "Mitosis": ("Q147638", "Part of cell cycle"),
            "Osmosis": ("Q54237", "Physical process"),
            "Gravity": ("Q11412", "Natural phenomenon"),
            "Entropy": ("Q45003", "Thermodynamic quantity"),
            "Electron": ("Q2225", "Subatomic particle"),
            "Proton": ("Q2294", "Subatomic particle"),
        }

        def fake_batch_lookup(topics, language="en"):
            out = {}
            for t in topics:
                if t in sample_qids:
                    qid, desc = sample_qids[t]
                    out[t] = {"id": qid, "label": t, "description": desc}
            return out

        def fake_sitelinks_batch(qids):
            out = {}
            for qid in qids:
                out[qid] = {
                    "enwiki": {"title": f"Topic_{qid}", "badges": ["Q17437796"]},
                    "hiwiki": {"title": f"विषय_{qid}", "badges": []},
                    "eswiki": {"title": f"Tema_{qid}", "badges": ["Q17437798"]},
                    "frwiki": {"title": f"Sujet_{qid}", "badges": []},
                    "dewiki": {"title": f"Thema_{qid}", "badges": []},
                }
            return out

        def fake_summaries_batch(items):
            return {
                f"{it['lang']}:{it['title']}": {
                    "title": it["title"],
                    "display_title": it["title"],
                    "extract": f"Summary for {it['title']}.",
                    "description": "Encyclopedic summary",
                    "page_url": f"https://{it['lang']}.wikipedia.org/wiki/{it['title']}",
                    "thumbnail_url": None,
                }
                for it in items
            }

        with patch.object(self.engine.wikidata, "batch_lookup_wikipedia_titles", side_effect=fake_batch_lookup), \
             patch.object(self.engine.wikidata, "get_entities_sitelinks_batch", side_effect=fake_sitelinks_batch), \
             patch.object(self.engine.summary_fetcher, "fetch_summaries_batch", side_effect=fake_summaries_batch):
            return fn()

    def test_engine_process_pipeline(self):
        text = "Unit 1: Biology\nPhotosynthesis"
        result = self._run_with_mocked_wikimedia(
            lambda: self.engine.process_syllabus(text, target_lang="hi", fallback_lang="en")
        )
        self.assertTrue(result["success"])
        self.assertEqual(len(result["units"]), 1)
        self.assertEqual(result["stats"]["total_topics"], 1)

    def test_quality_badges_and_cross_check_wikis(self):
        mock_sitelinks = {
            "hiwiki": {"title": "प्रकाश-संश्लेषण", "badges": ["Q17437796"]}, # Featured Article
            "enwiki": {"title": "Photosynthesis", "badges": ["Q17437798"]},   # Good Article
            "eswiki": {"title": "Fotosíntesis", "badges": []},
            "frwiki": {"title": "Photosynthèse", "badges": []},
            "dewiki": {"title": "Photosynthese", "badges": []},
            "ruwiki": {"title": "Фотосинтез", "badges": []}
        }
        res = self.sitelinks.resolve(mock_sitelinks, target_lang="hi", fallback_lang="en", cross_lang="es")
        self.assertTrue(res["quality"]["is_high_quality"])
        self.assertEqual(res["quality"]["tier"], "FEATURED")
        self.assertEqual(res["quality"]["badge_name"], "Featured Article")
        self.assertEqual(len(res["compared_wikis"]), 5)
        self.assertIsNotNone(res["quality_highlight"])
        self.assertIn(res["quality_highlight"]["tier"], ["FEATURED", "GOOD"])

    def test_engine_process_with_cross_check(self):
        text = "Unit 1: Physics\nQuantum mechanics"
        result = self._run_with_mocked_wikimedia(
            lambda: self.engine.process_syllabus(
                text,
                target_lang="hi",
                fallback_lang="en",
                cross_lang="es"
            )
        )
        self.assertTrue(result["success"])
        self.assertEqual(result["cross_lang"], "es")
        self.assertEqual(result["cross_lang_name"], "Spanish")
        topic = result["units"][0]["topics"][0]
        self.assertIn("compared_wikis", topic)
        self.assertIn("quality", topic)
        self.assertIn("quality_highlight", topic)
        self.assertGreaterEqual(len(topic["compared_wikis"]), 1)

    def test_translator_and_custom_wiki_codes(self):
        import io
        import json
        import os
        from unittest.mock import patch
        from core.translator import TranslatorService

        trans = TranslatorService()
        if os.environ.get("RUN_LIVE_TESTS") == "1":
            tr = trans.translate_to_english("mecânica quântica", source_lang="pt")
        else:
            fake_payload = json.dumps([[["quantum mechanics", "mecânica quântica"]], None, "pt"]).encode("utf-8")

            class _FakeResp(io.BytesIO):
                def __enter__(self):
                    return self
                def __exit__(self, *args):
                    self.close()

            with patch("urllib.request.urlopen", return_value=_FakeResp(fake_payload)):
                tr = trans.translate_to_english("mecânica quântica", source_lang="pt")

        self.assertIn("quantum", tr["translated"].lower())

        # Test resolution with custom language codes
        mock_sitelinks = {
            "sawiki": {"title": "प्रकाशसंश्लेषणम्"},
            "awawiki": {"title": "प्रकाश-संश्लेषण"},
            "ptwiki": {"title": "Fotossíntese"}
        }
        res = self.sitelinks.resolve(mock_sitelinks, target_lang="sa", fallback_lang="pt", cross_lang="awa")
        self.assertEqual(res["active_lang"], "sa")
        self.assertEqual(res["target_lang_name"], "Sanskrit")

    def test_extra_5_reader_languages_and_unnotified_codes(self):
        # Concept unavailable in target/fallback/cross, available in 4th extra reader language (bho)
        mock_sitelinks = {
            "bhowiki": {"title": "प्रकाश संश्लेषण"},
            "enwiki": {"title": "Photosynthesis"},
        }
        res = self.sitelinks.resolve(
            mock_sitelinks,
            target_lang="awa",
            fallback_lang="sa",
            cross_lang="mai",
            compared_langs=["mag", "anp", "tcy", "bho", "pt"],
        )
        self.assertEqual(res["active_lang"], "bho")
        self.assertEqual(res["status"], "FALLBACK_MATCH")
        self.assertEqual(res["status_text"], "Available in Bhojpuri")
        self.assertIn("awa", self.sitelinks.LANGUAGE_NAMES)
        self.assertIn("anp", self.sitelinks.LANGUAGE_NAMES)
        self.assertIn("tcy", self.sitelinks.LANGUAGE_NAMES)

        # Verify wiki code inputs and 5 extra reader slots exist in frontend HTML
        with open("static/index.html", encoding="utf-8") as f:
            html = f.read()
        for elem_id in ("targetCode", "fallbackCode", "crossCode", "extraLang1", "extraLang5", "wikiLangCodes", "printReportHeader", "inputSectionCard", "scrollTopBtn", "scrollBottomBtn", "tc-views", "tc-sessions"):
            self.assertIn(f'id="{elem_id}"', html)
        self.assertNotIn("badge.php?tool=wikisyllabus", html, "Avoid double-counting views alongside embed.js.php")
        self.assertIn("@media print", html)
        self.assertIn("_isRestoringSettings", html)
        self.assertIn("ws_extra_slots", html)

    def test_parser_strips_parentheticals_and_table_noise(self):
        raw = """
        Unit 1: Electrostatics
        Coulomb's law (force between point charges), Gauss's law (straight wire, infinite sheet), Marks, Click here
        """
        units = self.parser.parse(raw)
        self.assertEqual(len(units), 1)
        self.assertIn("Coulomb's law", units[0]["topics"])
        self.assertIn("Gauss's law", units[0]["topics"])
        self.assertNotIn("Marks", units[0]["topics"])
        self.assertNotIn("Click here", units[0]["topics"])

    def test_url_extractor_ssrf_and_table_parsing(self):
        from core.url_extractor import UrlSyllabusExtractor
        ext = UrlSyllabusExtractor()
        self.assertTrue(ext.is_url_input("https://store.pw.live/blogs/school-exams/cbse-class-12-syllabus"))
        self.assertFalse(ext.is_url_input("Unit 1: Physics\nOhm's law"))
        self.assertFalse(ext._is_safe_public_url("http://127.0.0.1:8000/secret"))
        self.assertFalse(ext._is_safe_public_url("http://localhost/admin"))

        sample_html = """
        <table>
          <tr><th>Unit</th><th>Chapter</th><th>Key Topics</th><th>Marks</th></tr>
          <tr><td>Unit I: Electrostatics</td><td>Chapter 1: Electric Charges</td><td>Coulomb's law, Gauss's law</td><td>16</td></tr>
          <tr><td>Unit II: Optics</td><td>Chapter 9: Ray Optics</td><td>Refraction, Total internal reflection</td><td>14</td></tr>
        </table>
        """
        lines = ext._extract_from_tables(sample_html)
        parsed = self.parser.parse("\n".join(lines))
        self.assertEqual(len(parsed), 2)
        self.assertIn("Coulomb's law", parsed[0]["topics"])
        self.assertIn("Total internal reflection", parsed[1]["topics"])

    def test_frontend_html_js_syntax_and_sync(self):
        import os, re, shutil, subprocess, tempfile
        with open("static/index.html", encoding="utf-8") as f:
            static_html = f.read()
        with open("public/index.html", encoding="utf-8") as f:
            public_html = f.read()
        self.assertEqual(static_html, public_html, "static/index.html and public/index.html must be identical")

        # Validate every inline JS <script> block compiles cleanly
        scripts = re.findall(r"<script(?:\s+[^>]*)?>(.*?)</script>", static_html, flags=re.S | re.I)
        defined_funcs = set(re.findall(r"(?:async\s+)?function\s+([a-zA-Z0-9_]+)\s*\(", static_html))

        # Ensure every inline event handler calls an existing JS function
        for call in re.findall(r'on(?:click|change|input)="([^"]+)"', static_html):
            for fn_name in re.findall(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\s*\(", call):
                if fn_name in ("stopPropagation", "getElementById", "click", "switchMode"):
                    if fn_name == "switchMode":
                        self.assertIn("switchMode", defined_funcs)
                    continue
                if fn_name in ("if",):
                    continue
                self.assertIn(fn_name, defined_funcs, f"Handler calls undefined function: {fn_name}")

        if shutil.which("node"):
            for s in scripts:
                if not s.strip() or '"@context"' in s:
                    continue
                with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
                    tf.write(s)
                    js_path = tf.name
                try:
                    res = subprocess.run(["node", "--check", js_path], capture_output=True, text=True)
                    self.assertEqual(res.returncode, 0, f"JS syntax error in index.html:\n{res.stderr}")
                finally:
                    os.unlink(js_path)

    def test_parser_filters_stopwords_and_city_noise(self):
        raw = """
        Unit 1: Data Science
        of, the, in, a, we, or, Bhopal, Data Science Bhopal, Machine Learning, Indore
        Unit 2: Protected Academic Concepts
        Laws of Thermodynamics, Delhi Sultanate, Treaty of Allahabad, Bhopal disaster, Vitamin A
        """
        units = self.parser.parse(raw)
        self.assertEqual(len(units), 2)
        u1 = units[0]["topics"]
        self.assertIn("Data Science", u1)
        self.assertIn("Machine Learning", u1)
        for blocked in ("of", "the", "in", "a", "we", "or", "Bhopal", "Indore", "Data Science Bhopal"):
            self.assertNotIn(blocked, u1)

        u2 = units[1]["topics"]
        self.assertIn("Laws of Thermodynamics", u2)
        self.assertIn("Delhi Sultanate", u2)
        self.assertIn("Treaty of Allahabad", u2)
        self.assertIn("Bhopal disaster", u2)
        self.assertIn("Vitamin A", u2)

    def test_parser_clean_keyword_extraction(self):
        messy = """
        Unit 7: Organic Chemistry
        Alcohols: Nomenclature, uses, methods of preparation, physical and chemical properties.
        Phenols: Nomenclature, acidic nature, uses of phenols.Ethers: Nomenclature, uses.
        Proteins -Elementary idea of -amino acids, Hormones -Elementary idea excluding structure,
        Uses and environmental effects of -dichloromethane, Concept of collision theory,
        Coordination compounds -Introduction, Magnetic field concept
        """
        units = self.parser.parse(messy)
        self.assertEqual(len(units), 1)
        topics = units[0]["topics"]
        for expected in ("Alcohols", "Phenols", "Ethers", "Proteins", "amino acids", "Hormones", "dichloromethane", "collision theory", "Coordination compounds", "Magnetic field"):
            self.assertIn(expected, topics)
        for noisy in ("uses", "Nomenclature", "methods of preparation", "physical and chemical properties", "Uses and environmental effects", "excluding structure", "uses of phenols"):
            self.assertNotIn(noisy, topics)

    def test_compound_of_phrases_preserved_and_resolved(self):
        from unittest.mock import patch

        raw = "Unit 1: Core Concepts\nTheory of dynamics, Laws of thermodynamics, Theory of probability, of, and, in, for, a"
        units = self.parser.parse(raw)
        self.assertEqual(len(units), 1)
        self.assertEqual(
            units[0]["topics"],
            ["Theory of dynamics", "Laws of thermodynamics", "Theory of probability"],
        )

        # Verify weak fuzzy hit for "Theory of dynamics" upgrades cleanly via Wikidata core domain (Q128030)
        weak_wp = {
            "query": {
                "pages": {
                    "1": {
                        "title": "Supersymmetric theory of stochastic dynamics",
                        "index": 0,
                        "description": "Theory of stochastic partial differential equations",
                        "pageprops": {"wikibase_item": "Q30325015"},
                    }
                }
            }
        }
        core_wb = {
            "search": [
                {
                    "id": "Q128030",
                    "label": "dynamics",
                    "description": "branch of mechanics studying forces and their effect on motion",
                }
            ]
        }

        def fake_fetch(url, params=None):
            if "wikidata.org" in url:
                return core_wb
            return weak_wp

        with patch.object(self.wikidata, "_fetch_json", side_effect=fake_fetch):
            ent = self.wikidata.search_entity("Theory of dynamics", language="en")
        self.assertIsNotNone(ent)
        self.assertEqual(ent["id"], "Q128030")

    def test_http_security_and_path_traversal(self):
        import json
        import threading
        import urllib.error
        import urllib.request
        from http.server import ThreadingHTTPServer
        from app import WikiSyllabusHandler, STATIC_DIR
        from core.http_utils import (
            parse_content_length,
            parse_process_payload,
            resolve_safe_static_path,
            sanitize_lang_code,
        )

        self.assertIsNone(resolve_safe_static_path(STATIC_DIR, "/../app.py"))
        self.assertIsNone(resolve_safe_static_path(STATIC_DIR, "/%2e%2e/app.py"))
        self.assertIsNotNone(resolve_safe_static_path(STATIC_DIR, "/index.html"))

        self.assertEqual(parse_content_length("bad")[:2], (False, 400))
        self.assertEqual(parse_content_length("-10")[:2], (False, 400))
        self.assertEqual(parse_content_length(str(600 * 1024))[:2], (False, 413))
        self.assertEqual(sanitize_lang_code("hi;rm -rf", "en"), "en")
        self.assertEqual(sanitize_lang_code("AWA", "en"), "awa")
        self.assertEqual(parse_process_payload(b"{not-json")[:2], (False, 400))

        srv = ThreadingHTTPServer(("127.0.0.1", 0), WikiSyllabusHandler)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                self.assertEqual(resp.headers.get("X-Content-Type-Options"), "nosniff")
                self.assertEqual(resp.headers.get("X-Frame-Options"), "SAMEORIGIN")
                body = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(body.get("status"), "healthy")

            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/..%2Fapp.py", timeout=3)
            self.assertEqual(ctx.exception.code, 404)
            ctx.exception.close()

            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/process",
                data=b"{bad-json",
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as post_ctx:
                urllib.request.urlopen(req, timeout=3)
            self.assertEqual(post_ctx.exception.code, 400)
            post_ctx.exception.close()
        finally:
            srv.shutdown()
            srv.server_close()

    def test_pdf_upload_and_xss_escaping_in_frontend(self):
        with open("static/index.html", encoding="utf-8") as f:
            html = f.read()
        self.assertIn("pdf.min.js", html)
        self.assertIn("handlePdfFile", html)
        self.assertIn('.pdf,application/pdf', html)
        self.assertIn("function escapeHtml(", html)
        self.assertIn("function safeHref(", html)
        self.assertIn('id="previewHeaderLabel"', html)
        self.assertIn('id="paginationTopBar"', html)
        self.assertIn('id="paginationBottomBar"', html)
        self.assertIn('id="scanDoneBanner"', html)
        self.assertIn('id="scanDoneMessage"', html)
        self.assertIn('id="betaNoticeBanner"', html)
        self.assertIn('id="academicDisclaimer"', html)
        self.assertIn("function showScanDoneMessage(", html)
        self.assertIn("function goToSyllabusPage(", html)
        self.assertIn("function loadAllSyllabusPages(", html)

    def test_engine_and_http_pagination(self):
        import json
        from core.http_utils import parse_process_payload

        ok, status, parsed = parse_process_payload(
            json.dumps({"syllabus": "Photosynthesis, Entropy", "page": 3, "page_size": 10}).encode("utf-8")
        )
        self.assertTrue(ok)
        self.assertEqual(status, 200)
        self.assertEqual(parsed["page"], 3)
        self.assertEqual(parsed["page_size"], 10)

        # Build a syllabus with 7 known topics and paginate at page_size=5
        raw = "Unit 1: Mixed Science\nPhotosynthesis, Mitosis, Osmosis, Gravity, Entropy, Electron, Proton"
        p1 = self._run_with_mocked_wikimedia(
            lambda: self.engine.process_syllabus(raw, target_lang="en", page=1, page_size=5)
        )
        p2 = self._run_with_mocked_wikimedia(
            lambda: self.engine.process_syllabus(raw, target_lang="en", page=2, page_size=5)
        )

        self.assertTrue(p1["success"])
        self.assertEqual(p1["pagination"]["page"], 1)
        self.assertEqual(p1["pagination"]["total_pages"], 2)
        self.assertEqual(p1["pagination"]["total_topics"], 7)
        self.assertEqual(p1["pagination"]["start_index"], 1)
        self.assertEqual(p1["pagination"]["end_index"], 5)
        self.assertTrue(p1["pagination"]["has_next"])
        self.assertFalse(p1["pagination"]["has_prev"])
        self.assertEqual(len(p1["units"][0]["topics"]), 5)

        self.assertTrue(p2["success"])
        self.assertEqual(p2["pagination"]["page"], 2)
        self.assertEqual(p2["pagination"]["start_index"], 6)
        self.assertEqual(p2["pagination"]["end_index"], 7)
        self.assertFalse(p2["pagination"]["has_next"])
        self.assertTrue(p2["pagination"]["has_prev"])
        self.assertEqual([t["query_topic"] for t in p2["units"][0]["topics"]], ["Electron", "Proton"])

    def test_wsgi_application_callable(self):
        import io
        import json
        from wsgiref.util import setup_testing_defaults
        from app import app as wsgi_app

        captured = {}

        def fake_start_response(status, headers):
            captured["status"] = status
            captured["headers"] = dict(headers)

        # Health endpoint via WSGI (Toolforge uWSGI / Gunicorn & Vercel rewrite path)
        for health_path in ("/api/health", "/api/health.py"):
            env = {"REQUEST_METHOD": "GET", "PATH_INFO": health_path}
            setup_testing_defaults(env)
            body = b"".join(wsgi_app(env, fake_start_response))
            self.assertEqual(captured["status"], "200 OK")
            self.assertEqual(captured["headers"].get("X-Content-Type-Options"), "nosniff")
            self.assertEqual(json.loads(body.decode("utf-8")).get("status"), "healthy")

        # Path traversal attempt via WSGI
        env_trav = {"REQUEST_METHOD": "GET", "PATH_INFO": "/../app.py"}
        setup_testing_defaults(env_trav)
        wsgi_app(env_trav, fake_start_response)
        self.assertEqual(captured["status"], "404 Not Found")

        # Malformed JSON via POST /api/process and /api/process.py (Vercel rewrite path)
        bad_bytes = b"{bad-json"
        for proc_path in ("/api/process", "/api/process.py"):
            env_post = {
                "REQUEST_METHOD": "POST",
                "PATH_INFO": proc_path,
                "CONTENT_LENGTH": str(len(bad_bytes)),
                "wsgi.input": io.BytesIO(bad_bytes),
            }
            setup_testing_defaults(env_post)
            wsgi_app(env_post, fake_start_response)
            self.assertEqual(captured["status"], "400 Bad Request")

if __name__ == "__main__":
    unittest.main()
