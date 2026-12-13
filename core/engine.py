"""
WikiSyllabus Core Orchestration Engine
Coordinates URL syllabus extraction, syllabus parsing, 3-stage batched Wikidata
reconciliation, sitelink resolution, peer-reviewed quality assessments, and
batched MediaWiki summary retrieval.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
import time
from typing import Dict, Any, List, Optional

from core.parser import SyllabusParser
from core.wikidata import WikidataResolver
from core.sitelinks import SitelinkResolver
from core.summary import WikimediaSummaryFetcher
from core.translator import TranslatorService
from core.url_extractor import UrlSyllabusExtractor
from core.http_utils import sanitize_lang_code


class WikiSyllabusEngine:
    MAX_TOPICS = 30
    SISTER_WIKI_PREFIXES = ("wikibooks", "wikiversity", "wiktionary", "wikiquote", "wikisource", "wikinews", "wikivoyage")
    SPECIAL_WIKIS = {"commonswiki", "specieswiki", "wikidatawiki", "metawiki", "mediawikiwiki", "incubatorwiki", "outreachwiki"}

    def __init__(self):
        self.parser = SyllabusParser()
        self.wikidata = WikidataResolver()
        self.sitelinks = SitelinkResolver()
        self.summary_fetcher = WikimediaSummaryFetcher()
        self.translator = TranslatorService()
        self.url_extractor = UrlSyllabusExtractor()

    @classmethod
    def _has_wikipedia_sitelink(cls, sitelinks: Dict[str, Any]) -> bool:
        for key in sitelinks:
            if not key.endswith("wiki") or key in cls.SPECIAL_WIKIS:
                continue
            if any(prefix in key for prefix in cls.SISTER_WIKI_PREFIXES):
                continue
            return True
        return False

    @staticmethod
    def _empty_topic_info(topic_name: str, status_text: str = "Not matched in Wikidata") -> Dict[str, Any]:
        return {
            "query_topic": topic_name,
            "pivot_english": None,
            "qid": None,
            "wikidata_label": None,
            "wikidata_desc": None,
            "wikidata_url": None,
            "status": "NOT_FOUND",
            "status_text": status_text,
            "badge_class": "badge-danger",
            "is_fallback": False,
            "quality": {"is_high_quality": False, "tier": "STANDARD", "badge_name": "Standard Article", "icon": "📄"},
            "compared_wikis": [],
            "quality_highlight": None,
            "article": None,
            "wikibooks": None,
            "wikiversity": None,
            "wiktionary": None,
            "commons": None,
        }

    def _find_entity_for_topic(
        self,
        topic_name: str,
        target_lang: str,
        fallback_lang: str,
        use_pivot: bool,
    ) -> Dict[str, Any]:
        """Stage 1 helper: resolves a topic string to a candidate Wikidata entity."""
        norm_topic = self.wikidata._normalize_typography(topic_name)
        entity = self.wikidata.search_entity(norm_topic, language=target_lang)
        if not entity and fallback_lang not in (target_lang, "en"):
            entity = self.wikidata.search_entity(norm_topic, language=fallback_lang)

        pivot_english = None
        should_pivot = (
            use_pivot
            and target_lang != "en"
            and (not norm_topic.isascii() or target_lang.lower() not in self.wikidata.NON_LATIN_LANGS)
        )
        if not entity and should_pivot:
            trans_res = self.translator.translate_to_english(norm_topic, source_lang=target_lang)
            if trans_res.get("used_pivot") and trans_res.get("translated"):
                pivot_term = trans_res["translated"]
                entity = self.wikidata.search_entity(pivot_term, language="en")
                if entity:
                    pivot_english = pivot_term

        return {"entity": entity, "pivot_english": pivot_english}

    def _assemble_topic_info(
        self,
        topic_name: str,
        entity: Optional[Dict[str, Any]],
        pivot_english: Optional[str],
        sitelinks: Dict[str, Any],
        target_lang: str,
        fallback_lang: str,
        cross_lang: str,
        compared_langs: Optional[List[str]],
        summary_lookup: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Assembles the final response dict for a resolved topic."""
        topic_info = self._empty_topic_info(topic_name)
        topic_info["pivot_english"] = pivot_english
        if not entity:
            return topic_info

        qid = entity["id"]
        topic_info["qid"] = qid
        topic_info["wikidata_label"] = entity["label"]
        topic_info["wikidata_desc"] = entity["description"]
        topic_info["wikidata_url"] = f"https://www.wikidata.org/wiki/{qid}"

        resolved = self.sitelinks.resolve(
            sitelinks,
            target_lang=target_lang,
            fallback_lang=fallback_lang,
            cross_lang=cross_lang,
            compared_langs=compared_langs,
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

        if resolved["article_title"] and resolved["active_lang"]:
            key = f"{resolved['active_lang']}:{resolved['article_title']}"
            if summary_lookup is not None and key in summary_lookup:
                topic_info["article"] = summary_lookup[key]
            else:
                topic_info["article"] = self.summary_fetcher.fetch_summary(
                    title=resolved["article_title"],
                    lang=resolved["active_lang"],
                )
        elif topic_info["wikidata_desc"]:
            topic_info["article"] = {
                "title": topic_info["wikidata_label"] or topic_name,
                "display_title": topic_info["wikidata_label"] or topic_name,
                "extract": f"{topic_info['wikidata_label'] or topic_name}: {topic_info['wikidata_desc']}",
                "description": "Wikidata Reference Definition",
                "page_url": topic_info["wikidata_url"],
                "thumbnail_url": None,
            }

        return topic_info

    def _resolve_single_topic(
        self,
        topic_name: str,
        target_lang: str = "hi",
        fallback_lang: str = "en",
        cross_lang: str = "es",
        compared_langs: Optional[List[str]] = None,
        use_pivot: bool = True
    ) -> Dict[str, Any]:
        """Resolves a single topic end-to-end (convenience method)."""
        found = self._find_entity_for_topic(topic_name, target_lang, fallback_lang, use_pivot)
        entity = found["entity"]
        sitelinks = self.wikidata.get_entity_sitelinks(entity["id"]) if entity else {}
        return self._assemble_topic_info(
            topic_name, entity, found["pivot_english"], sitelinks,
            target_lang, fallback_lang, cross_lang, compared_langs,
        )

    def process_syllabus(
        self,
        raw_text: str,
        target_lang: str = "hi",
        fallback_lang: str = "en",
        cross_lang: str = "es",
        compared_langs: Optional[List[str]] = None,
        use_pivot: bool = True,
        page: int = 1,
        page_size: int = 30
    ) -> Dict[str, Any]:
        """
        Processes raw syllabus text or a webpage URL into a mapped Wikimedia pathway
        using a 3-stage batched paginated pipeline for sub-5s serverless execution.
        """
        target_lang = sanitize_lang_code(target_lang, default="en")
        fallback_lang = sanitize_lang_code(fallback_lang, default="en")
        cross_lang = sanitize_lang_code(cross_lang, default="es")
        if compared_langs:
            sanitized_compared = []
            for code in compared_langs[:10]:
                clean_code = sanitize_lang_code(code, default="")
                if clean_code and clean_code not in sanitized_compared:
                    sanitized_compared.append(clean_code)
            compared_langs = sanitized_compared

        source_url: Optional[str] = None
        source_title: Optional[str] = None

        if self.url_extractor.is_url_input(raw_text):
            url_res = self.url_extractor.extract_from_url(raw_text)
            if not url_res["success"]:
                return {
                    "success": False,
                    "error": url_res["error"] or "Could not extract syllabus from the provided URL.",
                    "units": [],
                }
            source_url = url_res["url"]
            source_title = url_res["title"]
            raw_text = url_res["text"]

        units = self.parser.parse(raw_text)
        if not units:
            return {
                "success": False,
                "error": "No recognizable units or topics found in the syllabus text.",
                "units": [],
            }

        # Deduplicate and paginate unique topics so every topic is accessible without serverless timeouts
        all_unique = list(dict.fromkeys(t for unit in units for t in unit["topics"]))
        total_detected = len(all_unique)
        safe_page_size = max(5, min(50, int(page_size or self.MAX_TOPICS)))
        total_pages = max(1, (total_detected + safe_page_size - 1) // safe_page_size)
        current_page = max(1, min(int(page or 1), total_pages))
        start_idx = (current_page - 1) * safe_page_size
        end_idx = min(start_idx + safe_page_size, total_detected)

        truncated_from = total_detected if total_detected > safe_page_size else None
        unique_topic_names = all_unique[start_idx:end_idx]
        allowed_set = set(unique_topic_names)

        # Stage 0: Fast batch title + redirect lookup (resolves ~70%+ of topics in 1-2 calls)
        entity_map: Dict[str, Dict[str, Any]] = {}
        ascii_topics = [t for t in unique_topic_names if self.wikidata._normalize_typography(t).isascii()]
        non_ascii_topics = [t for t in unique_topic_names if not self.wikidata._normalize_typography(t).isascii()]

        if ascii_topics:
            if target_lang.lower() not in self.wikidata.NON_LATIN_LANGS and target_lang.lower() != "en":
                matched = self.wikidata.batch_lookup_wikipedia_titles(ascii_topics, language=target_lang)
                for t, ent in matched.items():
                    entity_map[t] = {"entity": ent, "pivot_english": None}
                leftover_ascii = [t for t in ascii_topics if t not in entity_map]
                if leftover_ascii:
                    matched_en = self.wikidata.batch_lookup_wikipedia_titles(leftover_ascii, language="en")
                    for t, ent in matched_en.items():
                        entity_map[t] = {"entity": ent, "pivot_english": None}
            else:
                matched_en = self.wikidata.batch_lookup_wikipedia_titles(ascii_topics, language="en")
                for t, ent in matched_en.items():
                    entity_map[t] = {"entity": ent, "pivot_english": None}

        if non_ascii_topics:
            matched_native = self.wikidata.batch_lookup_wikipedia_titles(non_ascii_topics, language=target_lang)
            for t, ent in matched_native.items():
                entity_map[t] = {"entity": ent, "pivot_english": None}

        # Stage 1: Polite parallel search ONLY for topics not matched in Stage 0
        remaining_topics = [t for t in unique_topic_names if t not in entity_map]
        if remaining_topics:
            worker_count = min(10, len(remaining_topics))
            deadline = time.monotonic() + 5.0

            with ThreadPoolExecutor(max_workers=worker_count) as executor:
                future_to_topic = {
                    executor.submit(
                        self._find_entity_for_topic, name, target_lang, fallback_lang, use_pivot
                    ): name
                    for name in remaining_topics
                }
                for future in as_completed(future_to_topic):
                    t_name = future_to_topic[future]
                    remaining = max(0.3, deadline - time.monotonic())
                    try:
                        entity_map[t_name] = future.result(timeout=min(4.0, remaining))
                    except Exception:
                        entity_map[t_name] = {"entity": None, "pivot_english": None}

        # Stage 2: Batch-fetch all Wikidata sitelinks & Quality badges in ONE API call
        qids = [
            info["entity"]["id"]
            for info in entity_map.values()
            if info.get("entity") and info["entity"].get("id")
        ]
        sitelinks_by_qid = self.wikidata.get_entities_sitelinks_batch(qids)

        # Stage 3: Locally resolve active language sitelinks and batch-fetch article summaries
        resolved_by_topic: Dict[str, Dict[str, Any]] = {}
        summary_requests: List[Dict[str, str]] = []
        for t_name in unique_topic_names:
            found = entity_map.get(t_name, {})
            entity = found.get("entity")
            if not entity:
                continue
            sitelinks = sitelinks_by_qid.get(entity["id"], {})
            resolved = self.sitelinks.resolve(
                sitelinks,
                target_lang=target_lang,
                fallback_lang=fallback_lang,
                cross_lang=cross_lang,
                compared_langs=compared_langs,
            )
            resolved_by_topic[t_name] = resolved
            if resolved["article_title"] and resolved["active_lang"]:
                summary_requests.append({
                    "title": resolved["article_title"],
                    "lang": resolved["active_lang"],
                })

        summary_lookup = self.summary_fetcher.fetch_summaries_batch(summary_requests)

        # Assemble final cached topic payloads
        topic_cache: Dict[str, Dict[str, Any]] = {}
        for t_name in unique_topic_names:
            found = entity_map.get(t_name, {})
            entity = found.get("entity")
            sitelinks = sitelinks_by_qid.get(entity["id"], {}) if entity else {}
            topic_cache[t_name] = self._assemble_topic_info(
                t_name,
                entity,
                found.get("pivot_english"),
                sitelinks,
                target_lang,
                fallback_lang,
                cross_lang,
                compared_langs,
                summary_lookup=summary_lookup,
            )

        processed_units = []
        total_topics = 0
        exact_matches = 0
        fallback_matches = 0
        missing_count = 0

        for unit in units:
            unit_title = unit["unit_title"]
            topics_data = []

            for topic_name in unit["topics"]:
                if topic_name not in allowed_set:
                    continue
                total_topics += 1
                topic_info = topic_cache.get(topic_name) or self._empty_topic_info(topic_name)

                if topic_info["status"] == "EXACT_MATCH":
                    exact_matches += 1
                elif topic_info["status"] == "FALLBACK_MATCH":
                    fallback_matches += 1
                else:
                    missing_count += 1

                topics_data.append(topic_info)

            if topics_data:
                processed_units.append({
                    "unit_title": unit_title,
                    "topics": topics_data,
                })

        target_name = self.sitelinks.LANGUAGE_NAMES.get(target_lang, target_lang.upper())
        fallback_name = self.sitelinks.LANGUAGE_NAMES.get(fallback_lang, fallback_lang.upper())
        cross_name = self.sitelinks.LANGUAGE_NAMES.get(cross_lang, cross_lang.upper())
        articles_available = exact_matches + fallback_matches

        return {
            "success": True,
            "source_url": source_url,
            "source_title": source_title,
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
                "total_detected": total_detected,
                "exact_matches": exact_matches,
                "fallback_matches": fallback_matches,
                "articles_available": articles_available,
                "missing_count": missing_count,
                "coverage_pct": round((articles_available / total_topics * 100), 1) if total_topics else 0,
                "truncated_from": truncated_from,
                "page": current_page,
                "page_size": safe_page_size,
                "total_pages": total_pages,
            },
            "pagination": {
                "page": current_page,
                "page_size": safe_page_size,
                "total_topics": total_detected,
                "total_pages": total_pages,
                "start_index": start_idx + 1 if total_detected else 0,
                "end_index": end_idx,
                "has_prev": current_page > 1,
                "has_next": current_page < total_pages,
            },
            "units": processed_units,
        }
