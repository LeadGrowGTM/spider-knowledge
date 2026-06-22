# Ubiquitous Language Glossary

Terms extracted from actual code, config files, and documentation in this repo.

| Term | Definition | Key Files |
|------|-----------|----------|
| **Waterfall** | The ordered escalation strategy: try cheap tiers first, escalate only on failure. Never skip tiers preemptively. | `README.md`, `CLAUDE.md`, `scraping-conventions.md` |
| **Tier** | A numbered scraping method ranked by cost and capability. T1=CLI HTTP (free), T2=CLI headless (free), T3=CLI stealth (free), T4-T7=Spider Cloud API, T8=SeleniumBase. | `scraping-conventions.md`, `probe_tiers.py` |
| **Credit** | Spider Cloud's billing unit. 10,000 credits = $1 USD. Each API call deducts credits proportional to tier and page weight. | `spider_client.py`, `_config.py`, `API-REFERENCE.md` |
| **Readability** | A content-extraction mode (Safari Reader style) that strips nav, footer, and sidebar, leaving only main article content. `readability=True` is the default; `readability=False` is required for LinkedIn footer/JSON-LD extraction. | `_config.py`, `spider_client.py`, `scrape.py` |
| **JSONL Streaming** | Spider Cloud API returns chunked JSONL (one JSON record per line), not a standard JSON response. Must use `stream=True` + `iter_lines()` — calling `.json()` directly fails. | `probe_tiers.py`, `scraping-conventions.md` |
| **Unblocker** | A Spider Cloud endpoint (`/unblocker`) that bypasses moderate anti-bot protections using browser fingerprinting + residential proxies. Corresponds to Tier 7. | `_config.py` (LEVEL_3_PARAMS), `ENDPOINTS["unblocker"]` |
| **Fetch API** | Spider Cloud's pre-built scraper collection. POST to `/fetch/{domain}/{path}` returns structured data from 30,000+ known sites without custom parameter tuning. | `SCRAPER-DIRECTORY.md`, `README.md` |
| **BrightData Proxy** | An ISP-tier residential proxy network used for LinkedIn and other heavily protected targets. Injected via `remote_proxy` param in LEVEL_3_PARAMS / LINKEDIN_EXTRACTION_JS_PARAMS. | `_config.py` |
| **filter_output_main_only** | Spider Cloud API param that, when True (default), strips everything outside the main content area. Must be set to False for LinkedIn footer/JSON-LD extraction. Its omission from LEVEL_1_PARAMS is intentional and documented. | `_config.py` |
| **return_json_data** | API param that captures structured JSON-LD data embedded in `<script>` tags. Critical for LinkedIn social link extraction where the LinkedIn URL lives in SSR JSON-LD. | `_config.py` (LINKEDIN_EXTRACTION_PARAMS) |
| **SeleniumBase UC** | Tier 8 — undetected Chrome via SeleniumBase's UC mode. Used only for DataDome and CF JS challenge sites. Outside this repo's scope; referenced as fallback. | `scraping-conventions.md`, `README.md` |
| **Semaphore** | `asyncio.Semaphore` used in `spider_client.py` to cap concurrent API requests. Default concurrency=5. Prevents rate-limit bans on Spider Cloud. | `spider_client.py` |
| **Exponential Backoff** | Retry strategy in `spider_client.py`: wait 1s, 2s, 4s between attempts. MAX_RETRIES=3. Handles transient API failures without hammering the endpoint. | `spider_client.py` |
| **estimate_cost()** | A required pre-flight check before any batch run over 50 URLs. Returns credit count and USD estimate. Both `spider_client.py` and `batch.py` implement this. | `spider_client.py`, `batch.py` |
| **LEVEL_1 / LEVEL_2 / LEVEL_3** | Named config presets in `_config.py` encoding the Cloud-side waterfall (T4-T7). L1=smart/cheap, L2=chrome+scroll, L3=unblocker+BrightData. | `_config.py` |
| **probe_tier** | The function in `probe_tiers.py` that tests a single Cloud tier against a URL. Returns `(success, preview, length)`. Used to find the cheapest tier that returns real content (>500 bytes). | `probe_tiers.py` |
| **MIN_CONTENT_BYTES** | Threshold (500 bytes) below which a scraped response is considered a failure. Prevents accepting bot-detection redirect pages that return small HTML shells. | `probe_tiers.py` |
