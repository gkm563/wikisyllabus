# Contributing to WikiSyllabus

Thank you for your interest in contributing to **WikiSyllabus**! WikiSyllabus is an open-source educational discovery platform that transforms raw academic syllabi into structured, multilingual learning pathways powered entirely by Wikimedia projects (Wikipedia, Wikibooks, Wikiversity, Wiktionary, and Wikimedia Commons).

WikiSyllabus was created and led by **Gautam Kumar Maurya** ([User:Gkm563](https://meta.wikimedia.org/wiki/User:Gkm563)), mentored by **Suyash Dwivedi** ([User:Suyash.dwivedi](https://meta.wikimedia.org/wiki/User:Suyash.dwivedi)).

We welcome contributions of all kinds: code, documentation, bug reports, feature requests, and translations.

---

## Code of Conduct

All contributors are expected to uphold the [Contributor Covenant Code of Conduct](CODE_OF_CONDUCT.md). Please report any unacceptable behavior to Gautam Kumar Maurya at `gkmwin563@gmail.com`.

---

## Getting Started

### Prerequisites

- **Python 3.10+** (tested on 3.10, 3.11, 3.12, 3.13, and 3.14)
- **Git**
- A modern web browser supporting ES6 and standard fetch APIs

### Local Development Setup

1. **Fork and Clone the Repository**:
   ```bash
   git clone https://gitlab.wikimedia.org/toolforge-repos/wikisyllabus.git
   # Or GitHub mirror:
   # git clone https://github.com/gkm563/wikisyllabus.git
   cd wikisyllabus
   ```

2. **Create and Activate a Virtual Environment** (recommended):
   ```bash
   python -m venv venv
   # Linux / macOS:
   source venv/bin/activate
   # Windows (PowerShell):
   .\venv\Scripts\Activate.ps1
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the Development Server**:
   ```bash
   python app.py
   ```
   Open your browser and navigate to `http://localhost:8000`.

---

## Running Automated Tests

Before submitting any code changes, ensure all unit and integration tests pass:

```bash
python test_wikisyllabus.py
```

All 6 test suites verify:
- Syllabus parser and deduplication logic
- Wikidata entity resolution and SPARQL querying
- Wikipedia summary extraction with fallback mechanisms
- Sister project discovery (Wikibooks, Wikiversity, Wiktionary, Commons)
- Complete learning pathway generation pipeline
- HTTP server endpoints and API health

---

## Commit Message Guidelines

WikiSyllabus adheres to strict commit hygiene inspired by Wikimedia Gerrit standards:

1. **Subject Line**:
   - Limit to **72 characters** (aim for 50–70).
   - Use the **imperative mood** (e.g., `Add ...`, `Fix ...`, `Update ...`, `Refactor ...`).
   - Do **not** end with a period (`.`).
   - Do not include issue numbers in the subject line.

2. **Message Body**:
   - Separate the subject from the body with exactly **one blank line**.
   - Wrap all lines at **72 characters** maximum.
   - Explain what was broken or needed, why the change was made, and how the patch resolves it.

3. **Footer**:
   - Place issue references and co-author tags in the footer, separated by one blank line.
   - Example:
     ```
     Fix SPARQL timeout by adding retry backoff logic

     Network timeouts were observed when querying dense entity graphs
     on the Wikidata Query Service during peak load.

     Introduce exponential backoff and a 10-second timeout ceiling to
     ensure graceful fallback to standard Action API queries.

     Bug: T102
     Co-Authored-by: Gautam Kumar Maurya <gkmwin563@gmail.com>
     ```

---

## Pull Request Process

1. Create a feature branch from `master`:
   ```bash
   git checkout -b feature/your-feature-name
   ```
2. Make your changes adhering to PEP 8 styling conventions.
3. Verify test coverage: `python test_wikisyllabus.py`.
4. Push your branch to your GitHub fork:
   ```bash
   git push origin feature/your-feature-name
   ```
5. Open a Pull Request against the `master` branch of `gkm563/wikisyllabus`.
6. Fill in the Pull Request template completely. Pull requests will be reviewed by Gautam Kumar Maurya.

---

## License

By contributing to WikiSyllabus, you agree that your contributions will be licensed under the **GNU General Public License v3.0** (GNU GPL v3.0).
