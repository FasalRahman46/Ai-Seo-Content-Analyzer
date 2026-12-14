# AI SEO Content Analyzer

**Fasal Rahman P | AI & SEO automation portfolio**  
Python · BeautifulSoup · urllib3 · Gemini API · Pydantic · Streamlit · Pandas · openpyxl

A local-first on-page SEO auditing tool based on the uploaded original project. Extracts page metadata, headings, visible text, image alt attributes and link counts; calculates a transparent on-page checklist score; optionally requests structured Gemini recommendations; compares pages and exports an Excel report.

[![SEO analyzer checks](https://github.com/FasalRahman46/Ai-Seo-Content-Analyzer/actions/workflows/tests.yml/badge.svg)](https://github.com/FasalRahman46/Ai-Seo-Content-Analyzer/actions/workflows/tests.yml)

## Architecture

```text
Synthetic demo / saved HTML / authorized public URL
    -> size limits + public DNS/IP validation (live URLs)
    -> HTML parsing and SEO feature extraction
    -> deterministic checklist + keyword frequency baseline
    -> optional Gemini recommendations (explicit consent, schema checks)
    -> dashboard / CLI / multi-sheet Excel report
```

## Quick start (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe cli.py --demo --out seo_report.xlsx
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Open http://127.0.0.1:8501 and select **Synthetic demo**, then **Analyse**. On Linux/macOS use `.venv/bin/python`. Offline mode requires no API key or network once dependencies are installed. The two HTML fixtures are fictional, not scraped real businesses.

## CLI examples

```powershell
.\.venv\Scripts\python.exe cli.py --demo --out seo_report.xlsx
.\.venv\Scripts\python.exe cli.py --html assets/demo.html
.\.venv\Scripts\python.exe cli.py https://example.com --competitor https://example.org
```

Live URL access requires permission to audit the target site. The fetcher sends a single bounded HTML request per redirect hop, does not execute JavaScript or crawl links, and may reject compressed responses. Saved HTML can be used for JavaScript-heavy sites. No attempt is made to bypass site restrictions. Only public IPv4 DNS destinations and default HTTP/HTTPS ports are supported; TLS certificates are verified against the original hostname. DNS is rechecked and the connection pinned on each redirect. This is defense in depth, not a guarantee against all SSRF or resource-exhaustion risks; use local loopback only and add network isolation and authentication before any deployment.

## Optional Gemini mode

Copy `.env.example` to `.env`. Supply your own key and a supported model from Google AI Studio (https://aistudio.google.com/apikey). Do not commit your key. In the dashboard select Gemini and explicitly authorize text transfer, or run:

```powershell
.\.venv\Scripts\python.exe cli.py --demo --mode gemini --allow-ai-transfer
```

Only extracted text and bounded metadata are sent to Gemini, not original HTML or images. Avoid confidential content. Obvious prompt-injection patterns are blocked before transmission; the remaining text is marked untrusted in the prompt and responses are checked using Pydantic. The detection heuristic is incomplete, and model recommendations still require human verification. A failed API call or invalid response raises an error, never silently substitutes AI results. No actual Gemini call was verified in this upgrade.

## Scoring and limitations

The score is a transparent 100-point **demo checklist**, not a search-engine ranking prediction or a validated commercial SEO score. Title presence/length (25), description presence/length (25), H1 structure (15), H2 presence (10), word count heuristic (10), image alt-attribute coverage (10), internal links (5). Thresholds are illustrative, not universal ranking rules. Empty alt attributes on decorative images are permitted. Keyword suggestions are English-language token frequency, not search demand or keyword difficulty. The offline competitor mode reports observed term gaps, not semantic content gaps; Gemini mode can suggest semantic gaps but must be checked against the source. No backlink, page-speed, indexing, analytics or ranking data is collected. JavaScript execution/Playwright live mode was removed to avoid uncontrolled browser network access. Static HTML parsing does not determine actual browser visibility.

## Files

- `src/scraper.py`: URL guard, DNS-pinned retrieval, HTML parsing
- `src/analyzer.py`: offline score and comparison, validated Gemini REST integration
- `src/report.py`: styled Excel report with formula neutralization
- `app.py`, `cli.py`: local dashboard and command line
- `assets/`: two synthetic HTML pages
- `tests/test_seo.py`: regression tests
- `.github/workflows/tests.yml`: read-only CI; tests and offline report generation
- `outputs/demo_analysis.json`: actual offline demo result
- `outputs/demo_report.xlsx`: original synthetic demo workbook

## Verification

21 automated tests passed in the upgrade environment; the CLI generated a real Excel workbook from the synthetic fixture. Tests cover extraction, scoring, comparison, URL restrictions, DNS validation, redirect checks, size limits, suspicious instructions, mocked Gemini response validation and safe spreadsheet output. On December 14, 2026, [GitHub Actions](https://github.com/FasalRahman46/Ai-Seo-Content-Analyzer/actions/runs/49250090506) independently passed all 21 tests and generated the offline Excel report (synthetic checklist score: 55/100). Live public-site requests, live Gemini and Streamlit browser rendering remain unverified.

No credentials, real customer documents or private HTML are packaged. The project is a portfolio prototype, not a hosted service.
