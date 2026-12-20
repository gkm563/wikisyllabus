"""
Wikidata Entity Resolution Module for WikiSyllabus
Resolves academic topics and concepts to canonical Wikidata Q-IDs using:
1. Batch Wikipedia title + redirect resolution (50 titles per HTTP request)
2. Script-aware Wikipedia full-text search with normalized academic phrases
3. Wikidata wbsearchentities fallback for non-ASCII / obscure items
4. Batch Wikidata sitelinks retrieval (50 Q-IDs per HTTP request)
"""

import re
import threading
from typing import Dict, List, Optional, Any

import requests
from requests.adapters import HTTPAdapter


class WikidataResolver:
    WIKIDATA_API = "https://www.wikidata.org/w/api.php"
    USER_AGENT = "WikiSyllabus/1.0 (https://wikisyllabus.toolforge.org; https://meta.wikimedia.org/wiki/WikiSyllabus)"

    NON_LATIN_LANGS = {
        "hi", "mr", "bn", "ta", "te", "kn", "ml", "gu", "pa", "or", "as",
        "ur", "sa", "awa", "bho", "mai", "mag", "anp", "bpy", "new", "sat",
        "doi", "brx", "mni", "tcy", "dty", "pnb", "pi", "bh", "ne", "si",
        "sd", "ks", "kok", "gom",
        "ar", "fa", "ps", "he", "yi", "ru", "uk", "be", "bg", "sr", "mk",
        "kk", "ky", "tg", "mn", "el", "hy", "ka", "zh", "wuu", "yue", "ja",
        "ko", "th", "lo", "km", "my", "am", "ti", "bo", "dv",
    }

    NOISE_DESC_KEYWORDS = (
        "wikimedia disambiguation page",
        "disambiguation page",
        "scientific article",
        "scholarly article",
        "journal article",
        "academic journal article",
        "wikimedia category",
        "wikimedia template",
        "wikimedia list article",
        "family name",
        "given name",
        "surnames",
        "episode of",
    )

    def __init__(self):
        self._cache: Dict[str, Any] = {}
        self._lock = threading.Lock()
        self._local = threading.local()

    def _get_session(self) -> requests.Session:
        sess = getattr(self._local, "session", None)
        if sess is None:
            sess = requests.Session()
            adapter = HTTPAdapter(pool_connections=16, pool_maxsize=16)
            sess.mount("https://", adapter)
            sess.mount("http://", adapter)
            sess.headers.update({"User-Agent": self.USER_AGENT})
            self._local.session = sess
        return sess

    def _fetch_json(self, url: str, params: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        try:
            resp = self._get_session().get(url, params=params, timeout=4.0)
            if resp.status_code == 429:
                return None
            resp.raise_for_status()
            return resp.json()
        except Exception:
            return None

    @classmethod
    def _is_noise_description(cls, desc: str) -> bool:
        if not desc:
            return False
        low = desc.lower()
        return any(noise in low for noise in cls.NOISE_DESC_KEYWORDS)

    @staticmethod
    def _normalize_typography(text: str) -> str:
        """Converts smart quotes/dashes from web blogs into standard ASCII punctuation."""
        return (
            text.replace("\u2019", "'")
            .replace("\u2018", "'")
            .replace("\u201c", '"')
            .replace("\u201d", '"')
            .replace("\u2013", "-")
            .replace("\u2014", "-")
            .strip()
        )

    @classmethod
    def _simplify_phrase(cls, topic: str) -> str:
        """Simplifies verbose syllabus phrasing for cleaner Wikipedia search."""
        cleaned = cls._normalize_typography(topic)
        cleaned = re.sub(
            r"\s+(?:&|and)\s+(?:its\s+)?(?:applications?|uses?|examples?|properties|types)\b.*$",
            "",
            cleaned,
            flags=re.IGNORECASE,
        )
        cleaned = re.sub(
            r"\s+(?:with/without|with or without|due to|between|in terms of)\b.*$",
            "",
            cleaned,
            flags=re.IGNORECASE,
        )
        cleaned = re.sub(
            r"\s+(?:basics|concept|concepts|overview|introduction|qualitative|rules|excluding\s+structure)\s*$",
            "",
            cleaned,
            flags=re.IGNORECASE,
        )
        return cleaned.strip()

    @staticmethod
    def _to_wiki_title_candidate(topic: str) -> str:
        s = topic.strip()
        if not s:
            return s
        return s[0].upper() + s[1:]

    FRAMING_OF_RE = re.compile(
        r"^(?:theor(?:y|ies)|laws?|principles?|fundamentals?|concepts?|elements?|foundations?)\s+of\s+([a-z][a-z\s\-]{2,45})$",
        re.IGNORECASE,
    )

    MEDIA_BOOK_NOISE = (
        "textbook", "monograph", "journal", "studio album", "debut album",
        "video game", "film by", "novel by", "book)", "pseudoscientific",
    )

    def _pick_best_candidate(self, results: List[Dict[str, Any]], topic: str, skip_media: bool = False) -> Optional[Dict[str, Any]]:
        if not results:
            return None
        for item in results:
            desc = item.get("description", "")
            if self._is_noise_description(desc):
                continue
            if skip_media and any(m in desc.lower() for m in self.MEDIA_BOOK_NOISE):
                continue
            return {
                "id": item.get("id"),
                "label": item.get("label", topic),
                "description": desc,
            }
        return None

    def batch_lookup_wikipedia_titles(self, topics: List[str], language: str = "en") -> Dict[str, Dict[str, Any]]:
        """
        Stage 0 fast path: resolves up to 50 titles per HTTP call using
        Wikipedia exact-title + redirect resolution (`action=query&titles=...&redirects=1`),
        checking normalized, simplified, and head variants in the same batch.
        """
        resolved: Dict[str, Dict[str, Any]] = {}
        if not topics or not re.match(r"^[a-z0-9\-]+$", language.lower()):
            return resolved

        pending_topics: List[str] = []
        with self._lock:
            for t in topics:
                key = f"search:{language}:{t.strip().lower()}"
                if key in self._cache and self._cache[key]:
                    resolved[t] = self._cache[key]
                else:
                    pending_topics.append(t)

        if not pending_topics:
            return resolved

        # Build prioritized candidate variants per topic (norm, simplified, singular/head)
        topic_variants: Dict[str, List[str]] = {}
        all_candidates: List[str] = []
        for t in pending_topics:
            norm = self._normalize_typography(t)
            simp = self._simplify_phrase(norm)
            cands = [self._to_wiki_title_candidate(norm)]
            if simp and simp.lower() != norm.lower():
                cands.append(self._to_wiki_title_candidate(simp))
            if " & " in simp or " and " in simp.lower():
                head = re.split(r"\s+(?:&|and)\s+", simp, maxsplit=1, flags=re.IGNORECASE)[0].strip()
                if len(head) >= 3:
                    cands.append(self._to_wiki_title_candidate(head))
            if "/" in simp and "p/n" not in simp.lower():
                slash_head = re.sub(r"/[^\s]+", "", simp).strip()
                if len(slash_head) >= 3:
                    cands.append(self._to_wiki_title_candidate(slash_head))
            m_theory = re.match(r"^theory\s+of\s+([a-z][a-z\s\-]{2,40})$", simp, re.IGNORECASE)
            if m_theory:
                cands.append(self._to_wiki_title_candidate(f"{m_theory.group(1).strip()} theory"))
            # Try singular form for plural phrases like "equipotential surfaces"
            for base in list(cands):
                if base.endswith("s") and len(base) > 5 and not base.endswith(("ss", "us", "is", "cs")):
                    cands.append(base[:-1])
            deduped = list(dict.fromkeys(cands))
            topic_variants[t] = deduped
            all_candidates.extend(deduped)

        unique_cands = list(dict.fromkeys(all_candidates))
        wp_api = f"https://{language}.wikipedia.org/w/api.php"
        page_by_title: Dict[str, Dict[str, Any]] = {}
        norm_map: Dict[str, str] = {}
        redir_map: Dict[str, str] = {}

        for i in range(0, len(unique_cands), 50):
            chunk = unique_cands[i : i + 50]
            params = {
                "action": "query",
                "titles": "|".join(chunk),
                "redirects": 1,
                "prop": "pageprops|description",
                "ppprop": "wikibase_item|disambiguation",
                "format": "json",
            }
            data = self._fetch_json(wp_api, params=params)
            if not data:
                continue
            q = data.get("query", {})
            for n in q.get("normalized", []):
                norm_map[n["from"]] = n["to"]
            for r in q.get("redirects", []):
                redir_map[r["from"]] = r["to"]
            for page in q.get("pages", {}).values():
                if "missing" in page:
                    continue
                pp = page.get("pageprops", {})
                if "disambiguation" in pp:
                    continue
                qid = pp.get("wikibase_item")
                if qid and page.get("title"):
                    page_by_title[page["title"]] = {
                        "id": qid,
                        "label": page["title"],
                        "description": page.get("description", ""),
                    }

        with self._lock:
            for orig_t, cands in topic_variants.items():
                for cand in cands:
                    s1 = norm_map.get(cand, cand)
                    s2 = redir_map.get(s1, s1)
                    s3 = redir_map.get(s2, s2)
                    entity = page_by_title.get(s3) or page_by_title.get(s2) or page_by_title.get(s1)
                    if entity:
                        resolved[orig_t] = entity
                        self._cache[f"search:{language}:{orig_t.strip().lower()}"] = entity
                        break

        return resolved

    def search_wikipedia_for_qid(self, topic: str, language: str = "en") -> Optional[Dict[str, Any]]:
        """
        Uses Wikipedia's full-text & redirect search API to locate the canonical
        encyclopedia page and extract its Wikidata Q-ID (`wikibase_item`).
        """
        clean_topic = self._normalize_typography(topic)
        if not clean_topic or not re.match(r"^[a-z0-9\-]+$", language.lower()):
            return None

        cache_key = f"wpsearch:{language}:{clean_topic.lower()}"
        with self._lock:
            if cache_key in self._cache:
                return self._cache[cache_key]

        wp_api = f"https://{language}.wikipedia.org/w/api.php"
        params = {
            "action": "query",
            "generator": "search",
            "gsrsearch": clean_topic,
            "gsrlimit": 3,
            "prop": "pageprops|description",
            "ppprop": "wikibase_item|disambiguation",
            "format": "json",
        }
        data = self._fetch_json(wp_api, params=params)
        result = None

        pages = (data or {}).get("query", {}).get("pages", {})
        if pages:
            sorted_pages = sorted(pages.values(), key=lambda p: p.get("index", 999))
            fallback_page = None
            for page in sorted_pages:
                pp = page.get("pageprops", {})
                if "disambiguation" in pp:
                    continue
                qid = pp.get("wikibase_item")
                if not qid:
                    continue
                desc = page.get("description", "")
                candidate = {
                    "id": qid,
                    "label": page.get("title", clean_topic),
                    "description": desc,
                }
                if not self._is_noise_description(desc):
                    result = candidate
                    break
                if fallback_page is None:
                    fallback_page = candidate
            if result is None:
                result = fallback_page

        with self._lock:
            if len(self._cache) > 2500:
                self._cache.clear()
            self._cache[cache_key] = result
        return result

    def search_entity(self, topic: str, language: str = "en") -> Optional[Dict[str, Any]]:
        """
        Resolves an academic topic to a canonical Wikidata Q-ID with minimal HTTP hops.
        """
        clean_topic = self._normalize_typography(topic)
        if not clean_topic:
            return None

        effective_lang = language
        if clean_topic.isascii() and language.lower() in self.NON_LATIN_LANGS:
            effective_lang = "en"

        cache_key = f"search:{effective_lang}:{clean_topic.lower()}"
        with self._lock:
            if cache_key in self._cache:
                return self._cache[cache_key]

        # Pre-simplify verbose syllabus wording before hitting Wikipedia Search
        search_query = self._simplify_phrase(clean_topic) or clean_topic
        result = self.search_wikipedia_for_qid(search_query, language=effective_lang)

        # If a compound academic phrase like "Theory of dynamics" / "Principles of economics"
        # has no exact Wikipedia title and fuzzy search returned an overly niche/book/pseudoscience
        # match, resolve its canonical core domain via Wikidata (e.g. dynamics -> Q128030).
        m_frame = self.FRAMING_OF_RE.match(search_query)
        if m_frame:
            core_noun = m_frame.group(1).strip()
            lbl_low = (result or {}).get("label", "").lower()
            desc_low = (result or {}).get("description", "").lower()
            is_weak_hit = (
                result is None
                or len(lbl_low.split()) >= len(search_query.split()) + 2
                or any(m in lbl_low or m in desc_low for m in self.MEDIA_BOOK_NOISE)
                or (core_noun.lower() in lbl_low and lbl_low not in (search_query.lower(), f"{core_noun.lower()} theory") and len(lbl_low.split()) <= 2 and search_query.lower().startswith("theory of") and "theory" not in lbl_low)
            )
            if is_weak_hit:
                params = {
                    "action": "wbsearchentities",
                    "search": core_noun,
                    "language": effective_lang if effective_lang in ("en", "hi", "es", "fr", "de") else "en",
                    "type": "item",
                    "limit": 5,
                    "format": "json",
                }
                wb_data = self._fetch_json(self.WIKIDATA_API, params=params)
                core_ent = self._pick_best_candidate((wb_data or {}).get("search", []), core_noun, skip_media=True)
                if core_ent:
                    result = core_ent

        # Fallback: Compound concepts joined by "&" or "and"
        if not result and (" & " in search_query or " and " in search_query.lower()):
            head = re.split(r"\s+(?:&|and)\s+", search_query, maxsplit=1, flags=re.IGNORECASE)[0].strip()
            if len(head) >= 3:
                result = self.search_wikipedia_for_qid(head, language="en" if head.isascii() else effective_lang)

        # Fallback for non-ASCII native queries if Wikipedia search missed
        if not result and not clean_topic.isascii():
            params = {
                "action": "wbsearchentities",
                "search": clean_topic,
                "language": effective_lang,
                "type": "item",
                "limit": 5,
                "format": "json",
            }
            data = self._fetch_json(self.WIKIDATA_API, params=params)
            result = self._pick_best_candidate((data or {}).get("search", []), clean_topic)

        with self._lock:
            if len(self._cache) > 2500:
                self._cache.clear()
            self._cache[cache_key] = result
        return result

    def get_entity_sitelinks(self, qid: str) -> Dict[str, Any]:
        """Fetches all Wikimedia sitelinks for a single Q-ID."""
        batch = self.get_entities_sitelinks_batch([qid])
        return batch.get(qid, {})

    def get_entities_sitelinks_batch(self, qids: List[str]) -> Dict[str, Dict[str, Any]]:
        """Batch-fetches Wikimedia sitelinks for up to 50 Q-IDs per API call."""
        results: Dict[str, Dict[str, Any]] = {}
        missing_qids: List[str] = []

        with self._lock:
            for qid in dict.fromkeys(qids):
                if not qid:
                    continue
                cache_key = f"sitelinks:{qid}"
                if cache_key in self._cache:
                    results[qid] = self._cache[cache_key]
                else:
                    missing_qids.append(qid)

        for i in range(0, len(missing_qids), 50):
            chunk = missing_qids[i : i + 50]
            params = {
                "action": "wbgetentities",
                "ids": "|".join(chunk),
                "props": "sitelinks|labels|descriptions",
                "format": "json",
            }
            data = self._fetch_json(self.WIKIDATA_API, params=params)
            entities = (data or {}).get("entities", {})
            with self._lock:
                for qid in chunk:
                    sitelinks = entities.get(qid, {}).get("sitelinks", {})
                    self._cache[f"sitelinks:{qid}"] = sitelinks
                    results[qid] = sitelinks

        return results
