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
        r'^(?:semester|academic\s*year|term)\s*[:=]?\s*[0-9ivx]+.*$',
        r'^(?:department|faculty|school|university|college|institute|board)\s+of\b.*$',
        r'^(?:prescribed\s*)?(?:text\s*books?|reference\s*books?|references|readings?|bibliography)\s*[:=]?.*$',
        r'^(?:course\s*)?(?:objective|outcomes?|prerequisites?|assessment|evaluation|grading)\s*[:=]?.*$',
        r'^(?:instructor|lecturer|professor|teacher)\s*[:=].*$',
    ]

    # Removal of hour and credit annotations inside lines
    CLEANUP_REGEXES = [
        r'\(?(?:[0-9]+\s*(?:hours|hrs|credits|lectures|marks|periods|sessions))\)?',
        r'\[[0-9]+\s*(?:hours|hrs|marks|credits)\]',
        r'\{[0-9]+\s*(?:hours|hrs|marks|credits)\}',
    ]

    # Delimiters used to split a line containing multiple topics
    DELIMITERS_REGEX = r'[\,\;\t|]|\s+[\u2022\u2023\u25cf\u25aa\u25b6\u00b7\*\-–—]\s+|\s*\u2022\s*|\s*\u2023\s*|\s*\u25cf\s*|\s*\u25aa\s*|\s*\u00b7\s*'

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

        # Split inline numbering like "1. First law 2. Second law 3. Third law"
        line = re.sub(r'(?<=\w)\s+(\d+[\.\)])\s+', r', \1 ', line)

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
        # Ignore standalone keywords and table/web noise that are not concepts
        ignored_keywords = {
            'unit', 'units', 'module', 'modules', 'chapter', 'chapters',
            'section', 'part', 'topics', 'key topics', 'subtopics',
            'syllabus', 'contents', 'overview', 'introduction', 'conclusion',
            'summary', 'hours', 'credits', 'marks', 'periods', 'weightage',
            'references', 'textbooks', 'none', 'null', 'undefined',
            'click here', 'download', 'read more', 'view', 'pdf', 'link',
            's.no', 'sr. no', 'sl. no'
        }
        if topic.lower() in ignored_keywords:
            return False
        return True
