# Spider CLI -- LeadGrow Web Scraping Toolkit

Fork of [spider-rs/spider](https://github.com/spider-rs/spider). Python scripts wrapping Spider Cloud API + CLI binary for LeadGrow's scraping pipeline.

## Repo Map

| Path | What |
|------|------|
| `scripts/` | Python scraping scripts (scrape, crawl, batch, links, transform, screenshot) |
| `scripts/_config.py` | API config: endpoints, waterfall level params (L1/L2/L3), LinkedIn presets |
| `scripts/spider_client.py` | Async Python client with batch support, retry logic, rate limiting |
| `API-REFERENCE.md` | All Spider Cloud endpoints, parameters, response formats |
| `SCRAPER-DIRECTORY.md` | Pre-configured scrapers, Fetch API, category breakdown |
| `SITE-COMPATIBILITY.md` | Per-site test results (what works, what's blocked) |
| `TEST-FINDINGS.md` | Detailed test session findings |
| `.claude/rules/scraping-conventions.md` | Waterfall tiers, CLI commands, flag reference, gotchas |

## Stack

- **Language:** Python 3.11+
- **Dependencies:** `aiohttp`, `requests`, `python-dotenv`
- **CLI binary:** `spider_cli` (Rust, installed via `cargo install spider_cli`)
- **API:** Spider Cloud (`api.spider.cloud`) -- key loaded from `.env`

## Key Commands

```bash
# Install CLI binary (requires MSVC C++ Build Tools on Windows)
cargo install spider_cli

# Install Python deps
pip install aiohttp requests python-dotenv

# Single page scrape
python scripts/scrape.py https://example.com

# Batch scrape
python scripts/batch.py urls.txt -o results/

# Research crawl (standard: 25 pages, depth 2)
spider --url https://example.com --return-format markdown --limit 25 --depth 2 scrape --output-html
```

## Key Decisions

- **Waterfall scraping model:** Start cheap (CLI HTTP), escalate only on failure. See `.claude/rules/scraping-conventions.md` for the full 8-tier waterfall.
- **Three config levels in `_config.py`:** L1 (smart/cheap), L2 (chrome+scroll), L3 (unblocker+BrightData). Each escalation costs more credits.
- **LinkedIn presets separated:** `LINKEDIN_EXTRACTION_PARAMS` and `LINKEDIN_EXTRACTION_JS_PARAMS` exist because footer extraction requires `filter_output_main_only: False` and `readability: False` -- opposite of defaults.
- **Async client (`spider_client.py`) for batch:** Semaphore-based concurrency control + exponential backoff retries. Sync `requests` in individual scripts.

## Testing

```bash
# Probe all tiers against a URL
python scripts/probe_tiers.py https://example.com

# Test browser endpoint
python scripts/test_browser_endpoint.py

# Crunchbase gauntlet (all blocked -- documented)
python scripts/test_crunchbase.py

# Search endpoint test
python scripts/test_search.py
```

Test results are documented in `SITE-COMPATIBILITY.md` and `TEST-FINDINGS.md`. Sites confirmed blocked (Crunchbase, ZoomInfo) are listed there -- do not re-test without a reason.

## Constraints

- **CLI before Cloud, always.** CLI is free. Cloud costs credits. Only escalate when CLI fails.
- **`estimate_cost()` before any batch >50 URLs.** No surprise bills.
- **Never hardcode `SPIDER_API_KEY`.** Load from `.env` via `load_dotenv()`.
- **Spider Cloud returns chunked JSONL.** Never call `.json()` on responses -- use `stream=True` + `iter_lines()`. See `.claude/rules/scraping-conventions.md` for the correct pattern.
- **When NOT to use Spider:**
  - Paginated list scraping (directories, search results) -- use `web-scraper` skill
  - LinkedIn -- use LinkedIn skill
  - DataDome / CF JS challenge confirmed -- go straight to SeleniumBase UC
  - Need structured CSV with field mapping -- use `web-scraper` skill templates

## Installation (Windows)

MSVC C++ Build Tools required before `cargo install`. Without them, the install fails silently.

1. Install [Visual Studio Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/)
2. Select "Desktop development with C++" workload
3. Restart terminal
4. `cargo install spider_cli` (or `cargo install -F smart spider_cli` for smart mode)

```bash
# Python deps
pip install aiohttp python-dotenv

# Required env var
SPIDER_API_KEY=your_key  # from spider.cloud dashboard
```
