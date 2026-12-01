"""
Sitelink & Multilingual Fallback Engine for WikiSyllabus
Resolves target, alternative, and cross-check Wikipedia articles with
peer-reviewed quality assessment (Featured and Good Articles) and
5-language comparative cross-checking.
"""

import urllib.parse
from typing import Dict, Any, List, Optional


class SitelinkResolver:
    # Official Wikimedia badge Q-IDs for peer-reviewed article quality
    QUALITY_BADGES = {
        "Q17437796": {
            "tier": "FEATURED",
            "name": "Featured Article",
            "icon": "⭐",
            "desc": "Wikimedia's highest peer-reviewed gold standard"
        },
        "Q17437798": {
            "tier": "GOOD",
            "name": "Good Article",
            "icon": "🌟",
            "desc": "Peer-reviewed high-quality comprehensive article"
        },
        "Q17559452": {
            "tier": "RECOMMENDED",
            "name": "Recommended Article",
            "icon": "🎖️",
            "desc": "Community recommended study reference"
        },
        "Q17506997": {
            "tier": "FEATURED_LIST",
            "name": "Featured List",
            "icon": "⭐",
            "desc": "Featured curated reference list"
        }
    }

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
        "km": "Khmer",
        "af": "Afrikaans",
        "ca": "Catalan",
        "da": "Danish",
        "eo": "Esperanto",
        "et": "Estonian",
        "eu": "Basque",
        "fi": "Finnish",
        "gl": "Galician",
        "hr": "Croatian",
        "is": "Icelandic",
        "la": "Latin",
        "lt": "Lithuanian",
        "lv": "Latvian",
        "ms": "Malay",
        "no": "Norwegian",
        "sk": "Slovak",
        "sl": "Slovenian",
        "sr": "Serbian",
        "sw": "Swahili",
        "awa": "Awadhi",
        "bho": "Bhojpuri",
        "mai": "Maithili",
        "mag": "Magahi",
        "anp": "Angika",
        "bpy": "Bishnupriya Manipuri",
        "new": "Newari",
        "gom": "Goan Konkani",
        "sat": "Santali",
        "ks": "Kashmiri",
        "sd": "Sindhi",
        "doi": "Dogri",
        "brx": "Bodo",
        "mni": "Meitei (Manipuri)",
        "tcy": "Tulu",
        "dty": "Doteli",
        "pnb": "Western Punjabi",
        "pi": "Pali",
        "bh": "Bihari",
        "syl": "Sylheti",
        "lus": "Mizo",
        "pt-br": "Portuguese (Brazil)",
        "ast": "Asturian",
        "an": "Aragonese",
        "oc": "Occitan",
        "cy": "Welsh",
        "ga": "Irish",
        "gd": "Scottish Gaelic",
        "ia": "Interlingua",
        "yo": "Yoruba",
        "ig": "Igbo",
        "ha": "Hausa",
        "am": "Amharic",
        "so": "Somali",
        "qu": "Quechua",
        "ay": "Aymara",
        "gn": "Guarani",
        "tl": "Tagalog",
        "jv": "Javanese",
        "su": "Sundanese"
    }

    def resolve(
        self,
        sitelinks: Dict[str, Any],
        target_lang: str = "hi",
        fallback_lang: str = "en",
        cross_lang: str = "es",
        compared_langs: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Determines the best available Wikipedia article for reading:
        1. Primary Target Language (e.g. Hindi, Awadhi, Portuguese)
        2. Selected Alternative Language (e.g. English, Sanskrit)
        3. Selected Cross-Check Language (e.g. Spanish)
        4. Universal Wikipedia Fallback (English, Simple English, or any other available wiki)
        5. Performs peer-reviewed quality assessment (Featured ⭐ / Good 🌟 Articles)
        6. Assembles 5-language comparative cross-check list
        """
        target_lang = (target_lang or "hi").strip().lower()
        fallback_lang = (fallback_lang or "en").strip().lower()
        cross_lang = (cross_lang or "es").strip().lower()

        # Handle hyphenated variants like pt-br -> pt
        target_wiki_code = target_lang.split("-")[0] if "-" in target_lang else target_lang
        fallback_wiki_code = fallback_lang.split("-")[0] if "-" in fallback_lang else fallback_lang
        cross_wiki_code = cross_lang.split("-")[0] if "-" in cross_lang else cross_lang

        target_site = f"{target_wiki_code}wiki"
        fallback_site = f"{fallback_wiki_code}wiki"
        cross_site = f"{cross_wiki_code}wiki"

        target_name = self.LANGUAGE_NAMES.get(target_lang, self.LANGUAGE_NAMES.get(target_wiki_code, target_lang.upper()))
        fallback_name = self.LANGUAGE_NAMES.get(fallback_lang, self.LANGUAGE_NAMES.get(fallback_wiki_code, fallback_lang.upper()))
        cross_name = self.LANGUAGE_NAMES.get(cross_lang, self.LANGUAGE_NAMES.get(cross_wiki_code, cross_lang.upper()))

        result: Dict[str, Any] = {
            "target_lang": target_lang,
            "target_lang_name": target_name,
            "fallback_lang": fallback_lang,
            "fallback_lang_name": fallback_name,
            "cross_lang": cross_lang,
            "cross_lang_name": cross_name,
            "status": "NO_ARTICLE",
            "active_lang": None,
            "article_title": None,
            "is_fallback": False,
            "badge_class": "badge-secondary",
            "status_text": "No Wikipedia article found",
            "quality": self._get_quality_info({}),
            "compared_wikis": [],
            "quality_highlight": None,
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
            result["quality"] = self._get_quality_info(sitelinks[target_site])

        # Priority 2: Selected Alternative Language
        elif fallback_site in sitelinks and sitelinks[fallback_site].get("title"):
            result["status"] = "FALLBACK_MATCH"
            result["active_lang"] = fallback_lang
            result["article_title"] = sitelinks[fallback_site].get("title")
            result["is_fallback"] = True
            result["badge_class"] = "badge-primary"
            result["status_text"] = f"Available in {fallback_name}"
            result["quality"] = self._get_quality_info(sitelinks[fallback_site])

        # Priority 3: Selected Cross-Check Language
        elif cross_site in sitelinks and sitelinks[cross_site].get("title"):
            result["status"] = "FALLBACK_MATCH"
            result["active_lang"] = cross_lang
            result["article_title"] = sitelinks[cross_site].get("title")
            result["is_fallback"] = True
            result["badge_class"] = "badge-info"
            result["status_text"] = f"Available in {cross_name}"
            result["quality"] = self._get_quality_info(sitelinks[cross_site])

        # Priority 4: User's 4-5 Additional Alternate Reader Languages
        else:
            extra_matched = False
            if compared_langs:
                for extra_code in compared_langs:
                    clean_code = (extra_code or "").strip().lower()
                    if not clean_code:
                        continue
                    wiki_prefix = clean_code.split("-")[0] if "-" in clean_code else clean_code
                    extra_site = f"{wiki_prefix}wiki"
                    if extra_site in sitelinks and sitelinks[extra_site].get("title"):
                        extra_name = self.LANGUAGE_NAMES.get(
                            clean_code, self.LANGUAGE_NAMES.get(wiki_prefix, clean_code.upper())
                        )
                        result["status"] = "FALLBACK_MATCH"
                        result["active_lang"] = wiki_prefix
                        result["article_title"] = sitelinks[extra_site].get("title")
                        result["is_fallback"] = True
                        result["badge_class"] = "badge-primary"
                        result["status_text"] = f"Available in {extra_name}"
                        result["quality"] = self._get_quality_info(sitelinks[extra_site])
                        extra_matched = True
                        break

            # Priority 5: English (Universal Fallback)
            if not extra_matched and target_lang != "en" and fallback_lang != "en" and cross_lang != "en" and "enwiki" in sitelinks and sitelinks["enwiki"].get("title"):
                result["status"] = "FALLBACK_MATCH"
                result["active_lang"] = "en"
                result["article_title"] = sitelinks["enwiki"].get("title")
                result["is_fallback"] = True
                result["badge_class"] = "badge-primary"
                result["status_text"] = "Available in English"
                result["quality"] = self._get_quality_info(sitelinks["enwiki"])

            # Priority 6: Simple English
            elif not extra_matched and "simplewiki" in sitelinks and sitelinks["simplewiki"].get("title"):
                result["status"] = "FALLBACK_MATCH"
                result["active_lang"] = "simple"
                result["article_title"] = sitelinks["simplewiki"].get("title")
                result["is_fallback"] = True
                result["badge_class"] = "badge-primary"
                result["status_text"] = "Available in Simple English"
                result["quality"] = self._get_quality_info(sitelinks["simplewiki"])

            # Priority 7: ANY other language Wikipedia where this concept has an article
            elif not extra_matched:
                excluded_sites = {
                    "commonswiki", "metawiki", "specieswiki", "wikidatawiki",
                    "sourceswiki", "incubatorwiki", "outreachwiki"
                }
                for site_key, site_val in sitelinks.items():
                    if site_key.endswith("wiki") and site_key not in excluded_sites:
                        lang_code = site_key[:-4]
                        title = site_val.get("title")
                        if lang_code and title:
                            lang_name = self.LANGUAGE_NAMES.get(lang_code, lang_code.upper())
                            result["status"] = "FALLBACK_MATCH"
                            result["active_lang"] = lang_code
                            result["article_title"] = title
                            result["is_fallback"] = True
                            result["badge_class"] = "badge-info"
                            result["status_text"] = f"Available in {lang_name}"
                            result["quality"] = self._get_quality_info(site_val)
                            break

        # Assemble Comparative List of 5 Other Wikipedias with Quality Ratings
        result["compared_wikis"] = self._assemble_compared_wikis(
            sitelinks=sitelinks,
            target_lang=target_wiki_code,
            fallback_lang=fallback_wiki_code,
            cross_lang=cross_wiki_code,
            active_lang=result["active_lang"],
            compared_langs=compared_langs
        )

        # Highlight High-Quality (Featured ⭐ or Good 🌟) Articles
        result["quality_highlight"] = self._detect_quality_highlight(
            sitelinks=sitelinks,
            active_lang=result["active_lang"],
            target_lang=target_lang,
            fallback_lang=fallback_lang,
            cross_lang=cross_lang
        )

        # Discover Sister Project Resources (Wikibooks, Wikiversity, Wiktionary, Commons)
        for code in [target_lang, fallback_lang, cross_lang, "en"]:
            wb_key = f"{code}wikibooks"
            if wb_key in sitelinks and sitelinks[wb_key].get("title"):
                wb_title = sitelinks[wb_key].get("title")
                result["wikibooks"] = {
                    "title": wb_title,
                    "url": f"https://{code}.wikibooks.org/wiki/{urllib.parse.quote(wb_title.replace(' ', '_'))}",
                    "lang": code
                }
                break

        for code in [target_lang, fallback_lang, cross_lang, "en"]:
            wv_key = f"{code}wikiversity"
            if wv_key in sitelinks and sitelinks[wv_key].get("title"):
                wv_title = sitelinks[wv_key].get("title")
                result["wikiversity"] = {
                    "title": wv_title,
                    "url": f"https://{code}.wikiversity.org/wiki/{urllib.parse.quote(wv_title.replace(' ', '_'))}",
                    "lang": code
                }
                break

        for code in [target_lang, fallback_lang, cross_lang, "en"]:
            wikt_key = f"{code}wiktionary"
            if wikt_key in sitelinks and sitelinks[wikt_key].get("title"):
                wikt_title = sitelinks[wikt_key].get("title")
                result["wiktionary"] = {
                    "title": wikt_title,
                    "url": f"https://{code}.wiktionary.org/wiki/{urllib.parse.quote(wikt_title.replace(' ', '_'))}",
                    "lang": code
                }
                break

        if "commonswiki" in sitelinks and sitelinks["commonswiki"].get("title"):
            commons_title = sitelinks["commonswiki"].get("title")
            result["commons"] = {
                "title": commons_title,
                "url": f"https://commons.wikimedia.org/wiki/{urllib.parse.quote(commons_title.replace(' ', '_'))}"
            }

        return result

    def _get_quality_info(self, sitelink_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Inspects Wikidata sitelink badges to detect peer-reviewed quality.
        """
        badges = sitelink_data.get("badges", [])
        for b in badges:
            if b in self.QUALITY_BADGES:
                info = self.QUALITY_BADGES[b]
                return {
                    "is_high_quality": True,
                    "tier": info["tier"],
                    "badge_name": info["name"],
                    "icon": info["icon"],
                    "desc": info["desc"]
                }
        return {
            "is_high_quality": False,
            "tier": "STANDARD",
            "badge_name": "Standard Article",
            "icon": "📄",
            "desc": "Standard encyclopedic entry"
        }

    def _assemble_compared_wikis(
        self,
        sitelinks: Dict[str, Any],
        target_lang: str,
        fallback_lang: str,
        cross_lang: str,
        active_lang: Optional[str],
        compared_langs: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Selects up to 5 Wikipedia language editions for comparative study:
        Prioritizes user's custom compared_langs, target, fallback, cross-check languages,
        peer-reviewed Featured (⭐) and Good (🌟) quality editions, and major world reference languages.
        """
        candidate_order: List[str] = []

        # 1. Custom comparison languages chosen by user
        if compared_langs:
            for cl in compared_langs:
                cl_clean = cl.strip().lower().split("-")[0]
                if cl_clean and cl_clean not in candidate_order:
                    candidate_order.append(cl_clean)

        # 2. Selected primary, fallback, and cross-check languages
        for lang in [target_lang, fallback_lang, cross_lang]:
            if lang and lang not in candidate_order:
                candidate_order.append(lang)

        # 3. Prioritize ANY languages that have Featured ⭐ or Good 🌟 quality badges
        quality_codes: List[str] = []
        for site_key, val in sitelinks.items():
            if site_key.endswith("wiki") and not site_key.startswith(("commons", "meta", "species", "wikidata")):
                code = site_key[:-4]
                for b in val.get("badges", []):
                    if b in self.QUALITY_BADGES and code not in candidate_order and code not in quality_codes:
                        quality_codes.append(code)

        candidate_order.extend(quality_codes)

        # 4. Major reference editions as fallback
        major_editions = ["en", "es", "fr", "de", "zh", "ja", "ru", "hi", "ar", "pt", "sa", "simple", "it"]
        for m in major_editions:
            if m not in candidate_order:
                candidate_order.append(m)

        compared: List[Dict[str, Any]] = []
        seen_langs = set()

        for code in candidate_order:
            site = f"{code}wiki"
            if site in sitelinks and sitelinks[site].get("title") and code not in seen_langs:
                seen_langs.add(code)
                sitelink_obj = sitelinks[site]
                title = sitelink_obj.get("title")
                q_info = self._get_quality_info(sitelink_obj)
                encoded_title = urllib.parse.quote(title.replace(' ', '_'))
                compared.append({
                    "lang": code,
                    "lang_name": self.LANGUAGE_NAMES.get(code, code.upper()),
                    "title": title,
                    "url": f"https://{code}.wikipedia.org/wiki/{encoded_title}",
                    "quality": q_info,
                    "is_current": (code == active_lang)
                })
                if len(compared) == 5:
                    break

        return compared

    def _detect_quality_highlight(
        self,
        sitelinks: Dict[str, Any],
        active_lang: Optional[str],
        target_lang: str = "hi",
        fallback_lang: str = "en",
        cross_lang: str = "es"
    ) -> Optional[Dict[str, Any]]:
        """
        Highlights if English Wikipedia, user's selected languages, or other major editions
        have a peer-reviewed Featured Article (⭐) or Good Article (🌟) on this topic.
        """
        best_candidate: Optional[Dict[str, Any]] = None

        # Prioritize English, user-selected languages, then major global languages, then all others
        preferred_codes = ["en", target_lang, fallback_lang, cross_lang, "es", "fr", "de", "zh", "ja", "ru", "hi", "ar", "pt"]
        seen_sites = set()
        priority_sites = []
        for c in preferred_codes:
            site = f"{c}wiki"
            if site in sitelinks and site not in seen_sites:
                priority_sites.append(site)
                seen_sites.add(site)
        for s in sitelinks.keys():
            if s.endswith("wiki") and not s.startswith(("commons", "meta", "species", "wikidata")) and s not in seen_sites:
                priority_sites.append(s)
                seen_sites.add(s)

        for site in priority_sites:
            val = sitelinks[site]
            for b in val.get("badges", []):
                if b in self.QUALITY_BADGES:
                    badge_data = self.QUALITY_BADGES[b]
                    code = site[:-4]
                    lang_name = self.LANGUAGE_NAMES.get(code, code.upper())
                    title = val.get("title")
                    encoded = urllib.parse.quote(title.replace(' ', '_'))
                    candidate = {
                        "lang": code,
                        "lang_name": lang_name,
                        "title": title,
                        "url": f"https://{code}.wikipedia.org/wiki/{encoded}",
                        "badge_name": badge_data["name"],
                        "icon": badge_data["icon"],
                        "tier": badge_data["tier"],
                        "is_current": (code == active_lang)
                    }
                    if not best_candidate:
                        best_candidate = candidate
                    elif candidate["tier"] == "FEATURED" and best_candidate["tier"] != "FEATURED":
                        best_candidate = candidate

                    # If Featured Article found in English or preferred languages, stop immediately
                    if best_candidate and best_candidate.get("tier") == "FEATURED" and best_candidate.get("lang") in ["en", target_lang, fallback_lang, cross_lang]:
                        return best_candidate

        return best_candidate
