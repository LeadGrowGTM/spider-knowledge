# Interface Depth Analysis

Analysis of each module's public surface area vs internal implementation depth.
Higher depth ratio = better encapsulation; more complexity hidden behind a simpler interface.

## Summary Table

| Module | Public Interface | Internal | Depth Ratio | Verdict |
|--------|-----------------|----------|-------------|---------|
| `_config.py` | 3 functions + 8 constants | 0 | 0 | SHALLOW |
| `spider_client.py` | 2 functions | 3 internal | 1.5 | SHALLOW |
| `scrape.py` | 1 function (`scrape_url`) | 1 (`main`) | 1.0 | SHALLOW |
| `crawl.py` | 1 function (`crawl_site`) | 2 (`url_to_filename`, `main`) | 2.0 | ADEQUATE |
| `batch.py` | 0 exported | 5 internal | N/A | NOT A MODULE |
| `probe_tiers.py` | 0 exported | 2 internal | N/A | NOT A MODULE |

## Module Detail

### `scripts/_config.py`
**Role:** Central configuration — API credentials, endpoint URLs, waterfall level params, LinkedIn presets.

**Public interface (3 functions, 8 named constants):**
- `get_headers()` — builds auth header dict from env
- `merge_params(custom, base)` — merges override dict onto a base preset
- `strip_markdown_images(content)` — regex-strips image syntax from markdown
- Constants: `SPIDER_API_KEY`, `SPIDER_BASE_URL`, `ENDPOINTS`, `LEVEL_1_PARAMS`, `LEVEL_2_PARAMS`, `LEVEL_3_PARAMS`, `LINKEDIN_EXTRACTION_PARAMS`, `LINKEDIN_EXTRACTION_JS_PARAMS`

**Internal:** 0 private functions. All logic is at module level.

**Depth ratio:** 0

**Verdict: SHALLOW** — This module is entirely interface. That's appropriate for a config module, but `merge_params` and `strip_markdown_images` are utility functions that don't belong in a config file, making the interface wider than it should be.

---

### `scripts/spider_client.py`
**Role:** Async HTTP client for Spider Cloud API with batch support, retry, and rate limiting.

**Public interface (2 functions):**
- `fetch_page(url, ...)` — fetches a single URL asynchronously with retry
- `fetch_pages_batch(urls, ...)` — concurrent batch fetch with semaphore + progress callback
- `estimate_cost(num_urls, cost_per_page)` — cost estimation (3rd public function)

**Internal (3):**
- `fetch_with_limit(url)` — inner closure inside `fetch_pages_batch`, handles semaphore + rate limiting
- Module-level constants: `SPIDER_API_ENDPOINT`, `SPIDER_REQUEST_TIMEOUT`, `MAX_RETRIES`, `RETRY_BACKOFF`
- Retry loop inside `fetch_page` is inline logic, not extracted

**Depth ratio:** ~1.5

**Verdict: SHALLOW** — The retry loop and request construction are embedded directly in `fetch_page`. The async batch wrapper is simple but the semaphore/rate-limit logic adds some depth. The `.env` multi-path loader at import time is a hidden side effect with no interface.

---

### `scripts/scrape.py`
**Role:** Single-page scrape CLI script.

**Public interface (1 function):**
- `scrape_url(url, ...)` — builds payload, calls `/scrape`, returns raw API response

**Internal (1):**
- `main()` — argparse CLI driver; handles output formatting and file writing

**Depth ratio:** 1.0

**Verdict: SHALLOW** — `scrape_url` is a thin wrapper: it calls `merge_params`, adds the URL, posts, and returns. No transformation, no validation. The API streaming gotcha (using `.json()` here, not streaming) is a latent bug risk.

---

### `scripts/crawl.py`
**Role:** Multi-page site crawl CLI script.

**Public interface (1 function):**
- `crawl_site(url, limit, depth, ...)` — builds payload, calls `/crawl`, returns list of page dicts

**Internal (2):**
- `url_to_filename(url)` — URL-to-safe-filename converter
- `main()` — argparse CLI driver; budget JSON parsing, output routing

**Depth ratio:** 2.0

**Verdict: ADEQUATE** — Has slightly more internal logic than scrape.py (budget parsing, whitelist/blacklist handling), but `crawl_site` itself is still a thin wrapper with no real transformation.

---

### `scripts/batch.py`
**Role:** Batch URL processing with ThreadPoolExecutor concurrency.

**Public interface:** 0 exported functions (designed as CLI script only)

**Internal (5 functions):**
- `scrape_single(url, timeout)` — single URL fetch using `requests` (sync, not async)
- `url_to_filename(url)` — URL-to-filename converter (duplicated from `crawl.py`)
- `load_urls(source, column)` — multi-format URL loader (txt/csv/json)
- `estimate_cost(num_urls)` — credit cost estimator (different formula from `spider_client.py`'s version)
- `main()` — argparse driver, ThreadPoolExecutor orchestration, summary writer

**Depth ratio:** N/A (CLI script, not a library module)

**Verdict: NOT A MODULE** — `batch.py` is effectively a self-contained CLI program. Has duplicated utilities (`url_to_filename`, `estimate_cost`) that also appear in other scripts. The duplication is the biggest design smell here.

---

### `scripts/probe_tiers.py`
**Role:** Auto-probe T4-T7 to find cheapest working Spider Cloud tier for a given URL.

**Public interface:** 0 exported functions

**Internal (2 functions):**
- `probe_tier(url, tier)` — tests one tier, returns `(success, preview, length)`. The MIN_CONTENT_BYTES=500 threshold is hardcoded here.
- `main()` — iterates TIERS list, prints results, stops at first success

**Depth ratio:** N/A (CLI script)

**Verdict: NOT A MODULE** — Clean, focused script. The `probe_tier` function is extractable and reusable but currently locked in a CLI script.
