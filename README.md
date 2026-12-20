<div align="center">

# WikiSyllabus

<p align="center">
  <img src="public/logo.png" alt="WikiSyllabus Official EduWiki Emblem" width="160" height="160" />
</p>

### Transform Academic Syllabi, PDFs, Photos & Course URLs into Structured, Multilingual Wikimedia Learning Pathways

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](LICENSE)
[![Toolcounter Views](https://toolcounter.toolforge.org/badge.php?tool=wikisyllabus&page=index)](https://toolcounter.toolforge.org/dashboard.php?tool=wikisyllabus)
[![Python Version](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-3776AB.svg?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Wikimedia Toolforge](https://img.shields.io/badge/Wikimedia-Toolforge%20Live-990000.svg?style=for-the-badge&logo=wikipedia&logoColor=white)](https://wikisyllabus.toolforge.org)
[![Wikimedia GitLab](https://img.shields.io/badge/Wikimedia-GitLab%20Repo-FC6D26.svg?style=for-the-badge&logo=gitlab&logoColor=white)](https://gitlab.wikimedia.org/toolforge-repos/wikisyllabus)
[![EduWiki Hub Cohort 2](https://img.shields.io/badge/EduWiki%20Hub-Mentorship%20Cohort%202-00af89.svg?style=for-the-badge&logo=wikimediafoundation&logoColor=white)](https://meta.wikimedia.org/wiki/Wikipedia_%26_Education_User_Group/EduWiki_Hub/Mentorship_program/Cohort_2)
[![Lead Developer](https://img.shields.io/badge/Developer-Gautam%20Kumar%20Maurya-0052cc.svg?style=for-the-badge&logo=wikipedia)](https://meta.wikimedia.org/wiki/User:Gkm563)
[![Project Mentor](https://img.shields.io/badge/Mentor-Suyash%20Dwivedi-blueviolet.svg?style=for-the-badge&logo=wikipedia)](https://meta.wikimedia.org/wiki/User:Suyash.dwivedi)
[![Vercel Mirror](https://img.shields.io/badge/Live%20Demo-Vercel-000000.svg?style=for-the-badge&logo=vercel&logoColor=white)](https://wikisyllabus.vercel.app)
[![Status: Public Testing](https://img.shields.io/badge/Status-Testing%20Phase%20%7C%20Feedback%20Welcome-f59e0b.svg?style=for-the-badge)](https://gitlab.wikimedia.org/toolforge-repos/wikisyllabus/-/issues)

</div>

> [!NOTE]
> **Active Testing Phase — Still in Development (Not Final):** WikiSyllabus is currently a work in progress and undergoing active testing. If you have any suggestions, feature ideas, syllabus edge cases, or bug reports, please share them via [Wikimedia GitLab Issues](https://gitlab.wikimedia.org/toolforge-repos/wikisyllabus/-/issues), [GitHub Issues](https://github.com/gkm563/wikisyllabus/issues), or on Meta-Wiki ([`User_talk:Gkm563`](https://meta.wikimedia.org/wiki/User_talk:Gkm563) · [`User:Suyash.dwivedi`](https://meta.wikimedia.org/wiki/User:Suyash.dwivedi)).

---

## Table of Contents

- [Overview](#overview)
- [EduWiki Hub Mentorship Program (Cohort 2)](#eduwiki-hub-mentorship-program-cohort-2)
- [Key Features](#key-features)
- [Architecture & Workflow](#architecture--workflow)
- [Supported Wikimedia Sister Projects](#supported-wikimedia-sister-projects)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Local Installation](#local-installation)
  - [Running Automated Tests](#running-automated-tests)
- [Wikimedia Toolforge & Container Deployment](#wikimedia-toolforge--container-deployment)
- [REST API Reference](#rest-api-reference)
- [Security & Production Hardening](#security--production-hardening)
- [Project Attribution & Governance](#project-attribution--governance)
- [Contributing](#contributing)
- [Disclaimer](#disclaimer)
- [License](#license)

---

## Overview

**WikiSyllabus** is an open-source educational syllabus mapper and multilingual knowledge discovery platform built for **Wikimedia Toolforge** (`Gautam Kumar Maurya Tools`). Instead of searching Google topic by topic and landing on fragmented blogs or ads, students, educators, and Wikimedia contributors can paste a course outline, submit a university syllabus URL, upload a **PDF document**, or drop a **textbook photo**—and immediately read verified, peer-reviewed Wikimedia articles in their preferred languages.

WikiSyllabus parses academic units and concepts while stripping syllabus noise (administrative headers, stopwords, and exam-city stamps), reconciles every topic to canonical **Wikidata entities (`Q-IDs`)**, resolves articles across primary, alternative, cross-check, and up to 5 extra reader languages (including unnotified and classical Wikipedia languages via manual Wiki Codes), highlights **Featured** (`Q17437796`) and **Good** (`Q17437798`) articles, and links directly to **Wikibooks**, **Wikiversity**, **Wiktionary**, and **Wikimedia Commons**.

---

## EduWiki Hub Mentorship Program (Cohort 2)

WikiSyllabus was conceived, engineered, and built as part of the **[Wikipedia & Education User Group — EduWiki Hub Mentorship Program (Cohort 2)](https://meta.wikimedia.org/wiki/Wikipedia_%26_Education_User_Group/EduWiki_Hub/Mentorship_program/Cohort_2)**.

Under this mentorship initiative:
- **Mentee & Lead Developer**: **Gautam Kumar Maurya** ([`User:Gkm563`](https://meta.wikimedia.org/wiki/User:Gkm563)), Prayagraj Wikimedia developer — architected and implemented the core Python reconciliation engine, academic noise-filtering parser, multilingual quality/cross-check pipeline, client-side PDF & OCR extraction, and Toolforge/Vercel production infrastructure.
- **Project Mentor**: **Suyash Dwivedi** ([`User:Suyash.dwivedi`](https://meta.wikimedia.org/wiki/User:Suyash.dwivedi)) — provided Wikimedia movement guidance, Toolforge architecture mentorship, community feedback, and open-education alignment throughout Cohort 2.

---

## Key Features

- **4-Way Academic Syllabus Input & Clear Scan Feedback**:
  - **Text / Topic Lists**: Paste university syllabi, chapters, units, or comma-separated topics.
  - **Direct Syllabus URL Extraction**: Paste any public `https://` syllabus webpage link; WikiSyllabus safely extracts structured tables, units, and lists while discarding navigation chrome (and caches extracted pages across page turns).
  - **PDF Syllabus Upload (Client-Side)**: Upload `.pdf` syllabus files up to 25 MB. Extracted directly in the browser using `PDF.js` with automatic `Tesseract.js` OCR fallback for scanned image-only PDFs—zero server file storage required.
  - **Image / Photo OCR (Client-Side)**: Drag-and-drop, browse, or press `Ctrl+V` to paste screenshots and textbook photos using WebAssembly OCR (`eng`, `hin`, `eng+hin`).
  - **Instant Post-Scan Completion Feedback**: Displays a clear completion banner with extracted page/line counts across PDF, scanned PDF OCR, image OCR, sample image, and plain-text (`.txt`/`.md`) uploads.
- **Full Multi-Page Syllabus Pagination (100+ Topics)**:
  - Automatically paginates large syllabi in fast 30-topic pages with top and bottom `Prev`, numbered page buttons, `Next` controls, and one-click parallel **Load All** (batch-fetching remaining pages and merging units seamlessly into a single view for reading or export).
- **Smart Academic Filtering & Noise Removal**:
  - Automatically skips administrative boilerplate (marks, credits, bibliography, page footers), grammatical stopwords (`of`, `the`, `in`, `a`, `we`, `or`, etc.), and standalone or trailing campus/city location stamps (e.g., `"Bhopal"` or `"Data Science Bhopal"` -> `"Data Science"`), while preserving genuine academic/historical phrases (`Laws of Thermodynamics`, `Delhi Sultanate`, `Treaty of Allahabad`).
- **Multilingual Priority & Unnotified Wiki Code Support**:
  - Choose **Primary Language**, **Alternative Language**, **Cross-Check Language**, plus **5 Alternate Reader Language** slots.
  - Direct **Wiki Code Priority** input accepts any Wikimedia language code—including regional, classical, and unnotified editions such as Sanskrit (`sa`), Awadhi (`awa`), Bhojpuri (`bho`), Maithili (`mai`), Konkani (`gom`), Brazilian Portuguese (`pt`), Spanish (`es`), and 65+ cataloged languages.
  - **English Pivot Translation** helps map non-English or regional syllabi to canonical Wikidata entities accurately.
- **Peer-Reviewed Quality Highlighting & 5-Wikipedia Cross-Check**:
  - Detects official Wikidata badges (`Q17437796` **Featured Article**, `Q17437798` **Good Article**, `Q17559452` Recommended Article) and alerts students when another Wikipedia edition has a higher-rated peer-reviewed article.
  - Side-by-side comparison links across up to **5 Wikipedias**.
- **Wikimedia-Native Export & UX**:
  - **MediaWiki Wikitext (`.wiki`)**: Clean Wikimedia markup (`==`, `===`, `'''`, `[url title]`, `[[d:Special:EntityPage/Q...|Q...]]`) ready to paste onto Wikipedia, Meta-Wiki, or EduWiki pages.
  - **Structured JSON (`.json`)**: Machine-readable export for LMS or research workflows.
  - **Publication-Grade PDF Print**: Clean A4 study-guide print stylesheet.
  - **Light & Night Mode**, persistent browser cookies (`ws_*`), floating Top/Bottom navigation buttons, and Wikimedia Toolforge **Toolcounter** analytics (`toolcounter.toolforge.org`).

---

## Architecture & Workflow

```mermaid
flowchart TD
    A["Syllabus Input: Text / URL / PDF (PDF.js) / Photo (Tesseract.js)"] --> B["Academic Parser (Unit Detection, Stopword & City Noise Filter)"]
    B --> C["Language Validation & Concurrent Pipeline (Engine)"]
    C --> D["Stage 0 & 1: Batch Wikipedia Lookup, Search & English Pivot"]
    D --> E["Stage 2: Batch Wikidata Entity Sitelinks & Quality Badges"]

    subgraph Wikimedia Sister Projects
        E --> F1["Wikipedia Summaries & Thumbnails (Primary -> Alt -> Universal Fallback)"]
        E --> F2["5-Wikipedia Cross-Check & Featured/Good Quality Highlight"]
        E --> F3["Wikibooks, Wikiversity, Wiktionary & Wikimedia Commons Links"]
    end

    F1 --> G["XSS-Escaped Pathway Renderer"]
    F2 --> G
    F3 --> G
    G --> H["Interactive UI + MediaWiki (.wiki) / JSON / A4 PDF Export"]
```

---

## Supported Wikimedia Sister Projects

| Project | Purpose in WikiSyllabus |
| ------- | ----------------------- |
| **Wikipedia** | Primary, alternative, and universal-fallback encyclopedic articles across 300+ languages. |
| **Wikidata** | Canonical concept Q-IDs, multilingual sitelink discovery, and Featured/Good Article quality badges. |
| **Wikibooks** | Open textbooks and structured study manuals when available. |
| **Wikiversity** | Interactive learning modules and university course materials. |
| **Wiktionary** | Lexical definitions, pronunciation, and terminology reference. |
| **Wikimedia Commons** | Educational diagrams, visual schematics, and topic categories. |

---

## Getting Started

### Prerequisites

- **Python 3.10+** (verified on Python 3.10, 3.11, 3.12, and 3.13)
- **Git**
- A modern web browser (Chrome, Firefox, Edge, Safari)

### Local Installation

1. **Clone the repository** (from Wikimedia GitLab or GitHub):
   ```bash
   git clone https://gitlab.wikimedia.org/toolforge-repos/wikisyllabus.git
   # Or GitHub mirror:
   # git clone https://github.com/gkm563/wikisyllabus.git
   cd wikisyllabus
   ```

2. **Create and activate a virtual environment**:
   ```bash
   python -m venv venv
   # Linux / macOS:
   source venv/bin/activate
   # Windows PowerShell:
   .\venv\Scripts\Activate.ps1
   ```

3. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Start the local server**:
   ```bash
   python app.py
   ```
   Visit `http://localhost:8000` in your browser.

### Running Automated Tests

Run the 21-test unit, parser, security, pagination, and HTTP server test suite (runs offline/deterministically without external API flakiness):

```bash
python test_wikisyllabus.py
```

To optionally include live Wikimedia & translation API integration calls:

```bash
RUN_LIVE_TESTS=1 python test_wikisyllabus.py
```

---

## Wikimedia Toolforge & Container Deployment

WikiSyllabus is live on **Wikimedia Toolforge** ([wikisyllabus.toolforge.org](https://wikisyllabus.toolforge.org)) with its official source repository on [Wikimedia GitLab](https://gitlab.wikimedia.org/toolforge-repos/wikisyllabus), and also supports containerized **Docker** deployments:

- **Toolforge WSGI (`app.py`)**: Exposes PEP 3333 `app` and `application` callables for Kubernetes `python3.13` uWSGI webservices (`webservice` / `toolforge jobs`).
- **CI Pipelines**: Configured for both Wikimedia GitLab CI (`.gitlab-ci.yml`) and GitHub Actions (`.github/workflows/ci.yml`).
- **`Procfile`**: Launches `web: python3 app.py` listening on `0.0.0.0:$PORT` (default `8000`).
- **`Dockerfile`**: Runs as non-root user `wikisyllabus` on Python 3.12-slim with built-in health probe (`GET /api/health`).
- **`toolinfo.json`**: Toolforge metadata targeting `https://wikisyllabus.toolforge.org` and `https://gitlab.wikimedia.org/toolforge-repos/wikisyllabus`.
- **Wikimedia API Etiquette**: Sends explicit Toolforge `User-Agent` headers on outbound Wikimedia requests, uses bounded worker pools and batched 50-item API requests, and bounds in-memory caches (`<= 2500` entries) for stable long-running Toolforge pods.

### Running with Docker / Docker Compose

```bash
docker build -t wikisyllabus .
docker run -d -p 8000:8000 --name wikisyllabus-app wikisyllabus
```

Or via Compose:

```bash
docker compose up -d
```

### Vercel Deployment

A serverless mirror (`api/index.py`, `api/process.py`, `api/health.py`, `public/index.html`) is configured via `vercel.json` and hosted at [https://wikisyllabus.vercel.app](https://wikisyllabus.vercel.app).

---

## REST API Reference

### 1. Map Syllabus (`POST /api/process`)

- **Content-Type**: `application/json`
- **Maximum Request Size**: `512 KB`

#### Request Body
```json
{
  "syllabus": "Unit 1: Quantum Physics\nWave-particle duality, Schrödinger equation\nUnit 2: Thermodynamics\nCarnot cycle, Entropy",
  "target_lang": "hi",
  "fallback_lang": "en",
  "cross_lang": "es",
  "compared_langs": ["en", "hi", "es", "fr", "sa"],
  "use_pivot": true,
  "page": 1,
  "page_size": 30
}
```
- `page` *(optional, default `1`)*: Page number for syllabi exceeding 30 topics.
- `page_size` *(optional, default `30`, clamped `5..50`)*: Topics resolved per page.

#### Response (`200 OK`)
Returns `success`, `target_lang`, `fallback_lang`, `cross_lang`, `stats` (`total_topics`, `total_detected`, `exact_matches`, `fallback_matches`, `coverage_pct`, `page`, `total_pages`), `pagination` (`page`, `page_size`, `total_topics`, `total_pages`, `start_index`, `end_index`, `has_prev`, `has_next`), and structured `units` containing each topic's `qid`, `wikidata_url`, `status`, `quality`, `article`, `compared_wikis`, and sister-project links (`wikibooks`, `wikiversity`, `wiktionary`, `commons`).

### 2. Health Check (`GET /api/health` or `/healthz`)

- **Response (`200 OK`)**: `{"status": "healthy", "service": "WikiSyllabus", "app": "WikiSyllabus"}`

---

## Security & Production Hardening

- **Path Traversal Prevention**: Static asset resolution in `core/http_utils.py` (`resolve_safe_static_path`) rejects null bytes, `.`/`..` segments, encoded traversal sequences, and paths outside the static directory via `os.path.realpath` containment checks.
- **SSRF Guard with Redirect Validation**: `UrlSyllabusExtractor` blocks private, loopback, link-local, reserved, and multicast IP ranges at initial request AND re-validates every HTTP redirect target (`allow_redirects=False`, max 3 hops).
- **XSS Mitigation**: Frontend DOM rendering escapes all untrusted dynamic text (`escapeHtml`) and validates hyperlink protocols (`safeHref` allowing `http:` / `https:` only).
- **Input & Payload Guards**: Rejects malformed or negative `Content-Length` headers, caps JSON requests at `512 KB`, validates Wikipedia language codes (`^[a-z0-9\-]{1,16}$`), sends security response headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy`, `Permissions-Policy`), and avoids exposing raw internal exception strings in API errors.
- **Privacy-Preserving File Processing**: Uploaded PDFs and images are parsed/OCR'd 100% locally in the visitor's browser via `PDF.js` and `Tesseract.js` without uploading student files to any backend storage.

See [SECURITY.md](SECURITY.md) for responsible vulnerability reporting details.

---

## Project Attribution & Governance

- **Lead Developer & Author**: **Gautam Kumar Maurya** ([`User:Gkm563`](https://meta.wikimedia.org/wiki/User:Gkm563) · GitHub [@gkm563](https://github.com/gkm563))
- **Project Mentor**: **Suyash Dwivedi** ([`User:Suyash.dwivedi`](https://meta.wikimedia.org/wiki/User:Suyash.dwivedi) · GitHub [@SuyashDwivedi](https://github.com/SuyashDwivedi))
- **Mentorship Program**: [EduWiki Hub Mentorship Program — Cohort 2](https://meta.wikimedia.org/wiki/Wikipedia_%26_Education_User_Group/EduWiki_Hub/Mentorship_program/Cohort_2)
- **Visual Identity / Logo**: [EduWiki Hub Logo (without text)](https://commons.wikimedia.org/wiki/File:EduWiki_Hub_Logo_without_text.png) by [Muze'n](https://commons.wikimedia.org/wiki/User:Muze%27n), available under [CC0](https://creativecommons.org/publicdomain/zero/1.0/) on Wikimedia Commons.

---

## Contributing

WikiSyllabus is currently in its **active testing phase**, and all community feedback is welcome! Whether you encounter a tricky syllabus format, PDF/OCR layout, missing language code, or UI improvement idea, please open an issue on [Wikimedia GitLab Issues](https://gitlab.wikimedia.org/toolforge-repos/wikisyllabus/-/issues) or [GitHub Issues](https://github.com/gkm563/wikisyllabus/issues). For code contributions, please review [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines, test expectations, and Wikimedia Gerrit commit formatting rules.

---

## Disclaimer

WikiSyllabus is an educational syllabus exploration and learning-resource discovery tool. It is not an examination preparation platform, college or university admission service, ranking system, or guarantee of academic performance. All referenced articles and media come from community-maintained Wikimedia projects; students should study with critical understanding alongside official curricula and guidance from qualified educators.

WikiSyllabus is an independent open-source project built for the Wikimedia educational community and is not an official product of, nor endorsed by, the Wikimedia Foundation.

---

## License

WikiSyllabus is open-source software licensed under the **MIT License**. See [LICENSE](LICENSE) for full details.
