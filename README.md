<div align="center">

# WikiSyllabus

<p align="center">
  <img src="public/logo.png" alt="WikiSyllabus Official Emblem" width="160" height="160" />
</p>

### Transform Academic Syllabi into Structured, Multilingual Learning Pathways Powered by the Wikimedia Ecosystem

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](LICENSE)
[![Toolcounter Views](https://toolcounter.toolforge.org/badge.php?tool=wikisyllabus&page=index)](https://toolcounter.toolforge.org/dashboard.php?tool=wikisyllabus)
[![Python Version](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-3776AB.svg?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![CI Build Status](https://img.shields.io/badge/CI-Passing-brightgreen.svg?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/gkm563/wikisyllabus/actions)
[![Deploy with Vercel](https://img.shields.io/badge/Vercel-Live%20Deployment-000000.svg?style=for-the-badge&logo=vercel&logoColor=white)](https://wikisyllabus.vercel.app)
[![Wikimedia Toolforge](https://img.shields.io/badge/Wikimedia-Toolforge-990000.svg?style=for-the-badge&logo=wikipedia&logoColor=white)](https://toolhub.wikimedia.org)
[![Lead Author](https://img.shields.io/badge/Lead%20Author-Gautam%20Kumar%20Maurya-0052cc.svg?style=for-the-badge&logo=wikipedia)](https://meta.wikimedia.org/wiki/User:Gkm563)
[![Project Mentor](https://img.shields.io/badge/Project%20Mentor-Suyash%20Dwivedi-blueviolet.svg?style=for-the-badge&logo=wikipedia)](https://meta.wikimedia.org/wiki/User:Suyash.dwivedi)

</div>

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Architecture & Workflow](#architecture--workflow)
- [Project Attribution & Governance](#project-attribution--governance)
- [Supported Wikimedia Sister Projects](#supported-wikimedia-sister-projects)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Local Installation](#local-installation)
  - [Running Automated Tests](#running-automated-tests)
- [Container Deployment (Docker & Compose)](#container-deployment-docker--compose)
- [Cloud & Serverless Deployment](#cloud--serverless-deployment)
  - [Vercel Deployment](#vercel-deployment)
  - [Wikimedia Toolforge Deployment](#wikimedia-toolforge-deployment)
- [REST API Reference](#rest-api-reference)
- [Security & Performance](#security--performance)
- [Contributing](#contributing)
- [Code of Conduct](#code-of-conduct)
- [License](#license)

---

## Overview

**WikiSyllabus** is an open-source, high-performance educational discovery engine designed to bridge conventional academic curricula and the global Wikimedia knowledge movement.

By accepting course syllabi in either plain text or image format (via client-side WebAssembly OCR), WikiSyllabus reconciles course units, modules, and sub-topics against canonical **Wikidata entities** (`Q-IDs`). It dynamically assembles curated, multilingual learning pathways composed of:
1. **Wikipedia** encyclopedic summaries, thumbnails, and canonical article links.
2. **Wikibooks** open textbooks and chapter references.
3. **Wikiversity** interactive learning modules and lesson tracks.
4. **Wiktionary** linguistic definitions and etymologies.
5. **Wikimedia Commons** peer-reviewed educational diagrams and media.

WikiSyllabus is part of **Gautam Kumar Maurya Tools**, conceived, architected, and authored by Prayagraj Wikimedia developer **Gautam Kumar Maurya** ([User:Gkm563](https://meta.wikimedia.org/wiki/User:Gkm563)) and mentored by **Suyash Dwivedi** ([User:Suyash.dwivedi](https://meta.wikimedia.org/wiki/User:Suyash.dwivedi)).

---

## Key Features

- **Dual-Mode Syllabus Input**:
  - **Text Mode**: Paste course outlines, curricula, or topics directly.
  - **Image / Photo OCR**: Drag-and-drop or paste textbook photos and syllabus scans. Client-side OCR powered by `Tesseract.js` guarantees zero server-side file exposure and absolute user privacy.
- **Wikidata Reconciliation Engine**:
  - Direct SPARQL query resolution and MediaWiki Action API reconciliation (`wbsearchentities`).
  - Thread-safe memory caching layer to accelerate repeat queries and respect Wikimedia API etiquette.
- **Multilingual Knowledge Discovery with Smart Fallback**:
  - Primary target language selection across 300+ languages (e.g., Hindi `hi`, Bengali `bn`, Marathi `mr`, Tamil `ta`, Telugu `te`, Spanish `es`, French `fr`, German `de`).
  - Automatic alternative/fallback language resolution (e.g., English `en`).
  - Multi-tier smart fallback: If a concept is not available in your primary language, it seamlessly resolves the article in your alternative language or any available Wikipedia language edition, ensuring students always have quality learning material to read without interruption.
- **High-Speed Clean Interface**:
  - Purpose-built minimalist design inspired by Wikimedia Toolhub standards.
  - Lightning-fast response times with zero client-side framework bloat.
  - 100% responsive on mobile smartphones, tablets, and desktop displays.
- **Parallel Processing Engine**:
  - Bounded concurrency with Python `ThreadPoolExecutor` (up to 8 parallel workers, max 60 concepts per syllabus) to prevent thread starvation and handle bursts smoothly.
- **Export Capabilities**:
  - One-click export to structured JSON for LMS integration (Moodle, Canvas).
  - Export to Markdown format for GitHub and Obsidian notes.
  - Clean browser print styling for offline study guides.

---

## Architecture & Workflow

```mermaid
flowchart TD
    A["User Input: Syllabus Text or Photo OCR"] --> B["Syllabus Parser & Topic Extractor"]
    B --> C["Concurrent Topic Queue (Bounded Worker Pool)"]
    C --> D["Wikidata Entity Reconciliation (Q-ID Lookup)"]
    D --> E["Cross-Language Sitelink Discovery"]
    
    subgraph Wikimedia Sister Projects Resolver
        E --> F1["Wikipedia REST API (Summaries & Thumbnails)"]
        E --> F2["Wikibooks API (Open Textbooks)"]
        E --> F3["Wikiversity API (Learning Modules)"]
        E --> F4["Wiktionary API (Linguistic Definitions)"]
        E --> F5["Wikimedia Commons API (Diagrams & Media)"]
    end
    
    F1 --> G["Learning Pathway Synthesizer"]
    F2 --> G
    F3 --> G
    F4 --> G
    F5 --> G
    
    G --> H["Interactive Clean UI & Multi-format Export (JSON / Markdown / Print)"]
```

---

## Project Attribution & Governance

- **Lead Creator & Author**: **Gautam Kumar Maurya** ([User:Gkm563](https://meta.wikimedia.org/wiki/User:Gkm563))
  - *Role*: Project ideation, core engine architecture, frontend design, Wikidata reconciliation, multilingual fallback algorithms, and maintainer.
  - *Meta-Wiki*: [User:Gkm563](https://meta.wikimedia.org/wiki/User:Gkm563)
  - *GitHub*: [@gkm563](https://github.com/gkm563)
- **Project Mentor & Advisor**: **Suyash Dwivedi** ([User:Suyash.dwivedi](https://meta.wikimedia.org/wiki/User:Suyash.dwivedi))
  - *Role*: Wikimedia community guidance, strategic mentorship, and Toolforge ecosystem alignment.
  - *Meta-Wiki*: [User:Suyash.dwivedi](https://meta.wikimedia.org/wiki/User:Suyash.dwivedi)
  - *GitHub*: [@SuyashDwivedi](https://github.com/SuyashDwivedi)
- **Visual Identity / Logo**: [EduWiki Hub Logo (without text)](https://commons.wikimedia.org/wiki/File:EduWiki_Hub_Logo_without_text.png) by [Muze'n](https://commons.wikimedia.org/wiki/User:Muze%27n), available under [CC0](https://creativecommons.org/publicdomain/zero/1.0/) on Wikimedia Commons.

---

## Supported Wikimedia Sister Projects

| Project | Icon | Purpose in WikiSyllabus |
| ------- | :--: | ----------------------- |
| **Wikipedia** | 📖 | In-depth encyclopedic introductions, key definitions, and concept overviews. |
| **Wikidata** | 🌐 | Canonical multilingual entity identifiers (`Q-IDs`), structured relationships, and sitelinks. |
| **Wikibooks** | 📚 | Full textbooks, chapter readings, and modular curriculum manuals. |
| **Wikiversity** | 🎓 | Interactive lecture materials, course outlines, and learning activities. |
| **Wiktionary** | 🔤 | Precise etymological definitions, pronunciation, and lexical context. |
| **Wikimedia Commons** | 🖼️ | High-resolution scientific diagrams, historical photographs, and vector schematics. |

---

## Getting Started

### Prerequisites

- **Python 3.10+** (verified on 3.10, 3.11, 3.12, 3.13, and 3.14)
- **Git**
- Modern web browser (Chrome, Firefox, Safari, Edge)

### Local Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/gkm563/wikisyllabus.git
   cd wikisyllabus
   ```

2. **Create and activate a virtual environment**:
   ```bash
   python -m venv venv
   # On Linux/macOS:
   source venv/bin/activate
   # On Windows (PowerShell):
   .\venv\Scripts\Activate.ps1
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Launch the application**:
   ```bash
   python app.py
   ```
   Open your browser at `http://localhost:8000`.

### Running Automated Tests

Run the complete 6-suite unit and integration test framework:

```bash
python test_wikisyllabus.py
```

Expected output:
```text
......
----------------------------------------------------------------------
Ran 6 tests in 4.5s

OK
```

---

## Container Deployment (Docker & Compose)

### Using Docker

```bash
# Build Docker image
docker build -t wikisyllabus .

# Run container
docker run -d -p 8000:8000 --name wikisyllabus-app wikisyllabus
```

### Using Docker Compose

```bash
docker compose up -d
```
Access the application at `http://localhost:8000`.

---

### Wikimedia Toolforge Deployment

WikiSyllabus complies with Wikimedia Toolforge environment policies:
- Explicit custom `User-Agent` headers (`WikiSyllabus/1.0 (https://toolhub.wikimedia.org;`).
- Non-root user execution (`USER wikisyllabus`).
- WSGI compatibility for Kubernetes webservice deployment (`webservice --backend=kubernetes python3.11 start`).

---

## REST API Reference

### 1. Process Syllabus
Generate a structured learning pathway from raw curriculum input.

- **URL**: `/api/process`
- **Method**: `POST`
- **Headers**: `Content-Type: application/json`
- **Payload Limits**: Max 512 KB

#### Request Body
```json
{
  "syllabus": "Unit 1: Quantum Mechanics\n- Wave-particle duality\n- Schrodinger equation\nUnit 2: Thermodynamics\n- Carnot cycle",
  "lang": "en",
  "fallback_lang": "hi"
}
```

#### Response (200 OK)
```json
{
  "status": "success",
  "language": "en",
  "fallback_language": "hi",
  "total_concepts": 3,
  "units": [
    {
      "unit_title": "Unit 1: Quantum Mechanics",
      "concepts": [
        {
          "term": "Wave-particle duality",
          "wikidata_id": "Q11059",
          "wikipedia": {
            "title": "Wave–particle duality",
            "url": "https://en.wikipedia.org/wiki/Wave%E2%80%93particle_duality",
            "extract": "Wave–particle duality is the concept in quantum mechanics...",
            "thumbnail": "https://upload.wikimedia.org/...jpg",
            "lang": "en",
            "is_fallback": false
          },
          "sister_projects": {
            "wikibooks": { "title": "Modern Physics/Wave-Particle Duality", "url": "..." },
            "wikiversity": { "title": "Quantum Mechanics/Wave function", "url": "..." },
            "wiktionary": { "title": "wave-particle duality", "url": "..." },
            "commons": { "title": "Category:Wave-particle duality", "url": "..." }
          }
        }
      ]
    }
  ]
}
```

### 2. Health Probe
- **URL**: `/api/health` or `/healthz`
- **Method**: `GET`
- **Response**: `{"status": "healthy", "service": "WikiSyllabus", "version": "1.0.0"}`

---

## Security & Performance

- **Payload Protection**: Strict 512 KB request limits mitigate denial-of-service memory exhaustion.
- **Privacy-First OCR**: Client-side image processing via WebAssembly prevents unneeded cloud uploads.
- **Thread Safety**: Thread locks protect in-memory cache structures across concurrent requests.
- **Bounded Concurrency**: Maximum 8 worker threads per request prevent host CPU starvation.

---
**Disclaimer**

WikiSyllabus is an educational syllabus exploration and learning-resource discovery tool. It is not an examination preparation platform, college or university admission service, ranking system, or a guarantee of academic success.

The primary purpose of WikiSyllabus is to help students understand their academic syllabi, explore individual topics, and discover relevant educational resources through the Wikimedia ecosystem.

WikiSyllabus brings together learning resources from Wikimedia projects such as Wikipedia, Wikidata, Wikibooks, Wikiversity, Wiktionary, and Wikimedia Commons. These resources are created, maintained, and improved through the collective efforts of Wikimedia volunteers and contributors worldwide.

Important things users should understand:

WikiSyllabus does not guarantee top marks, examination success, academic excellence, college admission, or university placement.
Following the suggested learning pathways does not guarantee complete coverage of any academic syllabus.
The information and educational materials are sourced from community-driven Wikimedia projects and may vary in accuracy, completeness, quality, and availability.
Suggested articles, references, and learning materials are supplementary resources, not substitutes for prescribed textbooks, official study materials, classroom teaching, or guidance from qualified educators.
Students are encouraged to study thoughtfully, use their own understanding, verify information from reliable sources, and follow their institution's academic requirements.
The tool provides learning-resource suggestions based on syllabus topics; it does not decide what students must study or how they should prepare for examinations.

Our Philosophy

WikiSyllabus is built to make knowledge discovery easier and more accessible. It helps learners find relevant resources and explore subjects beyond their classroom syllabus. What students choose to read, how they understand concepts, and how they apply their knowledge remain entirely their own responsibility.

Community & Independence

WikiSyllabus is an independent, community-oriented educational technology project developed using resources from the Wikimedia ecosystem. It is not an official product of, nor endorsed by, the Wikimedia Foundation. References to Wikimedia projects do not imply institutional endorsement.

Learn with curiosity, explore with an open mind, and study with your own understanding.
## Contributing

We welcome community contributions! Please review [CONTRIBUTING.md](CONTRIBUTING.md) for local development instructions, automated testing requirements, and Wikimedia Gerrit commit standards.

---
## License

WikiSyllabus is open source software licensed under the **MIT License**. See [LICENSE](LICENSE) for complete details.
