"""
WikiSyllabus Core Orchestration Engine
Coordinates syllabus parsing, parallel Wikidata reconciliation, sitelink resolution,
peer-reviewed quality assessments, and MediaWiki article retrieval with bounded thread pools.
"""

from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Any, List, Optional

from core.parser import SyllabusParser
from core.wikidata import WikidataResolver
from core.sitelinks import SitelinkResolver
from core.summary import WikimediaSummaryFetcher
from core.translator import TranslatorService


class WikiSyllabusEngine:
    def __init__(self):
        self.parser = SyllabusParser()
        self.wikidata = WikidataResolver()
        self.sitelinks = SitelinkResolver()
        self.summary_fetcher = WikimediaSummaryFetcher()
        self.translator = TranslatorService()

    def _resolve_single_topic(
        self,
        topic_name: str,
        target_lang: str = "hi",
        fallback_lang: str = "en",
        cross_lang: str = "es",
        compared_langs: Optional[List[str]] = None,
        use_pivot: bool = True
    ) -> Dict[str, Any]:
        """
        Resolves a single topic against Wikidata and determines multilingual Wikipedia
        resources, 5-language cross-checks, and peer-reviewed quality ratings.
        Supports English-pivot translation for low-resource or non-English curricula.
        """
        topic_info: Dict[str, Any] = {
            "query_topic": topic_name,
            "pivot_english": None,
            "qid": None,
            "wikidata_label": None,
            "wikidata_desc": None,
            "wikidata_url": None,
            "status": "NOT_FOUND",
            "status_text": "Not matched in Wikidata",
            "badge_class": "badge-danger",
            "is_fallback": False,
            "quality": {"is_high_quality": False, "tier": "STANDARD", "badge_name": "Standard Article", "icon": "📄"},
            "compared_wikis": [],
            "quality_highlight": None,
            "article": None,
            "wikibooks": None,
            "wikiversity": None,
            "wiktionary": None,
            "commons": None
        }

        # Step 1: Resolve Wikidata QID (try target lang, fallback lang, cross lang, then English)
        entity = self.wikidata.search_entity(topic_name, language=target_lang)
        if not entity and target_lang != fallback_lang:
            entity = self.wikidata.search_entity(topic_name, language=fallback_lang)
        if not entity and target_lang != cross_lang and fallback_lang != cross_lang:
            entity = self.wikidata.search_entity(topic_name, language=cross_lang)
        if not entity and target_lang != "en" and fallback_lang != "en" and cross_lang != "en":
            entity = self.wikidata.search_entity(topic_name, language="en")

        # Step 1b: English Pivot Translation (if entity not found or pivot requested)
        if (not entity or use_pivot) and target_lang != "en":
            trans_res = self.translator.translate_to_english(topic_name, source_lang=target_lang)
            if trans_res.get("used_pivot") and trans_res.get("translated"):
                pivot_term = trans_res["translated"]
                if not entity:
                    entity = self.wikidata.search_entity(pivot_term, language="en")
                if entity:
                    topic_info["pivot_english"] = pivot_term

        if entity:
            qid = entity["id"]
            topic_info["qid"] = qid
            topic_info["wikidata_label"] = entity["label"]
            topic_info["wikidata_desc"] = entity["description"]
            topic_info["wikidata_url"] = f"https://www.wikidata.org/wiki/{qid}"

            # Step 2: Get Sitelinks across Wikimedia
            sitelinks = self.wikidata.get_entity_sitelinks(qid)

            # Step 3: Multilingual Sitelink Resolution with Quality & 5-Wiki Cross-Checking
            resolved = self.sitelinks.resolve(
                sitelinks,
                target_lang=target_lang,
                fallback_lang=fallback_lang,
                cross_lang=cross_lang,
                compared_langs=compared_langs
            )
            topic_info["status"] = resolved["status"]
            topic_info["status_text"] = resolved["status_text"]
            topic_info["badge_class"] = resolved["badge_class"]
            topic_info["is_fallback"] = resolved["is_fallback"]
            topic_info["quality"] = resolved["quality"]
            topic_info["compared_wikis"] = resolved["compared_wikis"]
            topic_info["quality_highlight"] = resolved["quality_highlight"]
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
            elif topic_info["wikidata_desc"]:
                # Provide definition from Wikidata so reader always has study reference
                topic_info["article"] = {
                    "title": topic_info["wikidata_label"] or topic_name,
                    "display_title": topic_info["wikidata_label"] or topic_name,
                    "extract": f"{topic_info['wikidata_label'] or topic_name}: {topic_info['wikidata_desc']}",
                    "description": "Wikidata Reference Definition",
                    "page_url": topic_info["wikidata_url"],
                    "thumbnail_url": None
                }

        return topic_info

    def process_syllabus(
        self,
        raw_text: str,
        target_lang: str = "hi",
        fallback_lang: str = "en",
        cross_lang: str = "es",
        compared_langs: Optional[List[str]] = None,
        use_pivot: bool = True
    ) -> Dict[str, Any]:
        """
        Processes a raw academic syllabus and generates a mapped Wikimedia pathway.
        Uses concurrent thread pool to resolve topics in parallel for maximum speed.
        Supports English-pivot translation and customizable 5-wiki cross-checking.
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
                executor.submit(
                    self._resolve_single_topic,
                    name,
                    target_lang,
                    fallback_lang,
                    cross_lang,
                    compared_langs,
                    use_pivot
                ): name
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
                        "quality": {"is_high_quality": False, "tier": "STANDARD", "badge_name": "Standard Article", "icon": "📄"},
                        "compared_wikis": [],
                        "quality_highlight": None,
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
                topic_info = topic_cache.get(topic_name) or self._resolve_single_topic(
                    topic_name, target_lang, fallback_lang, cross_lang, compared_langs, use_pivot
                )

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

        target_name = self.sitelinks.LANGUAGE_NAMES.get(target_lang, target_lang.upper())
        fallback_name = self.sitelinks.LANGUAGE_NAMES.get(fallback_lang, fallback_lang.upper())
        cross_name = self.sitelinks.LANGUAGE_NAMES.get(cross_lang, cross_lang.upper())
        articles_available = exact_matches + fallback_matches

        return {
            "success": True,
            "target_lang": target_lang,
            "target_lang_name": target_name,
            "fallback_lang": fallback_lang,
            "fallback_lang_name": fallback_name,
            "cross_lang": cross_lang,
            "cross_lang_name": cross_name,
            "compared_langs": compared_langs or [],
            "use_pivot": use_pivot,
            "stats": {
                "total_topics": total_topics,
                "exact_matches": exact_matches,
                "fallback_matches": fallback_matches,
                "articles_available": articles_available,
                "missing_count": missing_count,
                "coverage_pct": round((articles_available / total_topics * 100), 1) if total_topics else 0
            },
            "units": processed_units
        }
