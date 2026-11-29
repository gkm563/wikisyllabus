"""
Sitelink & Multilingual Fallback Engine for WikiSyllabus
Resolves target, alternative, and universal fallback Wikipedia articles
so students always get readable articles for every syllabus concept.
"""

from typing import Dict, Any, Optional


class SitelinkResolver:
    LANGUAGE_NAMES = {
        "en": "English",
        "hi": "Hindi",
        "bn": "Bengali",
        "te": "Telugu",
        "ta": "Tamil",
        "mr": "Marathi",
        "gu": "Gujarati",
        "kn": "Kannada",
        "ml": "Malayalam",
        "pa": "Punjabi",
        "ur": "Urdu",
        "or": "Odia",
        "as": "Assamese",
        "sa": "Sanskrit",
        "simple": "Simple English",
        "fr": "French",
        "de": "German",
        "es": "Spanish",
        "zh": "Chinese",
        "ja": "Japanese",
        "ru": "Russian",
        "ar": "Arabic",
        "pt": "Portuguese",
        "it": "Italian",
        "nl": "Dutch",
        "pl": "Polish",
        "fa": "Persian",
        "tr": "Turkish",
        "id": "Indonesian",
        "ko": "Korean",
        "vi": "Vietnamese",
        "sv": "Swedish",
        "uk": "Ukrainian",
        "he": "Hebrew",
        "cs": "Czech",
        "el": "Greek",
        "ro": "Romanian",
        "hu": "Hungarian",
        "th": "Thai",
        "ne": "Nepali",
        "si": "Sinhala",
        "my": "Burmese",
        "km": "Khmer"
    }

    def resolve(self, sitelinks: Dict[str, Any], target_lang: str = "hi", fallback_lang: str = "en") -> Dict[str, Any]:
        """
        Determines the best available Wikipedia article for reading:
        1. Primary Target Language (e.g. Hindi)
        2. Selected Alternative Language (e.g. English)
        3. Universal Wikipedia Fallback (English, Simple English, or ANY other available language edition)
        4. If zero Wikipedia articles exist in any language, flags as definition-only.
        """
        target_site = f"{target_lang}wiki"
        fallback_site = f"{fallback_lang}wiki"

        target_name = self.LANGUAGE_NAMES.get(target_lang, target_lang.upper())
        fallback_name = self.LANGUAGE_NAMES.get(fallback_lang, fallback_lang.upper())

        result = {
            "target_lang": target_lang,
            "target_lang_name": target_name,
            "fallback_lang": fallback_lang,
            "fallback_lang_name": fallback_name,
            "status": "NO_ARTICLE",
            "active_lang": None,
            "article_title": None,
            "is_fallback": False,
            "badge_class": "badge-secondary",
            "status_text": "No Wikipedia article found",
            "wikibooks": None,
            "wikiversity": None,
            "wiktionary": None,
            "commons": None
        }

        # Priority 1: Primary Target Language
        if target_site in sitelinks and sitelinks[target_site].get("title"):
            result["status"] = "EXACT_MATCH"
            result["active_lang"] = target_lang
            result["article_title"] = sitelinks[target_site].get("title")
            result["is_fallback"] = False
            result["badge_class"] = "badge-success"
            result["status_text"] = f"Available in {target_name}"

        # Priority 2: Selected Alternative Language
        elif fallback_site in sitelinks and sitelinks[fallback_site].get("title"):
            result["status"] = "FALLBACK_MATCH"
            result["active_lang"] = fallback_lang
            result["article_title"] = sitelinks[fallback_site].get("title")
            result["is_fallback"] = True
            result["badge_class"] = "badge-primary"
            result["status_text"] = f"Available in {fallback_name}"

        # Priority 3: English (Universal Fallback if neither primary nor alternative is English)
        elif target_lang != "en" and fallback_lang != "en" and "enwiki" in sitelinks and sitelinks["enwiki"].get("title"):
            result["status"] = "FALLBACK_MATCH"
            result["active_lang"] = "en"
            result["article_title"] = sitelinks["enwiki"].get("title")
            result["is_fallback"] = True
            result["badge_class"] = "badge-primary"
            result["status_text"] = "Available in English"

        # Priority 4: Simple English
        elif target_lang != "simple" and fallback_lang != "simple" and "simplewiki" in sitelinks and sitelinks["simplewiki"].get("title"):
            result["status"] = "FALLBACK_MATCH"
            result["active_lang"] = "simple"
            result["article_title"] = sitelinks["simplewiki"].get("title")
            result["is_fallback"] = True
            result["badge_class"] = "badge-primary"
            result["status_text"] = "Available in Simple English"

        # Priority 5: ANY other language Wikipedia where this concept has an article!
        else:
            excluded_sites = {
                "commonswiki", "metawiki", "specieswiki", "wikidatawiki",
                "sourceswiki", "incubatorwiki", "outreachwiki"
            }
            for site_key, site_val in sitelinks.items():
                if site_key.endswith("wiki") and site_key not in excluded_sites:
                    lang_code = site_key[:-4]  # Remove 'wiki'
                    title = site_val.get("title")
                    if lang_code and title:
                        lang_name = self.LANGUAGE_NAMES.get(lang_code, lang_code.upper())
                        result["status"] = "FALLBACK_MATCH"
                        result["active_lang"] = lang_code
                        result["article_title"] = title
                        result["is_fallback"] = True
                        result["badge_class"] = "badge-info"
                        result["status_text"] = f"Available in {lang_name}"
                        break

        # Discover Sister Project Resources (Wikibooks, Wikiversity, Wiktionary, Commons)
        # 1. Wikibooks
        for code in [target_lang, fallback_lang, "en"]:
            wb_key = f"{code}wikibooks"
            if wb_key in sitelinks and sitelinks[wb_key].get("title"):
                wb_title = sitelinks[wb_key].get("title")
                result["wikibooks"] = {
                    "title": wb_title,
                    "url": f"https://{code}.wikibooks.org/wiki/{wb_title.replace(' ', '_')}",
                    "lang": code
                }
                break

        # 2. Wikiversity
        for code in [target_lang, fallback_lang, "en"]:
            wv_key = f"{code}wikiversity"
            if wv_key in sitelinks and sitelinks[wv_key].get("title"):
                wv_title = sitelinks[wv_key].get("title")
                result["wikiversity"] = {
                    "title": wv_title,
                    "url": f"https://{code}.wikiversity.org/wiki/{wv_title.replace(' ', '_')}",
                    "lang": code
                }
                break

        # 3. Wiktionary
        for code in [target_lang, fallback_lang, "en"]:
            wikt_key = f"{code}wiktionary"
            if wikt_key in sitelinks and sitelinks[wikt_key].get("title"):
                wikt_title = sitelinks[wikt_key].get("title")
                result["wiktionary"] = {
                    "title": wikt_title,
                    "url": f"https://{code}.wiktionary.org/wiki/{wikt_title.replace(' ', '_')}",
                    "lang": code
                }
                break

        # 4. Wikimedia Commons
        if "commonswiki" in sitelinks and sitelinks["commonswiki"].get("title"):
            commons_title = sitelinks["commonswiki"].get("title")
            result["commons"] = {
                "title": commons_title,
                "url": f"https://commons.wikimedia.org/wiki/{commons_title.replace(' ', '_')}"
            }

        return result
