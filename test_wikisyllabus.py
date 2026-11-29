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

if __name__ == "__main__":
    unittest.main()
