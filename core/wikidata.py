"""
Wikidata Entity Resolution Module for WikiSyllabus
Resolves academic topics and concepts to Wikidata Q-IDs and extracts sitelinks.
"""

import urllib.request
import urllib.parse
import json
import ssl
import threading
from typing import Dict, List, Optional, Any

class WikidataResolver:
    WIKIDATA_API = "https://www.wikidata.org/w/api.php"
    USER_AGENT = "WikiSyllabus/1.0 (https://wikisyllabus.toolforge.org; gkmwin563@gmail.com)"

    def __init__(self):
        self.ctx = ssl.create_default_context()
        self.ctx.check_hostname = False
        self.ctx.verify_mode = ssl.CERT_NONE
        self._cache: Dict[str, Any] = {}
        self._lock = threading.Lock()

    def _fetch_json(self, url: str) -> Optional[Dict[str, Any]]:
        req = urllib.request.Request(url, headers={"User-Agent": self.USER_AGENT})
        try:
            with urllib.request.urlopen(req, context=self.ctx, timeout=6) as resp:
                return json.loads(resp.read().decode('utf-8'))
        except Exception:
            return None

    def search_entity(self, topic: str, language: str = "en") -> Optional[Dict[str, Any]]:
        """
        Search Wikidata for an item by label or topic name.
        Thread-safe cached lookup.
        """
        cache_key = f"search:{language}:{topic.lower().strip()}"
        with self._lock:
            if cache_key in self._cache:
                return self._cache[cache_key]

        params = {
            "action": "wbsearchentities",
            "search": topic.strip(),
            "language": language,
            "type": "item",
            "limit": 3,
            "format": "json"
        }
        url = f"{self.WIKIDATA_API}?{urllib.parse.urlencode(params)}"
        data = self._fetch_json(url)
        if not data or not data.get("search"):
            # Try searching with English if primary language yielded no results
            if language != "en":
                params["language"] = "en"
                url = f"{self.WIKIDATA_API}?{urllib.parse.urlencode(params)}"
                data = self._fetch_json(url)

        result = None
        if data and data.get("search"):
            top = data["search"][0]
            result = {
                "id": top.get("id"),
                "label": top.get("label", topic),
                "description": top.get("description", "")
            }

        with self._lock:
            self._cache[cache_key] = result
        return result

    def get_entity_sitelinks(self, qid: str) -> Dict[str, Any]:
        """
        Fetches all Wikimedia sitelinks for a Q-ID. Thread-safe cached lookup.
        """
        cache_key = f"sitelinks:{qid}"
        with self._lock:
            if cache_key in self._cache:
                return self._cache[cache_key]

        params = {
            "action": "wbgetentities",
            "ids": qid,
            "props": "sitelinks|labels|descriptions",
            "format": "json"
        }
        url = f"{self.WIKIDATA_API}?{urllib.parse.urlencode(params)}"
        data = self._fetch_json(url)
        sitelinks = {}
        if data and "entities" in data and qid in data["entities"]:
            entity = data["entities"][qid]
            sitelinks = entity.get("sitelinks", {})

        with self._lock:
            self._cache[cache_key] = sitelinks
        return sitelinks
