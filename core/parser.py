"""
Syllabus Parser Module for WikiSyllabus
Extracts structured hierarchy (Units, Topics, Concepts) from academic syllabus text.
"""

import re
from typing import List, Dict, Any

class SyllabusParser:
    UNIT_PATTERNS = [
        r'^(?:unit|module|chapter|section|part)\s*[-:]?\s*([0-9ivxlcdm]+)[\s:.\-—]+(.*)$',
        r'^(?:unit|module|chapter)\s*([0-9ivxlcdm]+)$',
    ]

    CLEANUP_REGEXES = [
        r'\(?(?:[0-9]+\s*(?:hours|hrs|credits|lectures|marks|periods))\)?',
        r'\[[0-9]+\s*(?:hours|hrs|marks)\]',
        r'^[0-9]+[.)\-]\s*',
        r'^[•\-\*–—]\s*',
    ]

    def parse(self, raw_text: str) -> List[Dict[str, Any]]:
        """
        Parses raw text into a structured syllabus:
        [
            {
                "unit_title": "Unit 1: Classical Mechanics",
                "topics": ["Newton's laws of motion", "Conservation of momentum", ...]
            },
            ...
        ]
        """
        lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
        units = []
        current_unit = {"unit_title": "General Topics", "topics": []}

        for line in lines:
            # Check if this line starts a new unit or chapter
            is_unit_header = False
            for pattern in self.UNIT_PATTERNS:
                match = re.match(pattern, line, re.IGNORECASE)
                if match:
                    if current_unit["topics"]:
                        units.append(current_unit)
                    unit_num = match.group(1).strip()
                    unit_desc = match.group(2).strip() if len(match.groups()) > 1 and match.group(2) else ""
                    title = f"Unit {unit_num}" + (f": {unit_desc}" if unit_desc else "")
                    current_unit = {"unit_title": title, "topics": []}
                    is_unit_header = True
                    break

            if is_unit_header:
                continue

            # Process topics inside the current unit
            topics = self._extract_topics_from_line(line)
            for t in topics:
                clean_t = self._clean_topic(t)
                if clean_t and len(clean_t) > 2 and clean_t.lower() not in [x.lower() for x in current_unit["topics"]]:
                    current_unit["topics"].append(clean_t)

        if current_unit["topics"]:
            units.append(current_unit)

        # If only "General Topics" exists and empty, return empty
        if len(units) == 1 and not units[0]["topics"]:
            return []

        return units

    def _extract_topics_from_line(self, line: str) -> List[str]:
        # Remove hour/credit marks
        for pat in self.CLEANUP_REGEXES:
            line = re.sub(pat, '', line, flags=re.IGNORECASE).strip()

        # Split on commas, semicolons, or em-dashes if it's a list of topics
        if ',' in line or ';' in line:
            parts = re.split(r'[,;]+', line)
            return [p.strip() for p in parts if p.strip()]
        return [line]

    def _clean_topic(self, topic: str) -> str:
        # Strip leading numbers, bullets, brackets
        t = re.sub(r'^[0-9]+[.)\-]\s*', '', topic).strip()
        t = re.sub(r'^[•\-\*–—]\s*', '', t).strip()
        t = re.sub(r'\s+', ' ', t).strip()
        return t
