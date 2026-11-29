"""
Sitelink & Multilingual Fallback Engine for WikiSyllabus
Resolves target and fallback language Wikimedia resources for a given Wikidata item.
"""

from typing import Dict, Any, Optional

class SitelinkResolver:
    LANGUAGE_NAMES = {
        "en": "English",
        "hi": "Hindi (हिन्दी)",
        "bn": "Bengali (বাংলা)",
        "te": "Telugu (తెలుగు)",
        "ta": "Tamil (தமிழ்)",
        "mr": "Marathi (मराठी)",
        "gu": "Gujarati (ગુજરાતી)",
        "kn": "Kannada (ಕನ್ನಡ)",
        "ml": "Malayalam (മലയാളം)",
        "pa": "Punjabi (ਪੰਜਾਬੀ)",
        "ur": "Urdu (اردو)",
        "or": "Odia (ଓଡ଼ିଆ)",
        "as": "Assamese (অসমীয়া)",
        "sa": "Sanskrit (संस्कृतम्)",
        "fr": "French (Français)",
        "de": "German (Deutsch)",
        "es": "Spanish (Español)",
        "zh": "Chinese (中文)",
        "ja": "Japanese (日本語)",
        "ru": "Russian (Русский)",
        "ar": "Arabic (العربية)"
    }

    def resolve(self, sitelinks: Dict[str, Any], target_lang: str = "hi", fallback_lang: str = "en") -> Dict[str, Any]:
        """
        Determines the best available Wikipedia article and supplementary Wikimedia resources.
        """
        target_site = f"{target_lang}wiki"
        fallback_site = f"{fallback_lang}wiki"

        result = {
            "target_lang": target_lang,
            "target_lang_name": self.LANGUAGE_NAMES.get(target_lang, target_lang.upper()),
            "fallback_lang": fallback_lang,
            "fallback_lang_name": self.LANGUAGE_NAMES.get(fallback_lang, fallback_lang.upper()),
            "status": "NOT_FOUND",
            "active_lang": None,
            "article_title": None,
            "is_fallback": False,
            "badge_class": "badge-danger",
            "status_text": "Missing",
            "wikibooks": None,
            "wikiversity": None,
            "wiktionary": None,
            "commons": None
        }

        # 1. Check Primary Target Language
        if target_site in sitelinks:
            result["status"] = "EXACT_MATCH"
            result["active_lang"] = target_lang
            result["article_title"] = sitelinks[target_site].get("title")
            result["is_fallback"] = False
            result["badge_class"] = "badge-success"
            result["status_text"] = f"Available in {result['target_lang_name']}"
        # 2. Check Alternative / Fallback Language
        elif fallback_site in sitelinks:
            result["status"] = "FALLBACK_MATCH"
            result["active_lang"] = fallback_lang
            result["article_title"] = sitelinks[fallback_site].get("title")
            result["is_fallback"] = True
            result["badge_class"] = "badge-warning"
            result["status_text"] = f"Fallback: {result['fallback_lang_name']} (Missing in {result['target_lang_name']})"
        else:
            result["status"] = "NO_ARTICLE"
            result["badge_class"] = "badge-secondary"
            result["status_text"] = f"No article yet in {result['target_lang_name']} or {result['fallback_lang_name']} (Translation Opportunity)"

        # 3. Check Cross-Project Resources
        # Wikibooks (target or fallback)
        target_wb = f"{target_lang}wikibooks"
        fallback_wb = f"{fallback_lang}wikibooks"
        if target_wb in sitelinks:
            result["wikibooks"] = {
                "title": sitelinks[target_wb].get("title"),
                "url": f"https://{target_lang}.wikibooks.org/wiki/{sitelinks[target_wb].get('title').replace(' ', '_')}",
                "lang": target_lang
            }
        elif fallback_wb in sitelinks:
            result["wikibooks"] = {
                "title": sitelinks[fallback_wb].get("title"),
                "url": f"https://{fallback_lang}.wikibooks.org/wiki/{sitelinks[fallback_wb].get('title').replace(' ', '_')}",
                "lang": fallback_lang
            }

        # Wikiversity (target or fallback)
        target_wv = f"{target_lang}wikiversity"
        fallback_wv = f"{fallback_lang}wikiversity"
        if target_wv in sitelinks:
            result["wikiversity"] = {
                "title": sitelinks[target_wv].get("title"),
                "url": f"https://{target_lang}.wikiversity.org/wiki/{sitelinks[target_wv].get('title').replace(' ', '_')}",
                "lang": target_lang
            }
        elif fallback_wv in sitelinks:
            result["wikiversity"] = {
                "title": sitelinks[fallback_wv].get("title"),
                "url": f"https://{fallback_lang}.wikiversity.org/wiki/{sitelinks[fallback_wv].get('title').replace(' ', '_')}",
                "lang": fallback_lang
            }

        # Wiktionary (target or fallback)
        target_wikt = f"{target_lang}wiktionary"
        fallback_wikt = f"{fallback_lang}wiktionary"
        if target_wikt in sitelinks:
            result["wiktionary"] = {
                "title": sitelinks[target_wikt].get("title"),
                "url": f"https://{target_lang}.wiktionary.org/wiki/{sitelinks[target_wikt].get('title').replace(' ', '_')}",
                "lang": target_lang
            }
        elif fallback_wikt in sitelinks:
            result["wiktionary"] = {
                "title": sitelinks[fallback_wikt].get("title"),
                "url": f"https://{fallback_lang}.wiktionary.org/wiki/{sitelinks[fallback_wikt].get('title').replace(' ', '_')}",
                "lang": fallback_lang
            }

        # Commons Media Category
        if "commonswiki" in sitelinks:
            comm_title = sitelinks["commonswiki"].get("title")
            result["commons"] = {
                "title": comm_title,
                "url": f"https://commons.wikimedia.org/wiki/{comm_title.replace(' ', '_')}"
            }

        return result
