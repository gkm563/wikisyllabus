# Security Policy

## Supported Versions

WikiSyllabus actively receives security updates and vulnerability patches on the following versions:

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |
| < 1.0   | :x:                |

---

## Reporting a Vulnerability

The WikiSyllabus team takes the security of our application and our users very seriously. If you discover a security vulnerability, we appreciate your help in disclosing it to us responsibly.

**Please do not report security vulnerabilities through public GitLab or GitHub issues.**

Instead, please send an encrypted or direct email to the project lead:

- **Lead Maintainer**: Gautam Kumar Maurya
- **Email**: `gkmwin563@gmail.com`
- **Subject**: `[SECURITY VULNERABILITY] WikiSyllabus - <brief summary>`

### What to Include in Your Report

To help us triage and resolve the issue quickly, please provide:
1. **Description**: Clear description of the vulnerability and its potential impact.
2. **Reproduction Steps**: Detailed step-by-step instructions or Proof of Concept (PoC) code to reproduce the issue.
3. **Environment**: Python version, OS platform, and relevant dependency versions.
4. **Suggested Mitigation**: Any potential fixes or workarounds if known.

---

## Response Timeline

- **Acknowledgment**: You will receive an initial response acknowledging receipt within **48 hours**.
- **Assessment**: The vulnerability will be evaluated, reproduced, and assigned a severity level within **5 business days**.
- **Resolution**: A security patch will be prepared, tested, and published to the `master` branch as soon as possible.
- **Public Disclosure**: Once a patch is deployed, a security advisory will be published crediting the discoverer (unless anonymity is requested).

---

## Security Practices in WikiSyllabus

WikiSyllabus implements several security measures by default:
- **Strict Payload Limits**: API endpoints enforce a 512 KB request body limit to protect against denial-of-service (DoS) memory exhaustion.
- **Client-Side OCR**: Optical Character Recognition runs entirely on the user's browser using WebAssembly (Tesseract.js), eliminating remote server file upload vulnerabilities.
- **Read-Only API Interactions**: The backend interacts strictly with public read-only Wikimedia endpoints (Wikidata SPARQL, Wikipedia REST/Action APIs, Wikimedia Commons API) using explicit User-Agent headers.
- **CORS Protection**: Access controls are configured to prevent cross-origin abuse.
