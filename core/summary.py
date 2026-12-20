"""
Wikimedia Article Summary & Details Fetcher for WikiSyllabus
Fetches page summaries, lead images, and clean descriptions via MediaWiki REST
and Action APIs using thread-local connection-pooled sessions and batch lookups.
"""

import threading
import urllib.parse
from typing import Dict, Any, List, Optional

import requests
from requests.adapters import HTTPAdapter


class WikimediaSummaryFetcher:
    USER_AGENT = "WikiSyllabus/1.0 (https://wikisyllabus.toolforge.org; https://meta.wikimedia.org/wiki/WikiSyllabus)"

    def __init__(self):
        self._cache: Dict[str, Any] = {}
        self._lock = threading.Lock()
        self._local = threading.local()

    def _get_session(self) -> requests.Session:
        sess = getattr(self._local, "session", None)
        if sess is None:
            sess = requests.Session()
            adapter = HTTPAdapter(pool_connections=12, pool_maxsize=12)
            sess.mount("https://", adapter)
            sess.mount("http://", adapter)
            sess.headers.update({"User-Agent": self.USER_AGENT})
            self._local.session = sess
        return sess

    @staticmethod
    def _fallback_summary(title: str, lang: str) -> Dict[str, Any]:
        encoded_title = urllib.parse.quote(title.replace(" ", "_"))
        return {
            "title": title,
            "display_title": title,
            "extract": "Summary preview unavailable.",
            "description": "",
            "page_url": f"https://{lang}.wikipedia.org/wiki/{encoded_title}",
            "thumbnail_url": None,
        }

    def fetch_summary(self, title: str, lang: str = "en") -> Optional[Dict[str, Any]]:
        """Fetches summary from MediaWiki REST API with thread-safe caching."""
        cache_key = f"{lang}:{title}"
        with self._lock:
            if cache_key in self._cache:
                return self._cache[cache_key]

        encoded_title = urllib.parse.quote(title.replace(" ", "_"))
        url = f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{encoded_title}"

        try:
            resp = self._get_session().get(url, timeout=4.5)
            resp.raise_for_status()
            data = resp.json()
            result = {
                "title": data.get("title", title),
                "display_title": data.get("displaytitle", title),
                "extract": data.get("extract", ""),
                "description": data.get("description", ""),
                "page_url": data.get("content_urls", {}).get("desktop", {}).get(
                    "page", f"https://{lang}.wikipedia.org/wiki/{encoded_title}"
                ),
                "thumbnail_url": data.get("thumbnail", {}).get("source", None),
            }
            with self._lock:
                if len(self._cache) > 2500:
                    self._cache.clear()
                self._cache[cache_key] = result
            return result
        except Exception:
            fallback_res = self._fallback_summary(title, lang)
            with self._lock:
                self._cache[cache_key] = fallback_res
            return fallback_res

    def fetch_summaries_batch(self, items: List[Dict[str, str]]) -> Dict[str, Dict[str, Any]]:
        """
        Batch-fetches page extracts, URLs, and thumbnails grouped by Wikipedia language.
        `items` is a list of {"title": ..., "lang": ...}.
        Returns dict keyed by `f"{lang}:{title}"`.
        """
        results: Dict[str, Dict[str, Any]] = {}
        by_lang: Dict[str, List[str]] = {}

        with self._lock:
            for item in items:
                title = item.get("title")
                lang = item.get("lang")
                if not title or not lang:
                    continue
                cache_key = f"{lang}:{title}"
                if cache_key in self._cache:
                    results[cache_key] = self._cache[cache_key]
                else:
                    by_lang.setdefault(lang, []).append(title)

        for lang, titles in by_lang.items():
            unique_titles = list(dict.fromkeys(titles))
            wp_api = f"https://{lang}.wikipedia.org/w/api.php"
            for i in range(0, len(unique_titles), 20):
                chunk = unique_titles[i : i + 20]
                params = {
                    "action": "query",
                    "titles": "|".join(chunk),
                    "prop": "extracts|pageimages|info",
                    "inprop": "url",
                    "exintro": 1,
                    "explaintext": 1,
                    "exsentences": 3,
                    "exlimit": "max",
                    "piprop": "thumbnail",
                    "pithumbsize": 320,
                    "pilimit": "max",
                    "redirects": 1,
                    "format": "json",
                }
                page_map: Dict[str, Dict[str, Any]] = {}
                normalized_map: Dict[str, str] = {}
                redirect_map: Dict[str, str] = {}
                try:
                    resp = self._get_session().get(wp_api, params=params, timeout=5.0)
                    resp.raise_for_status()
                    data = resp.json()
                    q = data.get("query", {})
                    for n in q.get("normalized", []):
                        normalized_map[n["from"]] = n["to"]
                    for rd in q.get("redirects", []):
                        redirect_map[rd["from"]] = rd["to"]
                    for page in q.get("pages", {}).values():
                        if "missing" in page:
                            continue
                        ptitle = page.get("title", "")
                        if ptitle:
                            page_map[ptitle] = page
                except Exception:
                    pass

                with self._lock:
                    for orig_title in chunk:
                        resolved_title = normalized_map.get(orig_title, orig_title)
                        resolved_title = redirect_map.get(resolved_title, resolved_title)
                        page = page_map.get(resolved_title) or page_map.get(orig_title)
                        if page:
                            encoded = urllib.parse.quote(page.get("title", orig_title).replace(" ", "_"))
                            summary_obj = {
                                "title": page.get("title", orig_title),
                                "display_title": page.get("title", orig_title),
                                "extract": (page.get("extract") or "").strip(),
                                "description": "",
                                "page_url": page.get("fullurl") or f"https://{lang}.wikipedia.org/wiki/{encoded}",
                                "thumbnail_url": page.get("thumbnail", {}).get("source", None),
                            }
                        else:
                            summary_obj = self._fallback_summary(orig_title, lang)
                        key = f"{lang}:{orig_title}"
                        self._cache[key] = summary_obj
                        results[key] = summary_obj

        return results
