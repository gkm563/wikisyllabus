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
        # Integration test with live Wikidata
        res = self.wikidata.search_entity("Photosynthesis")
        self.assertIsNotNone(res)
        self.assertEqual(res["id"], "Q11982")

    def test_engine_process_pipeline(self):
        text = "Unit 1: Biology\nPhotosynthesis"
        result = self.engine.process_syllabus(text, target_lang="hi", fallback_lang="en")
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
        result = self.engine.process_syllabus(
            text,
            target_lang="hi",
            fallback_lang="en",
            cross_lang="es"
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
        from core.translator import TranslatorService
        trans = TranslatorService()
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

if __name__ == "__main__":
    unittest.main()
