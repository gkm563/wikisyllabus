"""
Syllabus Parser Module for WikiSyllabus
Extracts structured hierarchy (Units, Topics, Concepts) from academic syllabus text,
OCR extractions, and multi-format curriculum documents.
"""

import re
from typing import List, Dict, Any


class SyllabusParser:
    # Matches unit headers like "Unit 1: Mechanics", "Module - II: Thermodynamics", "Chapter 3", "Part A"
    UNIT_PATTERNS = [
        r'^(?:unit|module|chapter|section|part|paper)\s*[-:]?\s*([0-9ivxlcdm]+)[\s:.\-\u2013\u2014]*(.*)$',
        r'^(?:unit|module|chapter)\s*([0-9ivxlcdm]+)$',
    ]

    # Lines matching administrative syllabus boilerplate to skip
    METADATA_PATTERNS = [
        r'^(?:course|subject|paper)\s*(?:code|name|title|no)\b.*$',
        r'^(?:total\s*)?(?:hours|hrs|credits|marks|periods|lectures)\s*[:=].*$',
        r'^(?:semester|academic\s*year|term|session)\s*[:=]?\s*[0-9ivx]+.*$',
        r'^(?:department|faculty|school|university|college|institute|board)\s+of\b.*$',
        r'^(?:prescribed\s*)?(?:text\s*books?|reference\s*books?|references|readings?|bibliography)\s*[:=]?.*$',
        r'^(?:course\s*)?(?:objective|outcomes?|prerequisites?|assessment|evaluation|grading)\s*[:=]?.*$',
        r'^(?:instructor|lecturer|professor|teacher|place|city|venue|location|campus|address)\s*[:=].*$',
        r'^page\s+\d+(?:\s+of\s+\d+)?$',
        r'^.*\b\d{6}\s*$',
    ]

    # Grammatical stopwords to skip when standalone or when a phrase consists solely of stopwords
    STOPWORDS = {
        'of', 'the', 'in', 'a', 'an', 'we', 'or', 'and', 'for', 'to', 'by',
        'on', 'at', 'with', 'from', 'as', 'is', 'are', 'was', 'were', 'be',
        'been', 'being', 'this', 'that', 'these', 'those', 'it', 'its', 'they',
        'their', 'our', 'you', 'your', 'etc', 'eg', 'ie', 'vs', 'via', 'per',
        'into', 'onto', 'upon', 'about', 'above', 'below', 'under', 'over',
        'between', 'among', 'through', 'during', 'before', 'after', 'such',
        'all', 'any', 'both', 'each', 'more', 'most', 'other', 'some', 'no',
        'not', 'only', 'same', 'so', 'than', 'too', 'very', 'can', 'will',
        'just', 'should', 'now', 'also', 'here', 'there', 'where', 'when',
        'who', 'whom', 'whose', 'which', 'what', 'how', 'why', 'page', 'total',
        'max', 'min', 'date', 'signature', 'note',
    }

    # Strictly grammatical boundary words to trim from start/end of multi-word topics
    # (never includes content words like 'total', 'page', 'max', 'min' that begin real concepts e.g. 'Total internal reflection')
    BOUNDARY_STOPWORDS = {
        'of', 'the', 'in', 'a', 'an', 'we', 'or', 'and', 'for', 'to', 'by',
        'on', 'at', 'with', 'from', 'etc',
    }

    # Common academic boilerplate / exam-city / campus stamp location noise
    LOCATION_NOISE_WORDS = {
        'bhopal', 'indore', 'gwalior', 'jabalpur', 'ujjain', 'rewa', 'sagar', 'satna',
        'prayagraj', 'allahabad', 'lucknow', 'varanasi', 'kanpur', 'agra', 'aligarh',
        'meerut', 'gorakhpur', 'bareilly', 'noida', 'ghaziabad', 'jhansi',
        'delhi', 'new delhi', 'gurugram', 'gurgaon', 'faridabad', 'chandigarh',
        'jaipur', 'jodhpur', 'kota', 'udaipur', 'ajmer', 'bikaner',
        'patna', 'gaya', 'muzaffarpur', 'bhagalpur', 'ranchi', 'jamshedpur', 'dhanbad',
        'raipur', 'bilaspur', 'bhilai', 'bhubaneswar', 'cuttack', 'rourkela',
        'mumbai', 'pune', 'nagpur', 'nashik', 'aurangabad', 'thane',
        'ahmedabad', 'surat', 'vadodara', 'rajkot', 'gandhinagar',
        'kolkata', 'howrah', 'durgapur', 'siliguri', 'kharagpur',
        'bengaluru', 'bangalore', 'mysuru', 'mysore', 'mangaluru', 'manipal',
        'hyderabad', 'warangal', 'visakhapatnam', 'vijayawada', 'tirupati', 'guntur',
        'chennai', 'coimbatore', 'madurai', 'tiruchirappalli', 'vellore', 'salem',
        'kochi', 'thiruvananthapuram', 'kozhikode', 'thrissur',
        'guwahati', 'shillong', 'imphal', 'agartala', 'kohima', 'aizawl', 'itanagar', 'gangtok',
        'dehradun', 'haridwar', 'roorkee', 'shimla', 'jammu', 'srinagar', 'panaji',
        'india', 'madhya pradesh', 'uttar pradesh', 'maharashtra', 'karnataka',
        'tamil nadu', 'west bengal', 'rajasthan', 'bihar', 'gujarat', 'kerala',
        'odisha', 'telangana', 'andhra pradesh', 'punjab', 'haryana', 'jharkhand',
        'chhattisgarh', 'uttarakhand', 'assam', 'himachal pradesh', 'goa',
        'mp', 'up', 'uk', 'mh', 'ka', 'tn', 'wb', 'rj', 'gj', 'ap', 'ts',
    }

    # Prepositions that legitimately precede a city/place in real syllabus concepts (e.g. "Treaty of Allahabad")
    CONNECTING_PREPOSITIONS = {'of', 'in', 'at', 'from', 'to', 'on', 'by'}

    # Academic/historical phrases whose leading city token is essential to the concept
    PROTECTED_LOCATION_PHRASES = (
        'delhi sultanate',
        'bhopal disaster',
        'bhopal gas tragedy',
        'lucknow pact',
        'treaty of allahabad',
        'allahabad pillar',
        'jaipur foot',
        'indore gharana',
        'banaras gharana',
        'agra gharana',
        'gwalior gharana',
        'bengaluru',  # keep only if explicitly academic? handled below via trailing check
    )

    # Removal of hour and credit annotations inside lines
    CLEANUP_REGEXES = [
        r'\(?(?:[0-9]+\s*(?:hours|hrs|credits|lectures|marks|periods|sessions))\)?',
        r'\[[0-9]+\s*(?:hours|hrs|marks|credits)\]',
        r'\{[0-9]+\s*(?:hours|hrs|marks|credits)\}',
    ]

    # Empty syllabus wrapper prefixes that obscure the actual core Wikimedia concept
    WRAPPER_PREFIX_RE = re.compile(
        r'^(?:'
        r'general\s+introduction(?:\s+(?:to|of))?|'
        r'elementary\s+idea(?:\s+(?:of|about))?|'
        r'concept(?:s)?\s+of|'
        r'overview\s+of|'
        r'basics\s+of|'
        r'fundamentals\s+of|'
        r'introduction(?:\s+(?:to|of))?|'
        r'importance\s+of|'
        r'uses\s+(?:and\s+(?:environmental\s+effects|importance)\s+of|with\s+special\s+reference\s+to|of)|'
        r'(?:physical\s+and\s+chemical\s+)?properties\s+of|'
        r'methods\s+of\s+preparation\s+of|'
        r'preparation\s+and\s+properties\s+of|'
        r'determination\s+of|'
        r'nature\s+of|'
        r'effect(?:s)?\s+of\s+(?=(?:temperature|pressure|concentration|catalyst))|'
        r'variation\s+of|'
        r'types\s+of|'
        r'classification\s+of|'
        r'nomenclature\s+of|'
        r'applications\s+of'
        r')\s+',
        re.IGNORECASE,
    )

    # Trailing generic aspects appended after space-dash, colon, or end of concept
    TRAILING_ASPECT_RE = re.compile(
        r'\s*(?:[:\-\u2013\u2014]\s*(?:introduction|classification(?:\s+and\s+functions)?|nomenclature|uses|properties|overview|basics|concepts?|elementary\s+idea(?:\s+excluding\s+structure)?|general\s+introduction|applications?|occurrence|preparation)|'
        r'\s+(?:concept|basics|overview|introduction))\s*$',
        re.IGNORECASE,
    )

    # Generic standalone syllabus labels that are not self-contained Wikipedia topics
    GENERIC_SECTION_LABELS = {
        'general', 'uses', 'use', 'method', 'methods', 'application', 'applications',
        'property', 'properties', 'physical and chemical properties',
        'chemical properties', 'physical properties', 'methods of preparation',
        'preparation', 'classification', 'classification and functions', 'nomenclature',
        'general introduction', 'elementary idea', 'elementary idea excluding structure',
        'occurrence', 'colour', 'color', 'shapes', 'shape',
        'structure', 'composition', 'operations', 'definition', 'definitions',
        'domain', 'range', 'order', 'degree', 'constraints', 'examples',
        'graphical method', 'magnitude and direction', 'chemical reactivity',
        'chemical reactions', 'environmental effects', 'uses and environmental effects',
        'excluding structure', 'special reference',
        'acidic nature', 'general and particular solutions',
        'optimal solutions', 'feasible/infeasible regions', 'concept', 'concepts',
        'basics', 'fundamentals', 'principles', 'characteristics', 'features',
        'advantages', 'disadvantages', 'limitations', 'merits', 'demerits',
        'significance', 'importance', 'scope', 'need', 'objectives', 'outcomes',
        'derivation', 'derivations', 'numericals', 'problems', 'exercises',
        'practical', 'practicals', 'experiment', 'experiments', 'tutorial',
        'tutorials', 'assignment', 'assignments', 'case study', 'case studies',
        'identification of primary', 'secondary and tertiary alcohols',
        'secondary and tertiary amines', 'exponential', 'lines',
    }

    # Delimiters used to split a line containing multiple topics
    DELIMITERS_REGEX = r'[\,\;\t|]|\s+[\u2022\u2023\u25cf\u25aa\u25b6\u00b7\*\-–—]\s+|\s+[\-–—]+(?=[A-Za-z])|\s*\u2022\s*|\s*\u2023\s*|\s*\u25cf\s*|\s*\u25aa\s*|\s*\u00b7\s*'

    def parse(self, raw_text: str) -> List[Dict[str, Any]]:
        """
        Parses raw text or OCR extractions into a structured syllabus:
        [
            {
                "unit_title": "Unit 1: Quantum Mechanics",
                "topics": ["Wave-particle duality", "de Broglie wavelength", ...]
            },
            ...
        ]
        """
        if not raw_text or not raw_text.strip():
            return []

        lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
        units: List[Dict[str, Any]] = []
        current_unit: Dict[str, Any] = {"unit_title": "General Topics", "topics": []}
        in_references_block = False

        for line in lines:
            # Check if entering reference books or bibliography block
            if re.match(r'^(?:prescribed\s*)?(?:text\s*books?|reference\s*books?|references|readings?|bibliography)\s*[:=]?', line, re.IGNORECASE):
                in_references_block = True
                continue

            # Check if this line is a unit header
            is_unit_header = False
            for pattern in self.UNIT_PATTERNS:
                match = re.match(pattern, line, re.IGNORECASE)
                if match:
                    in_references_block = False  # Reset references block on new unit
                    if current_unit["topics"]:
                        units.append(current_unit)
                    unit_num = match.group(1).strip()
                    unit_desc = match.group(2).strip() if len(match.groups()) > 1 and match.group(2) else ""
                    # Clean unit description from trailing hours/credits
                    for pat in self.CLEANUP_REGEXES:
                        unit_desc = re.sub(pat, '', unit_desc, flags=re.IGNORECASE).strip()
                    unit_desc = re.sub(r'^[\s:.\-\u2013\u2014]+', '', unit_desc).strip()
                    title = f"Unit {unit_num}" + (f": {unit_desc}" if unit_desc else "")
                    current_unit = {"unit_title": title, "topics": []}
                    is_unit_header = True
                    break

            if is_unit_header:
                continue

            if in_references_block:
                continue

            # Check if this line is administrative boilerplate
            if self._is_metadata_line(line):
                continue

            # Process topics inside the current unit
            extracted_topics = self._extract_topics_from_line(line)
            for t in extracted_topics:
                clean_t = self._clean_topic(t)
                if self._is_valid_topic(clean_t):
                    # Check for duplicates case-insensitively
                    existing_lower = [x.lower() for x in current_unit["topics"]]
                    if clean_t.lower() not in existing_lower:
                        current_unit["topics"].append(clean_t)

        if current_unit["topics"]:
            units.append(current_unit)

        # Clean up empty or redundant units
        filtered_units = [u for u in units if u["topics"]]

        # If only "General Topics" exists and has topics, rename cleanly if possible
        if len(filtered_units) == 1 and filtered_units[0]["unit_title"] == "General Topics":
            filtered_units[0]["unit_title"] = "Syllabus Topics"

        return filtered_units

    def _is_metadata_line(self, line: str) -> bool:
        clean = line.strip()
        for pat in self.METADATA_PATTERNS:
            if re.match(pat, clean, re.IGNORECASE):
                return True
        return False

    def _extract_topics_from_line(self, line: str) -> List[str]:
        # Remove hour/credit marks first
        for pat in self.CLEANUP_REGEXES:
            line = re.sub(pat, '', line, flags=re.IGNORECASE).strip()

        # Strip parenthetical notes/examples BEFORE splitting on commas/semicolons
        # e.g. "Gauss's law (straight wire, infinite sheet)" -> "Gauss's law"
        line = re.sub(r'\s*\([^()]*\)', '', line).strip()
        # Handle unclosed trailing parenthesis from messy OCR/HTML
        line = re.sub(r'\s*\([^()]*$', '', line).strip()

        # Split glued sentence boundaries from messy HTML/PDF tables:
        # e.g. "ethanol.Phenols" -> "ethanol. Phenols", "KMnO4.Lanthanides" -> "KMnO4. Lanthanides"
        line = re.sub(r'([a-z0-9])\.([A-Z][a-z])', r'\1, \2', line)
        # Split clean sentence periods inside syllabus topic paragraphs (e.g. "compounds. Bonding")
        line = re.sub(r'(?<=[a-z]{3})\.\s+(?=[A-Z])', ', ', line)

        # Split inline numbering like "1. First law 2. Second law 3. Third law"
        line = re.sub(r'(?<=\w)\s+(\d+[\.\)])\s+', r', \1 ', line)

        # Normalize inline "Subject: aspect1, aspect2" blocks so Subject itself is preserved cleanly
        # e.g. "Alcohols: Nomenclature, uses" -> ["Alcohols", "Nomenclature", "uses"]
        line = re.sub(r'([A-Za-z][A-Za-z0-9\s,&/\-]{2,45}):\s+', r'\1, ', line)

        # Split by delimiters: commas, semicolons, bullets, tabs, pipes, or spaced dashes
        parts = re.split(self.DELIMITERS_REGEX, line)
        if parts and len(parts) > 1:
            return [p.strip() for p in parts if p.strip()]

        return [line]

    def _clean_topic(self, topic: str) -> str:
        # Strip leading numeric or outline index: e.g. "1.", "1.1", "1)", "(1)", "1 - "
        t = re.sub(r'^\(?[0-9]+(?:\.[0-9]+)*\)?[.)\-:]\s*', '', topic).strip()
        # Strip leading single-letter index: e.g. "(a)", "a)", "a."
        t = re.sub(r'^\(?[a-zA-Z]\)[.)\-:]\s*|^[a-zA-Z][.)]\s+', '', t).strip()
        # Strip leading roman numerals: e.g. "(iv)", "iv.", "ii)"
        t = re.sub(r'^\(?[ivxIVX]+\)[.)\-:]\s*|^[ivxIVX]+[.)]\s+', '', t).strip()
        # Strip leading bullets and symbols: e.g. "•", "▪", "*", "-", ">"
        t = re.sub(r'^[\u2022\u2023\u25cf\u25aa\u25b6\u00b7\*\-–—+>#]+\s*', '', t).strip()
        # Strip trailing punctuation
        t = re.sub(r'[\s:;.,\-–—]+$', '', t).strip()
        # Collapse multiple spaces
        t = re.sub(r'\s+', ' ', t).strip()

        # Strip noisy trailing generic sub-labels (e.g. "Coordination compounds -Introduction")
        t = self.TRAILING_ASPECT_RE.sub('', t).strip()

        # Strip syllabus wrapper prefixes (e.g. "Concept of collision theory" -> "collision theory")
        for _ in range(2):
            unwrapped = self.WRAPPER_PREFIX_RE.sub('', t).strip()
            if unwrapped and unwrapped != t and len(unwrapped) >= 3:
                t = re.sub(r'^[\-–—:\s]+', '', unwrapped).strip()
            else:
                break

        # Strip leftover leading/trailing punctuation or dangling dashes
        t = re.sub(r'^[\-–—:.,;\s]+|[\s:;.,\-–—]+$', '', t).strip()

        # Trim boundary stopwords and irrelevant trailing city/state campus stamps
        words = t.split()
        # Trim leading grammatical stopwords (keeping if single word so _is_valid_topic catches it cleanly)
        while len(words) > 1 and words[0].lower().strip('.,:;') in self.BOUNDARY_STOPWORDS:
            words.pop(0)

        # Trim trailing stopwords (preserve uppercase single-letter identifiers like "Vitamin A")
        while len(words) > 1:
            last_raw = words[-1].strip('.,:;')
            last_low = last_raw.lower()
            if last_low in self.BOUNDARY_STOPWORDS:
                if last_low == 'a' and last_raw == 'A':
                    break
                words.pop()
            else:
                break

        # Strip trailing two-word location stamps like "Data Science Madhya Pradesh" or "New Delhi"
        if len(words) >= 3:
            last_two = f"{words[-2].lower()} {words[-1].lower()}"
            prev_word = words[-3].lower()
            if last_two in self.LOCATION_NOISE_WORDS and prev_word not in self.CONNECTING_PREPOSITIONS:
                words = words[:-2]

        # Strip trailing single-word city/state noise (e.g. "Data Science Bhopal" -> "Data Science")
        # while keeping historical phrases like "Treaty of Allahabad"
        joined_low = " ".join(w.lower() for w in words)
        is_protected = any(phrase in joined_low for phrase in self.PROTECTED_LOCATION_PHRASES if phrase != 'bengaluru')
        while len(words) >= 2 and not is_protected:
            tail = words[-1].lower().strip('.,:;')
            prev = words[-2].lower().strip('.,:;')
            if tail in self.LOCATION_NOISE_WORDS and prev not in self.CONNECTING_PREPOSITIONS:
                words.pop()
                joined_low = " ".join(w.lower() for w in words)
            else:
                break

        # Re-trim any newly exposed trailing stopword (except uppercase 'A')
        while len(words) > 1:
            last_raw = words[-1].strip('.,:;')
            last_low = last_raw.lower()
            if last_low in self.BOUNDARY_STOPWORDS and not (last_low == 'a' and last_raw == 'A'):
                words.pop()
            else:
                break

        t = " ".join(words).strip()
        t = re.sub(r'[\s:;.,\-–—]+$', '', t).strip()
        return t

    def _is_valid_topic(self, topic: str) -> bool:
        if not topic:
            return False
        # Ignore extremely short fragments or long conversational blog prose
        if len(topic) < 3 or len(topic) > 110:
            return False
        # Ignore strings that are purely digits or symbols
        if re.match(r'^[0-9\W_]+$', topic):
            return False

        low = topic.lower().strip()
        # Reject standalone stopwords or phrases made solely of stopwords
        if low in self.STOPWORDS:
            return False
        tokens = [w.lower().strip('.,:;!?()[]{}"\'') for w in topic.split() if w.strip()]
        if tokens and all(tok in self.STOPWORDS for tok in tokens):
            return False

        # Reject standalone city/state/location noise (unless a protected academic phrase)
        if low in self.LOCATION_NOISE_WORDS:
            return False
        if tokens and all(tok in self.LOCATION_NOISE_WORDS or tok in self.STOPWORDS for tok in tokens):
            return False

        # Ignore standalone keywords, generic syllabus sub-labels, and table/web noise
        ignored_keywords = {
            'unit', 'units', 'module', 'modules', 'chapter', 'chapters',
            'section', 'part', 'topics', 'key topics', 'subtopics',
            'syllabus', 'contents', 'overview', 'introduction', 'conclusion',
            'summary', 'hours', 'credits', 'marks', 'periods', 'weightage',
            'references', 'textbooks', 'none', 'null', 'undefined',
            'click here', 'download', 'read more', 'view', 'pdf', 'link',
            's.no', 'sr. no', 'sl. no', 'course outcomes', 'learning objectives'
        }
        if low in ignored_keywords or low in self.GENERIC_SECTION_LABELS:
            return False
        return True
