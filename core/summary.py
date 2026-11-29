"""
Wikimedia Article Summary & Details Fetcher for WikiSyllabus
Fetches page summaries, lead images, and clean descriptions via the MediaWiki REST API.
"""

import urllib.request
import urllib.parse
import json
import ssl
import threading
from typing import Dict, Any, Optional

class WikimediaSummaryFetcher:
    USER_AGENT = "WikiSyllabus/1.0 (https://wikisyllabus.toolforge.org; gkmwin563@gmail.com)"

    def __init__(self):
        self.ctx = ssl.create_default_context()
        self.ctx.check_hostname = False
        self.ctx.verify_mode = ssl.CERT_NONE
        self._cache: Dict[str, Any] = {}
        self._lock = threading.Lock()

    def fetch_summary(self, title: str, lang: str = "en") -> Optional[Dict[str, Any]]:
        """
        Fetches summary from MediaWiki REST API with thread-safe caching.
        """
        cache_key = f"{lang}:{title}"
        with self._lock:
            if cache_key in self._cache:
                return self._cache[cache_key]

        encoded_title = urllib.parse.quote(title.replace(' ', '_'))
        url = f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{encoded_title}"
        req = urllib.request.Request(url, headers={"User-Agent": self.USER_AGENT})

        try:
            with urllib.request.urlopen(req, context=self.ctx, timeout=6) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                result = {
                    "title": data.get("title", title),
                    "display_title": data.get("displaytitle", title),
                    "extract": data.get("extract", ""),
                    "description": data.get("description", ""),
                    "page_url": data.get("content_urls", {}).get("desktop", {}).get("page", f"https://{lang}.wikipedia.org/wiki/{encoded_title}"),
                    "thumbnail_url": data.get("thumbnail", {}).get("source", None)
                }
                with self._lock:
                    self._cache[cache_key] = result
                return result
        except Exception:
            fallback_res = {
                "title": title,
                "display_title": title,
                "extract": "Summary preview unavailable.",
                "description": "",
                "page_url": f"https://{lang}.wikipedia.org/wiki/{encoded_title}",
                "thumbnail_url": None
            }
            with self._lock:
                self._cache[cache_key] = fallback_res
            return fallback_res
