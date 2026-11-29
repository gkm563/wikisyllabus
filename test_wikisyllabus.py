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

    def test_sitelink_exact_match(self):
        mock_sitelinks = {
            "enwiki": {"title": "Photosynthesis"},
            "hiwiki": {"title": "प्रकाश-संश्लेषण"},
            "enwiktionary": {"title": "photosynthesis"}
        }
        res = self.sitelinks.resolve(mock_sitelinks, target_lang="hi", fallback_lang="en")
        self.assertEqual(res["status"], "EXACT_MATCH")
        self.assertEqual(res["active_lang"], "hi")
        self.assertEqual(res["article_title"], "प्रकाश-संश्लेषण")
        self.assertFalse(res["is_fallback"])
        self.assertIsNotNone(res["wiktionary"])
        self.assertEqual(res["wiktionary"]["title"], "photosynthesis")

    def test_sitelink_fallback_match(self):
        mock_sitelinks = {
            "enwiki": {"title": "Perlin noise"}
        }
        res = self.sitelinks.resolve(mock_sitelinks, target_lang="hi", fallback_lang="en")
        self.assertEqual(res["status"], "FALLBACK_MATCH")
        self.assertEqual(res["active_lang"], "en")
        self.assertEqual(res["article_title"], "Perlin noise")
        self.assertTrue(res["is_fallback"])

    def test_sitelink_no_article(self):
        mock_sitelinks = {
            "dewiki": {"title": "SomeGermanTopic"}
        }
        res = self.sitelinks.resolve(mock_sitelinks, target_lang="hi", fallback_lang="en")
        self.assertEqual(res["status"], "NO_ARTICLE")

    def test_wikidata_search_entity(self):
        entity = self.wikidata.search_entity("Photosynthesis", language="en")
        self.assertIsNotNone(entity)
        self.assertEqual(entity["id"], "Q11982")

    def test_end_to_end_engine(self):
        syllabus = """
        Unit 1: Biology Fundamentals
        Photosynthesis, DNA replication
        """
        res = self.engine.process_syllabus(syllabus, target_lang="hi", fallback_lang="en")
        self.assertTrue(res["success"])
        self.assertEqual(len(res["units"]), 1)
        self.assertEqual(len(res["units"][0]["topics"]), 2)
        topic1 = res["units"][0]["topics"][0]
        self.assertEqual(topic1["qid"], "Q11982")
        self.assertIsNotNone(topic1["article"])

if __name__ == '__main__':
    unittest.main()
