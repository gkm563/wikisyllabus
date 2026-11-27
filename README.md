# WikiSyllabus

> **Intelligent Syllabus-Based Discovery and Mapping of Open Educational Resources Across Wikimedia Projects**

[![Toolforge](https://img.shields.io/badge/hosted-Toolforge-990000.svg)](https://wikisyllabus.toolforge.org/)
[![License: GPL-3.0](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Powered by Wikidata](https://img.shields.io/badge/knowledge_graph-Wikidata-339966.svg)](https://www.wikidata.org/)
[![Author: Gautam Kumar Maurya](https://img.shields.io/badge/Author-Gautam%20Kumar%20Maurya-blue)](https://meta.wikimedia.org/wiki/User:Gautam_Kumar_Maurya)

## Overview
**WikiSyllabus** is created and developed by **Gautam Kumar Maurya** to bridge academic curricula and the Wikimedia movement. Students and teachers paste or upload their curriculum syllabus, and WikiSyllabus automatically parses units and concepts, resolves their canonical **Wikidata Q-IDs**, and builds a structured, topic-wise learning pathway with curated Wikipedia articles, Wikibooks, Wikiversity modules, and Wikimedia Commons diagrams.

### Key Capabilities
- **Universal Syllabus Parsing**: Automatically extracts Units, Modules, Chapters, and Topics from syllabus text.
- **Wikidata Reconciliation**: Discovers the canonical Wikidata Q-ID (e.g. `Q11982` for Photosynthesis) representing the concept.
- **Multilingual Fallback Engine**:
  - Request articles in your preferred language (e.g., Hindi `hi`, Bengali `bn`, Marathi `mr`, etc.).
  - If a concept does not yet exist in your target language, the engine falls back to an alternative language (e.g., English `en`), while flagging the topic as an **open translation opportunity** for student WikiClubs!
- **Cross-Project Discovery**: Directly maps textbooks from **Wikibooks**, courses from **Wikiversity**, and diagrams from **Wikimedia Commons**.
- **Export Options**: Export learning pathways to Markdown, JSON, or printable study guides.

---

## Technical Architecture

```text
[Syllabus Input] 
      │
      ▼
[Syllabus Parser] ──────> Extracts Units, Chapters, & Topics
      │
      ▼
[Wikidata Resolver] ────> Maps concepts to Wikidata Q-IDs via wbsearchentities
      │
      ▼
[Sitelink Engine] ──────> Resolves primary & fallback sitelinks across 300+ languages
      │
      ▼
[Wikimedia REST API] ───> Extracts lead paragraphs, thumbnails, & cross-project links
      │
      ▼
[Curated Pathway UI] ───> Interactive Learning Dashboard & Export
```

---

## Running Locally

Clone the repository and run:
```bash
cd wikisyllabus
python app.py
```
Open [http://localhost:8000](http://localhost:8000) in your web browser.

---

## Deploying to Wikimedia Toolforge

1. **Log in to Toolforge**:
   ```bash
   ssh <username>@login.toolforge.org
   become wikisyllabus
   ```

2. **Clone & Build**:
   ```bash
   toolforge build start https://gitlab.wikimedia.org/toolforge-repos/wikisyllabus.git
   ```

3. **Start Web Service**:
   ```bash
   toolforge webservice buildservice start
   ```

Your tool is instantly live at `https://wikisyllabus.toolforge.org/`!

---

## Authors & Credits
- **Lead Creator & Developer**: **Gautam Kumar Maurya** ([User:Gautam Kumar Maurya](https://meta.wikimedia.org/wiki/User:Gautam_Kumar_Maurya))
- **Project Mentor / Advisor**: **Suyash Dwivedi** ([User:Suyash.dwivedi](https://meta.wikimedia.org/wiki/User:Suyash.dwivedi))
