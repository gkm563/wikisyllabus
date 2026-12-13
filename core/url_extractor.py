"""
URL Syllabus Extractor for WikiSyllabus
Safely fetches public syllabus web pages and extracts structured units, chapters,
and topics from HTML tables, headings, and lists while filtering navigation noise.
"""

import html
import ipaddress
import re
import socket
import threading
import urllib.parse
from typing import Any, Dict, List, Optional

import requests


class UrlSyllabusExtractor:
    """Fetches public HTTP/HTTPS web pages and extracts clean syllabus text."""

    USER_AGENT = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    )
    MAX_BYTES = 1_500_000  # 1.5 MB cap
    TIMEOUT = 6
    _url_cache: Dict[str, Dict[str, Any]] = {}
    _url_cache_lock = threading.Lock()

    TABLE_NOISE_CELLS = {
        "unit", "units", "chapter", "chapters", "topic", "topics",
        "key topics", "subtopics", "sub-topics", "marks", "weightage",
        "hours", "periods", "credits", "s.no", "s. no.", "sr. no.", "sl. no.",
        "click here", "download", "view", "read more", "pdf", "link",
    }

    UNIT_OR_CHAPTER_RE = re.compile(
        r"^(?:unit|module|chapter|section|part)\s*[-:]?\s*(?:[0-9ivxlcdm]+)\b",
        re.IGNORECASE,
    )

    SUBJECT_HEADING_RE = re.compile(
        r"(?:syllabus|curriculum)\s+(?:for|of)\s+([A-Za-z0-9\s&/-]{2,50})",
        re.IGNORECASE,
    )

    BLOG_BOILERPLATE_RE = re.compile(
        r"^(?:check out|read more|related articles|faqs?|also read|subscribe|"
        r"login|sign up|search|home|blogs|my orders|my bag|store|"
        r"how to prepare|author at|download pdf)\b",
        re.IGNORECASE,
    )

    @staticmethod
    def is_url_input(raw_text: str) -> bool:
        """Returns True if raw_text is a single HTTP/HTTPS URL."""
        if not raw_text:
            return False
        stripped = raw_text.strip()
        if "\n" in stripped or " " in stripped:
            return False
        parsed = urllib.parse.urlparse(stripped)
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)

    @staticmethod
    def _is_safe_public_url(url: str) -> bool:
        """Blocks non-HTTP(S) schemes and private/loopback/link-local hosts (SSRF guard)."""
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False
        hostname = parsed.hostname
        if not hostname:
            return False
        if hostname.lower() in ("localhost", "localhost.localdomain"):
            return False

        try:
            infos = socket.getaddrinfo(hostname, None)
            for info in infos:
                ip_str = info[4][0]
                ip_obj = ipaddress.ip_address(ip_str)
                if (
                    ip_obj.is_private
                    or ip_obj.is_loopback
                    or ip_obj.is_link_local
                    or ip_obj.is_reserved
                    or ip_obj.is_multicast
                    or ip_obj.is_unspecified
                ):
                    return False
        except Exception:
            return False
        return True

    @staticmethod
    def _clean_html_fragment(fragment: str) -> str:
        text = re.sub(r"<[^>]+>", " ", fragment)
        text = html.unescape(text)
        return re.sub(r"\s+", " ", text).strip()

    def _extract_from_tables(self, clean_html: str) -> List[str]:
        """Extracts structured syllabus lines from HTML tables."""
        lines: List[str] = []
        tables = re.findall(r"<table[^>]*>.*?</table>", clean_html, flags=re.S | re.I)

        for tbl in tables:
            rows = re.findall(r"<tr[^>]*>(.*?)</tr>", tbl, flags=re.S | re.I)
            if len(rows) < 2:
                continue

            table_lines: List[str] = []
            valid_topic_rows = 0
            click_here_rows = 0

            for row in rows:
                raw_cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, flags=re.S | re.I)
                cells = [self._clean_html_fragment(c) for c in raw_cells]
                cells = [c for c in cells if c]
                if not cells:
                    continue

                # Check if link directory table ("Click here", "Download", etc.)
                if any(c.lower() in ("click here", "download", "view pdf") for c in cells):
                    click_here_rows += 1
                    continue

                # Skip column header rows like ["Unit", "Chapter", "Key Topics", "Marks"]
                if all(c.lower().rstrip(":") in self.TABLE_NOISE_CELLS or len(c) <= 2 for c in cells):
                    continue

                # Single-cell title banner row (e.g. "CBSE Class 12 Syllabus 2026-27 for Physics")
                if len(cells) == 1:
                    cell = cells[0]
                    if self.UNIT_OR_CHAPTER_RE.match(cell):
                        table_lines.append(cell)
                    continue

                # Filter numeric marks/hours cells from the row
                meaningful_cells: List[str] = []
                for cell in cells:
                    if re.match(r"^[0-9]{1,3}(?:\s*(?:marks|hrs|hours|periods))?$", cell, re.I):
                        continue
                    meaningful_cells.append(cell)

                if not meaningful_cells:
                    continue

                unit_parts: List[str] = []
                topic_parts: List[str] = []
                for cell in meaningful_cells:
                    if self.UNIT_OR_CHAPTER_RE.match(cell) and len(cell) < 95:
                        unit_parts.append(cell)
                    else:
                        topic_parts.append(cell)

                if unit_parts:
                    # Prefer the more specific Chapter heading if both Unit & Chapter are present,
                    # or keep Unit + Chapter combined cleanly.
                    header = unit_parts[-1]
                    table_lines.append(header)

                if topic_parts:
                    for tp in topic_parts:
                        if len(tp) >= 3 and tp.lower() not in self.TABLE_NOISE_CELLS:
                            table_lines.append(tp)
                            valid_topic_rows += 1

            # Accept table if it actually holds syllabus topics (not just a navigation/link table)
            if valid_topic_rows >= 2 and click_here_rows <= valid_topic_rows:
                lines.extend(table_lines)

        return lines

    def _extract_from_headings_and_lists(self, clean_html: str) -> List[str]:
        """Fallback extractor for non-table syllabus pages (headings + bulleted lists)."""
        # Prefer <main> or <article> content if present
        main_match = re.search(r"<main[^>]*>(.*?)</main>", clean_html, flags=re.S | re.I)
        if not main_match:
            main_match = re.search(r"<article[^>]*>(.*?)</article>", clean_html, flags=re.S | re.I)
        scope = main_match.group(1) if main_match else clean_html

        # Remove remaining nav/footer/header/aside inside scope
        scope = re.sub(
            r"<(nav|footer|header|aside|form)[^>]*>.*?</\1>",
            " ",
            scope,
            flags=re.S | re.I,
        )

        # Preserve line breaks at headings, list items, and paragraphs
        text = re.sub(r"<(?:h[1-6]|li|p|div|br|tr)[^>]*>", "\n", scope, flags=re.I)
        text = re.sub(r"<[^>]+>", " ", text)
        text = html.unescape(text)

        extracted: List[str] = []
        for raw_line in text.splitlines():
            line = re.sub(r"\s+", " ", raw_line).strip()
            if len(line) < 3 or len(line) > 350:
                continue
            if self.BLOG_BOILERPLATE_RE.match(line):
                continue
            # Skip navigation tokens / bracketed UI noise
            if line.startswith("{") or line.startswith(")") or line.startswith("//"):
                continue
            # Keep unit/chapter headers or comma/bullet separated topic lines
            if self.UNIT_OR_CHAPTER_RE.match(line):
                extracted.append(line)
            elif "," in line or ";" in line:
                # Ignore long conversational sentences
                words = line.split()
                if len(words) <= 45 and not line.lower().startswith(("you can ", "this year", "hence,", "for the ")):
                    extracted.append(line)

        return extracted

    def extract_from_url(self, url: str) -> Dict[str, Any]:
        """
        Fetches a public URL and extracts clean syllabus text suitable for SyllabusParser.
        Returns {"success": bool, "text": str, "title": str, "url": str, "error": Optional[str]}.
        """
        clean_url = url.strip()
        with self._url_cache_lock:
            if clean_url in self._url_cache:
                return dict(self._url_cache[clean_url])

        if not self._is_safe_public_url(clean_url):
            return {
                "success": False,
                "text": "",
                "title": "",
                "url": clean_url,
                "error": "Only public HTTP/HTTPS syllabus URLs are allowed.",
            }

        try:
            current_url = clean_url
            resp = None
            max_redirects = 3
            for _ in range(max_redirects + 1):
                resp = requests.get(
                    current_url,
                    headers={"User-Agent": self.USER_AGENT, "Accept-Language": "en-US,en;q=0.9"},
                    timeout=self.TIMEOUT,
                    stream=True,
                    allow_redirects=False,
                )
                if 300 <= resp.status_code < 400 and resp.headers.get("Location"):
                    next_url = urllib.parse.urljoin(current_url, resp.headers["Location"].strip())
                    resp.close()
                    if not self._is_safe_public_url(next_url):
                        return {
                            "success": False,
                            "text": "",
                            "title": "",
                            "url": clean_url,
                            "error": "Redirected syllabus URL is not a permitted public HTTP/HTTPS address.",
                        }
                    current_url = next_url
                    continue
                break

            if resp is None or (300 <= resp.status_code < 400):
                if resp is not None:
                    resp.close()
                return {
                    "success": False,
                    "text": "",
                    "title": "",
                    "url": clean_url,
                    "error": "Too many redirects while fetching the syllabus webpage.",
                }

            resp.raise_for_status()
            clean_url = current_url

            content_type = (resp.headers.get("Content-Type") or "").lower()
            if content_type and not any(t in content_type for t in ("text/", "html", "xml", "json")):
                resp.close()
                return {
                    "success": False,
                    "text": "",
                    "title": "",
                    "url": clean_url,
                    "error": f"Unsupported file type at URL ({content_type}). Please paste syllabus text or upload an image/PDF.",
                }

            chunks: List[bytes] = []
            total = 0
            for chunk in resp.iter_content(chunk_size=16384):
                if not chunk:
                    continue
                chunks.append(chunk)
                total += len(chunk)
                if total >= self.MAX_BYTES:
                    break
            resp.close()

            raw_bytes = b"".join(chunks)
            encoding = resp.encoding or "utf-8"
            page_text = raw_bytes.decode(encoding, errors="replace")

        except requests.Timeout:
            return {
                "success": False,
                "text": "",
                "title": "",
                "url": clean_url,
                "error": "Timed out fetching the syllabus webpage. Please copy and paste the syllabus text directly.",
            }
        except Exception:
            return {
                "success": False,
                "text": "",
                "title": "",
                "url": clean_url,
                "error": "Could not fetch the syllabus URL cleanly. Please copy and paste the syllabus text directly.",
            }

        # Plain text file shortcut
        if "text/plain" in (resp.headers.get("Content-Type") or "").lower():
            return {
                "success": True,
                "text": page_text.strip(),
                "title": clean_url.rsplit("/", 1)[-1] or clean_url,
                "url": clean_url,
                "error": None,
            }

        # Extract <title>
        title_match = re.search(r"<title[^>]*>(.*?)</title>", page_text, flags=re.S | re.I)
        page_title = self._clean_html_fragment(title_match.group(1)) if title_match else clean_url

        # Strip non-content tags
        clean_html = re.sub(
            r"<(script|style|noscript|svg|iframe)[^>]*>.*?</\1>",
            " ",
            page_text,
            flags=re.S | re.I,
        )

        # Strategy 1: Structured HTML Syllabus Tables
        lines = self._extract_from_tables(clean_html)

        # Strategy 2: Headings & Topic Lists if no structured tables found
        if len(lines) < 3:
            lines = self._extract_from_headings_and_lists(clean_html)

        extracted_text = "\n".join(lines).strip()
        if not extracted_text:
            return {
                "success": False,
                "text": "",
                "title": page_title,
                "url": clean_url,
                "error": "Could not extract syllabus topics from that webpage. Please copy and paste the syllabus text directly.",
            }

        res_payload = {
            "success": True,
            "text": extracted_text,
            "title": page_title,
            "url": clean_url,
            "error": None,
        }
        with self._url_cache_lock:
            if len(self._url_cache) > 50:
                self._url_cache.clear()
            self._url_cache[url.strip()] = res_payload
        return res_payload
