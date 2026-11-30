"""
WikiSyllabus Translation & Multilingual Pivot Engine
Enables seamless translation from regional/global languages into English
to achieve optimal Wikidata mapping and universal knowledge retrieval.
"""
import urllib.request
import urllib.parse
import json
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class TranslatorService:
    def __init__(self):
        self._cache: Dict[str, str] = {}

    def translate_to_english(
        self,
        text: str,
        source_lang: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Translates text to English for optimal Wikidata entity reconciliation.
        Returns translation result with metadata.
        """
        clean_text = text.strip()
        if not clean_text:
            return {"original": "", "translated": "", "source_lang": source_lang or "en", "used_pivot": False}

        # If source language is already English, return directly
        if source_lang == "en":
            return {"original": clean_text, "translated": clean_text, "source_lang": "en", "used_pivot": False}

        # Check cache
        cache_key = f"{source_lang or 'auto'}:{clean_text.lower()}"
        if cache_key in self._cache:
            translated = self._cache[cache_key]
            return {
                "original": clean_text,
                "translated": translated,
                "source_lang": source_lang or "auto",
                "used_pivot": translated.lower() != clean_text.lower()
            }

        # Try Google Translate Free API endpoint
        try:
            sl = source_lang if (source_lang and source_lang != "auto") else "auto"
            encoded_query = urllib.parse.quote(clean_text)
            url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl={sl}&tl=en&dt=t&q={encoded_query}"
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "WikiSyllabus/2.0 (Wikimedia Educational Curriculum Mapper)"}
            )
            with urllib.request.urlopen(req, timeout=4) as response:
                raw_data = json.loads(response.read().decode("utf-8"))
                detected = raw_data[2] if len(raw_data) > 2 and isinstance(raw_data[2], str) else (source_lang or "auto")
                translated_parts = [part[0] for part in raw_data[0] if part and len(part) > 0 and part[0]]
                translated_text = "".join(translated_parts).strip() or clean_text

                self._cache[cache_key] = translated_text
                return {
                    "original": clean_text,
                    "translated": translated_text,
                    "source_lang": detected,
                    "used_pivot": translated_text.lower() != clean_text.lower()
                }
        except Exception as e:
            logger.warning("Primary translation failed for '%s': %s", clean_text, e)

        # Fallback to MyMemory translation API
        try:
            lang_pair = f"{source_lang or 'pt'}|en"
            encoded = urllib.parse.quote(clean_text)
            url = f"https://api.mymemory.translated.net/get?q={encoded}&langpair={lang_pair}"
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "WikiSyllabus/2.0 (Wikimedia Educational Curriculum Mapper)"}
            )
            with urllib.request.urlopen(req, timeout=4) as response:
                data = json.loads(response.read().decode("utf-8"))
                res_text = data.get("responseData", {}).get("translatedText", "").strip()
                if res_text and not res_text.startswith("MYMEMORY WARNING"):
                    self._cache[cache_key] = res_text
                    return {
                        "original": clean_text,
                        "translated": res_text,
                        "source_lang": source_lang or "auto",
                        "used_pivot": res_text.lower() != clean_text.lower()
                    }
        except Exception as ex:
            logger.warning("Secondary translation fallback failed: %s", ex)

        # Return original text as safe fallback
        self._cache[cache_key] = clean_text
        return {
            "original": clean_text,
            "translated": clean_text,
            "source_lang": source_lang or "en",
            "used_pivot": False
        }
