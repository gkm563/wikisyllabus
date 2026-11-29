"""
Main WikiSyllabus Processing Engine
Orchestrates parser, Wikidata QID resolver, sitelink mapper, and summary fetcher.
"""

from typing import List, Dict, Any
from concurrent.futures import ThreadPoolExecutor
from .parser import SyllabusParser
from .wikidata import WikidataResolver
from .sitelinks import SitelinkResolver
from .summary import WikimediaSummaryFetcher

class WikiSyllabusEngine:
    def __init__(self):
        self.parser = SyllabusParser()
        self.wikidata = WikidataResolver()
        self.sitelinks = SitelinkResolver()
        self.summary_fetcher = WikimediaSummaryFetcher()

    def _resolve_single_topic(self, topic_name: str, target_lang: str, fallback_lang: str) -> Dict[str, Any]:
        """
        Resolves a single syllabus topic to Wikidata entity, sitelinks, and rich summary.
        """
        topic_info = {
            "query_topic": topic_name,
            "qid": None,
            "wikidata_label": None,
            "wikidata_desc": None,
            "wikidata_url": None,
            "status": "NOT_FOUND",
            "status_text": "Not matched in Wikidata",
            "badge_class": "badge-danger",
            "is_fallback": False,
            "article": None,
            "wikibooks": None,
            "wikiversity": None,
            "wiktionary": None,
            "commons": None
        }

        # Step 1: Resolve Wikidata QID
        entity = self.wikidata.search_entity(topic_name, language=target_lang)
        if not entity and target_lang != fallback_lang:
            entity = self.wikidata.search_entity(topic_name, language=fallback_lang)

        if entity:
            qid = entity["id"]
            topic_info["qid"] = qid
            topic_info["wikidata_label"] = entity["label"]
            topic_info["wikidata_desc"] = entity["description"]
            topic_info["wikidata_url"] = f"https://www.wikidata.org/wiki/{qid}"

            # Step 2: Get Sitelinks across Wikimedia
            sitelinks = self.wikidata.get_entity_sitelinks(qid)

            # Step 3: Multilingual Sitelink Resolution with Fallback
            resolved = self.sitelinks.resolve(sitelinks, target_lang=target_lang, fallback_lang=fallback_lang)
            topic_info["status"] = resolved["status"]
            topic_info["status_text"] = resolved["status_text"]
            topic_info["badge_class"] = resolved["badge_class"]
            topic_info["is_fallback"] = resolved["is_fallback"]
            topic_info["wikibooks"] = resolved["wikibooks"]
            topic_info["wikiversity"] = resolved["wikiversity"]
            topic_info["wiktionary"] = resolved["wiktionary"]
            topic_info["commons"] = resolved["commons"]

            # Step 4: Fetch Rich Page Summary if article exists
            if resolved["article_title"] and resolved["active_lang"]:
                summary = self.summary_fetcher.fetch_summary(
                    title=resolved["article_title"],
                    lang=resolved["active_lang"]
                )
                topic_info["article"] = summary

        return topic_info

    def process_syllabus(self, raw_text: str, target_lang: str = "hi", fallback_lang: str = "en") -> Dict[str, Any]:
        """
        Processes a raw academic syllabus and generates a mapped Wikimedia pathway.
        Uses concurrent thread pool to resolve topics in parallel for maximum speed.
        """
        units = self.parser.parse(raw_text)
        if not units:
            return {
                "success": False,
                "error": "No recognizable units or topics found in the syllabus text.",
                "units": []
            }

        # Collect unique topics for high-speed parallel resolution (bounded for safety)
        unique_topic_names = list(dict.fromkeys(
            t for unit in units for t in unit["topics"]
        ))[:60]

        # Parallel resolution across Wikimedia APIs with load handling
        topic_cache: Dict[str, Dict[str, Any]] = {}
        worker_count = min(8, max(1, len(unique_topic_names)))
        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            future_to_topic = {
                executor.submit(self._resolve_single_topic, name, target_lang, fallback_lang): name
                for name in unique_topic_names
            }
            for future in future_to_topic:
                t_name = future_to_topic[future]
                try:
                    topic_cache[t_name] = future.result(timeout=10)
                except Exception:
                    topic_cache[t_name] = {
                        "query_topic": t_name,
                        "qid": None,
                        "wikidata_label": None,
                        "wikidata_desc": None,
                        "wikidata_url": None,
                        "status": "NOT_FOUND",
                        "status_text": "Failed to resolve",
                        "badge_class": "badge-danger",
                        "is_fallback": False,
                        "article": None,
                        "wikibooks": None,
                        "wikiversity": None,
                        "wiktionary": None,
                        "commons": None
                    }

        processed_units = []
        total_topics = 0
        exact_matches = 0
        fallback_matches = 0
        missing_count = 0

        for unit in units:
            unit_title = unit["unit_title"]
            topics_data = []

            for topic_name in unit["topics"]:
                total_topics += 1
                topic_info = topic_cache.get(topic_name) or self._resolve_single_topic(topic_name, target_lang, fallback_lang)

                if topic_info["status"] == "EXACT_MATCH":
                    exact_matches += 1
                elif topic_info["status"] == "FALLBACK_MATCH":
                    fallback_matches += 1
                else:
                    missing_count += 1

                topics_data.append(topic_info)

            processed_units.append({
                "unit_title": unit_title,
                "topics": topics_data
            })

        return {
            "success": True,
            "target_lang": target_lang,
            "fallback_lang": fallback_lang,
            "stats": {
                "total_topics": total_topics,
                "exact_matches": exact_matches,
                "fallback_matches": fallback_matches,
                "missing_count": missing_count,
                "coverage_pct": round(((exact_matches + fallback_matches) / total_topics * 100), 1) if total_topics else 0
            },
            "units": processed_units
        }
