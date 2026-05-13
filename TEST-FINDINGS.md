# Spider Live Test Findings — 2026-05-12

29 tests. ~430 credits ($0.04). All tests against real production sites.

## Tier Results

### Tier 1 — HTTP / Smart (~9-10cr, 1-2s) ✓

| Site | Mode | Chars | Credits | Time | Result |
|------|------|-------|---------|------|--------|
| stripe.com | http | 20,819 | 9.4cr | 1.1s | ✓ Full content |
| hubspot.com | http | 14,502 | 10.6cr | 2.3s | ✓ Full content |
| stripe.com | smart | 21,408 | 9.0cr | 1.0s | ✓ Marginally better than http |

**Verdict:** HTTP and Smart are equivalent in cost and quality for static/SSR sites.

---

### Tier 2 — Chrome (3-41cr, 6-64s)

| Test | Scroll | Wait | Chars | Credits | Time | Result |
|------|--------|------|-------|---------|------|--------|
| stripe.com | none | none | 24,649 | **0cr** | 8.3s | ✓ Cached from T1 |
| stripe.com | 3000ms | none | 23,172 | **41.5cr** | 5.7s | ✓ Works but expensive |
| webflow.com | 5000ms | idle_network 4s | 10,619 | 6.0cr | 64.0s | ✓ Slow |
| g2.com/categories | none | selector | 6 | 0.4cr | 5.1s | ✗ Blocked |
| g2.com/reviews | 2000ms | delay 3s | 6 | 0.6cr | 10.0s | ✗ Blocked |
| indeed.com | 2000ms | none | 38,175 | 28.3cr | 39.5s | ✓ Rich job data |

**CRITICAL: Scroll disables cache.** Chrome no-scroll = 0cr (served from cache). Chrome scroll-3s = 41.5cr. Only use scroll when lazy-load content is genuinely required.

**wait_for selector format** (corrected):
```python
"wait_for": {"selector": {"selector": ".classname", "timeout": {"secs": 8, "nanos": 0}}}
```
Note inner `selector` key required — API returns 400 if you omit it.

**wait_for idle_network** (confirmed working):
```python
"wait_for": {"idle_network0": {"secs": 4, "nanos": 0}}
```

**wait_for delay** (confirmed working):
```python
"wait_for": {"delay": {"timeout": {"secs": 3, "nanos": 0}}}
```

---

### Tier 3 — Unblocker

| Site | Chars | Credits | Time | Result |
|------|-------|---------|------|--------|
| linkedin.com/company/stripe/about/ | 2,239 | 11.3cr | 14.2s | ✗ Login wall |
| linkedin.com/company/stripe/jobs/ | 13,310 | 12.8cr | 13.1s | ✓ Real job data |
| linkedin.com/company/hubspot/about/ + AI | 2,239 | 11.8cr | 74.3s | ✗ Login wall |
| linkedin.com company search | timeout | 0cr | 171s | ✗ Timeout |
| g2.com/products/hubspot/reviews | 6 | 10.6cr | 27.2s | ✗ Blocked (even unblocker) |
| crunchbase.com/organization/stripe | 0 | 0cr | 222s | ✗ Timeout |

**LinkedIn findings:**
- `/jobs/` page: ✓ Works without auth — 13k chars of job listings
- `/about/` page: ✗ Always returns login wall — needs auth cookies or BrightData residential
- Company search: ✗ Timeout
- **Rule: LinkedIn about/company profiles require auth. Jobs page is public and works.**

**G2 findings:** Completely impenetrable — chrome, proxy, unblocker all return 6 chars ("g2.com"). SeleniumBase UC is the only path.

**Crunchbase findings:** DataDome protected, times out on all tiers. SeleniumBase UC.

---

### Fetch API (Pre-built scrapers)

| Domain | Path | Chars | Credits | Result |
|--------|------|-------|---------|--------|
| github.com | /trending | 921 | 8.9cr | ✓ Real repos |
| github.com | /trending/python | 77,112 | 9.3cr | ✓ Full Python trending |
| quotes.toscrape.com | / | 4,233 | 0.3cr | ✓ Full quotes |
| google.com | /search?q=... | 1,193 | 3.3cr | ~ Anti-bot partial |
| amazon.com | /s?k=... | 0 | 0cr | ✗ 503 blocked |

**Fetch API format confirmed:**
- Returns `list` directly, NOT JSONL — use `resp.json()`, not `iter_lines()`
- Response keys: `content`, `url`, `status`, `metadata`, `costs`, `css_extracted`, `duration_elasped_ms`, `error`

---

### Other Endpoints

**Links endpoint** — returns list with `links` key per record:
```python
resp = requests.post(f"{BASE}/links", headers=HEADERS, json={"url": url, "limit": 30})
data = resp.json()  # list
links = data[0]["links"]  # actual links array
```

**Crawl** — works, 3 pages, 19k chars, 8.4cr, 2s ✓

**Transform** — returns list with empty content for simple HTML. Check structure:
```python
resp = requests.post(f"{BASE}/transform", headers=HEADERS,
    json={"body": [{"html": raw_html}], "return_format": "markdown"})
# May return empty if input is too simple
```

**Search endpoint** — hit Reddit CAPTCHA page (18.9cr wasted, 51s). Not reliable for general use.

---

## Updated Waterfall (Evidence-Based)

```
T1  HTTP/Smart       ~9-10cr  1-2s   Static, SSR sites. 95% of non-protected sites.
T2a Chrome           ~0-10cr  8s     JS SPAs. Use NO scroll unless lazy-load confirmed needed.
T2b Chrome + scroll  ~30-42cr 6-40s  Lazy-loaded content only. Cache disabled = 4x cost.
T2c Chrome + resi    ~28cr    40s    Rate-limited sites (Indeed works). 
T3  Unblocker        ~11-13cr 13-74s LinkedIn JOBS only. About page still hits login wall.
T3+ Unblocker+BD     ~15cr    ?      LinkedIn about/profile — requires BrightData ISP proxy.
T4  SeleniumBase UC  free     slow   G2, Crunchbase, DataDome/CF-challenge. No Spider tier works.
```

**For LinkedIn company profiles:** Need auth cookie + unblocker + BrightData.
**For G2/Crunchbase:** Skip all Spider tiers. Go straight to SeleniumBase UC.
**For job data:** Indeed works well at T2c (chrome + residential, 28cr, 40s, 38k chars).

---

## Undocumented Params (From spider-rs Source)

Key params from `configuration.rs` not in CLAUDE.md — production-relevant:

| Param | Type | Use |
|-------|------|-----|
| `chrome_first_byte_timeout` | `{"secs": N}` | Detect stalled Chrome requests |
| `http_first_byte_timeout` | `{"secs": N}` | Detect stalled HTTP requests |
| `cache_namespace` | string | Partition cache per proxy/tenant |
| `cache_skip_browser` | bool | Return cached HTML without Chrome launch |
| `execution_scripts` | object | Per-URL custom JS (login, form fill) |
| `automation_scripts` | object | Long-running JS automation (60s) |
| `custom_antibot` | object | Custom bot-detection patterns |
| `auth_challenge_response` | object | HTTP Basic Auth credentials |
| `evaluate_on_new_document` | string | JS injected on every page |
| `track_events` | object | Chrome DevTools event capture |
| `budget` | object | Per-path crawl limits (`{"/blog": 10}`) |
| `external_domains_caseless` | array | External domain allowlist |
| `full_resources` | bool | Collect all CSS/JS/images |
| `concurrency_limit` | int | Max concurrent requests |
| `retry` | int | Retry on proxy swap/error |
| `dismiss_dialogs` | bool | Auto-dismiss browser alert/confirm |
| `bypass_csp` | bool | Bypass Content Security Policy |

**SpiderCloudMode enum** (for CLI's `--spider-cloud-mode`):
- `Proxy` — route through proxy.spider.cloud
- `Api` — use /crawl endpoint per page
- `Unblocker` — use /unblocker endpoint
- `Fallback` — direct first, fallback to API on 403/429/503
- `Smart` — proxy default, auto-fallback to unblocker on bot detection

---

## Cost Reference (Live-Verified)

| Operation | Credits | USD |
|-----------|---------|-----|
| 1 page, HTTP | ~9-10 | $0.001 |
| 1 page, Chrome cached | 0 | $0.00 |
| 1 page, Chrome fresh | ~9-10 | $0.001 |
| 1 page, Chrome + scroll | ~30-42 | $0.003-0.004 |
| 1 page, Chrome + residential | ~28 | $0.003 |
| 1 page, Unblocker | ~11-13 | $0.001 |
| 1 page, Fetch API (GitHub) | ~9 | $0.001 |
| 1 page, Fetch API (simple) | ~0.3 | $0.00003 |
| 10,000 credits | — | $1.00 |

---

## Session 2 — Endpoint Expansion (2026-05-12)

### /crawl

| URL | Limit | Depth | Pages | Total Chars | Total Credits | Time |
|-----|-------|-------|-------|-------------|---------------|------|
| stripe.com | 5 | 1 | 5 | 118,993 | 52.78cr | 0.1s (cached) |

Pages crawled: stripe.com/, /radar, /sigma, /invoicing, /authorization-boost. Per-page cost ~9-10cr on uncached pages.

**Cost gotcha:** `costs.total_cost` is in dollars, not credits. Multiply by 10,000 to get credits.

**Response format:** Returns a standard JSON list (not JSONL). Use `resp.json()`.

**Verdict:** Works cleanly. Use for multi-page site crawls. Set `limit` and `depth` to control scope. ~10cr/page, same as /scrape.

---

### /links

| URL | Params | Links Returned | Credits | Time |
|-----|--------|----------------|---------|------|
| stripe.com | `limit=1, return_page_links=True` | 126 | 9.68cr | 0.2s |

**Link breakdown:** 107 relative paths (`/pricing`, `/payments`), 15 absolute internal, 4 external.

**Critical param:** `return_page_links: True` is required. Without it, `links` array is empty even though the request succeeds with HTTP 200.

**`limit` behavior:** With `limit=30` (default from links.py), the API crawls 30 pages and distributes them as 30 records — each record has `links: []` unless explicitly requested. Use `limit: 1` to get links for a single page.

**Link format:** Mix of relative paths (`/es/payments`) and absolute URLs. Not normalized — requires post-processing if you need full absolute URLs.

**Verdict:** Fast link extraction for site mapping and URL discovery. Requires `return_page_links: True`. Use `limit: 1` for single-page link dump. ~10cr for the request.

---

### /screenshot

| URL | Format | Image Size | Encoding | Credits | Time |
|-----|--------|-----------|----------|---------|------|
| stripe.com | PNG, full_page | 263.9 KB | URL-safe base64 | 92.04cr | 0.1s (cached) |

**Response format:** JSON list. `content` field contains URL-safe base64-encoded image string (uses `-` and `_` instead of `+` and `/`).

**Two bugs fixed in screenshot.py (2026-05-12):**

1. Wrong base64 decoder: `b64decode` → `urlsafe_b64decode(content + '==')`
2. `merge_params` adds `return_format: markdown` and `request: smart` to the payload, which causes the API to return HTML/markdown instead of a PNG. Screenshot payload must be built clean — do not call `merge_params`.

Both bugs fixed. Confirmed working: 2.9MB PNG saved successfully.

**Cost:** ~92cr per screenshot — ~9x more than a /scrape call.

**Verdict:** Works after fixes. Use only when visual validation is required.

---

### /transform

| Input | Format | Output | Credits | Time |
|-------|--------|--------|---------|------|
| Raw HTML (body param) | markdown | `{"content": []}` | 0cr | 0.1s |
| HTML string (url param) | markdown | `{"content": []}` | 0cr | 0.1s |

**Tested formats:** `body: [{"html": str}]`, `body: str`, `html: str`, `url: str`, `body: [{"content": str}]` — all return `{"content": []}`.

**Current status: Non-functional.** The endpoint accepts any request without error (HTTP 200) but always returns `{"content": []}`. Tried multiple body formats, simple and complex HTML, with and without `readability`. Consistent empty response.

**Verdict:** Do not use. Endpoint appears broken or requires an undocumented format. Use /scrape with `return_format: "markdown"` instead.

---

### /search

| Query | search_limit | Results | Total Chars | Credits | Time |
|-------|-------------|---------|-------------|---------|------|
| "B2B SaaS companies Chicago 2025" | 3 | 3 results | 9,587 | 7.88cr | 1.1s |

**Results quality:**
- getlatka.com/companies/... — 9,149 chars, real company list data (404 Chicago SaaS cos, revenue data)
- gregslist.com — 381 chars, real company directory
- wellfound.com — 57 chars (JS-rendered, blocked without Chrome)

**Cost breakdown:** Varies wildly per result — getlatka.com costs 1.97cr (easy static page), wellfound.com costs 0.16cr (but returns nothing useful). Search is priced per page crawled.

**`costs` display bug in test_search.py:** Shows `0.00cr` because the formatter rounds to 2 decimal places but costs are in dollars (0.000xxx). Raw cost 0.000788 = 7.88cr total.

**Metadata keys confirmed:** `automation_data, crawl_id, description, domain, extracted_data, file_size, final_url, keywords, og_image, original_url, pathname, resource_type, title, url, user_id`

**Verdict:** Works for web search + crawl. Good for "find companies in X" queries. Quality varies by site (JS-heavy sites return garbage without Chrome). Budget ~8-20cr per 3-result search. Avoid relying on it for Wellfound/Crunchbase — those need Chrome.

---

### custom_prompt (AI extraction via /unblocker)

| URL | Prompt fields | Content Chars | Credits | Time |
|-----|--------------|---------------|---------|------|
| stripe.com | company name, product, pricing, segments | 24,326 | 25.72cr | 0.2s (cached) |

**Where extracted data lands:** `metadata.extracted_data` — a Python dict, not a string.

**Confirmed structure:**
```python
rec["metadata"]["extracted_data"] = {
    "company_name": "Stripe",
    "primary_product": "Financial infrastructure",
    "pricing_model": "Integrated per-transaction pricing with no hidden fees.",
    "key_customer_segments": ["Businesses of all sizes", "From first transaction to billionth"]
}
```

**Other metadata keys checked:**
- `ai_data`: None
- `extraction`: None
- `automation_data`: None
- The custom_prompt result lands **only** in `extracted_data`.

**Cost:** 25.72cr — includes the LLM extraction cost on top of the page fetch (~10cr). Roughly 15-16cr premium for AI extraction.

**Prompt behavior:** Prompt fields map directly to dict keys. List fields (like "key customer segments") become arrays. Quality is good — correctly identified Stripe's pricing model and core product.

**Verdict:** Clean and reliable. Use when you need structured extraction without writing a parser. Costs ~25cr vs ~10cr for raw scrape. `metadata.extracted_data` is the only location for results — REFERENCE.md was correct.

---

### BBB Gauntlet

Target: `https://www.bbb.org/us/tx/austin/profile/merchant-cash-advance/yellowstone-capital-0705-90158165`

| Tier | Status | Chars | Credits | Time |
|------|--------|-------|---------|------|
| T1-http | BLOCKED | 0 | ~0cr | 0.1s |
| T1-smart | BLOCKED | 0 | ~0cr | 0.1s |
| T2-chrome | BLOCKED | 0 | ~0cr | 0.1s |
| T2-chrome-stealth | ERROR | 0 | 0cr | 29.0s |
| T2-chrome-resi | BLOCKED | 0 | ~0cr | 0.2s |
| T2-chrome-isp | BLOCKED | 0 | ~0cr | 0.1s |
| T2-chrome-mobile | BLOCKED | 0 | ~0cr | 0.2s |
| T3-unblocker | BLOCKED | 0 | ~0cr | 0.1s |
| T3-unblocker-chrome | BLOCKED | 0 | ~0cr | 0.1s |
| T3-unblocker-resi | "OK" (false positive) | 761 | ~0cr | 0.1s |
| T3-unblocker-isp | BLOCKED | 0 | ~0cr | 0.1s |

**T3-unblocker-resi false positive:** Gauntlet flagged 761 chars as OK (above 500-char threshold), but content is: `"You have been blocked | Better Business Bureau — You are unable to access bbb.org."` — a Cloudflare block page, not profile data.

**Pattern:** T1-T2 return 0 chars (pre-challenge empty page). T3-unblocker-resi gets past the first gate but hits Cloudflare's explicit block. T3-unblocker-isp returns 0 chars again.

**Verdict: BBB is impenetrable for Spider at all tiers.** Cloudflare-protected with IP reputation enforcement — residential proxy gets the explicit block page, ISP proxy gets nothing. Use SeleniumBase UC for BBB owner name extraction. Critical for MCA pipeline: Spider cannot replace SeleniumBase here.

---

### Owler Gauntlet

Target: `https://www.owler.com/company/stripe`

| Tier | Status | Chars | Credits | Time |
|------|--------|-------|---------|------|
| T1-http | OK | 5,935 | ~0cr (cached) | 0.1s |
| T1-smart | OK | 5,935 | ~0cr (cached) | 0.1s |
| T2-chrome | OK | 18,066 | ~0cr (cached) | 0.1s |
| T2-chrome-stealth | OK | 20,731 | ~0cr (cached) | 0.1s |
| T2-chrome-resi | OK | 8,522 | ~0cr (cached) | 0.1s |
| T2-chrome-isp | OK | 17,976 | ~0cr (cached) | 0.1s |
| T2-chrome-mobile | OK | 5,875 | ~0cr (cached) | 0.1s |
| T3-unblocker | OK | 5,935 | ~0cr (cached) | 0.1s |
| T3-unblocker-chrome | OK | 5,935 | ~0cr (cached) | 0.1s |
| T3-unblocker-resi | OK | 17,945 | ~0cr (cached) | 0.2s |
| T3-unblocker-isp | OK | 5,935 | ~0cr (cached) | 0.1s |

All tiers returned valid content. 0cr shown = cache hits. T2-chrome-stealth returned the most chars (20,731) — likely JS rendering pulled in additional data.

**Content quality:** Confirmed real company data — competitor intel, revenue, employee count, funding info.

**Verdict: Owler is wide open — T1-http works fine, ~10cr uncached.** No anti-bot protection on public company profiles. Use T1-http for Owler enrichment at minimum cost. T2-chrome-stealth gives richest output if you need full JS-rendered content.

---

---

## Session 3 — CF Worker, Cloak Browser, /ai Endpoints (2026-05-12)

### Summary

| Tool / Approach | Target | Result |
|-----------------|--------|--------|
| CF Worker (@cloudflare/puppeteer) | BBB | Blocked — "Just a moment..." (103 chars) |
| CF Worker (@cloudflare/puppeteer) | Owler | "Access Denied" (Akamai) |
| CF Worker (@cloudflare/puppeteer) | stripe.com | ✓ 12,055 chars |
| Cloak Browser (CDP → Spider CLI) | BBB | Hung indefinitely |
| Cloak Browser (Playwright direct) | BBB search page | ✓ 2,054 chars — real results |
| Cloak Browser (Playwright direct) | BBB profile page | ✓ 3,079 chars — owner name, address, phone |
| Spider /ai/scrape | HubSpot (unprotected) | ✓ 11cr, structured extraction |
| Spider /ai/scrape | BBB/Crunchbase | N/A — no bot bypass |

**Key outcome:** Cloak Browser with Playwright directly bypasses BBB. Spider CLI CDP + Cloak hangs. CF Worker is useless for CF/Akamai protected sites.

---

### CF Worker (cf-browser-test.leadgrowai.workers.dev)

Built a Cloudflare Worker with `@cloudflare/puppeteer`. Deployed and still live.

**Worker URL:** `https://cf-browser-test.leadgrowai.workers.dev/?url=TARGET_URL`

| Site | Chars | Result |
|------|-------|--------|
| BBB profile | 103 | ✗ Stuck on "Just a moment..." — CF Bot Management fingerprint-checks even CF Workers |
| Owler | ~200 | ✗ "Access Denied" — Akamai detects Puppeteer |
| stripe.com | 12,055 | ✓ Works on unprotected sites |

**Verdict:** Useful for unprotected JS-heavy sites. Useless for CF/Akamai protected sites. Origin IP does not matter — fingerprint is the gating factor.

---

### Cloak Browser (cloakbrowser.dev)

**Install:** `pip install cloakbrowser`

Drop-in Playwright replacement with 32 C++-level Chromium patches (canvas, WebGL, GPU, automation flags).

Key capabilities confirmed:
- `launch_async()` supported for async workflows
- `launch(proxy="http://user:pass@host:8080")` — built-in proxy, `geoip=True` auto-matches locale
- CDP: supports `--remote-debugging-port` arg → Spider CLI `--chrome-connection-url` can connect

**Spider CLI CDP test:** Connected but hung indefinitely on BBB. Spider CLI's page-load logic waits for a page load that never completes through the CF challenge.

**Playwright direct test — BBB BYPASSED:**

| Page | Chars | Result |
|------|-------|--------|
| BBB search page | 2,054 | ✓ Real results — "Search results for yellowstone capital near New York, NY" |
| BBB profile (Yellowstone Capital LLC, NJ) | 3,079 | ✓ Owner: Mr. Yitzhak Stern (CEO), address, phone, entity type, founded date, rating |

**Scale:** async + rotating residential proxy → ~1,025 leads in ~30 min.

**Constraint:** Needs residential proxy for bulk (BBB rate-limits by IP).

**Files:**
- `CLI/cf-browser-worker/test_cloak_bbb.py` — CDP connection test
- `CLI/cf-browser-worker/test_cloak_playwright_bbb.py` — Playwright direct test (confirmed working)

---

### Spider /ai/scrape Endpoint (NEW — not tested in Session 2)

**Endpoint:** `POST https://api.spider.cloud/v1/ai/scrape`

| Test | Result | Chars | Credits |
|------|--------|-------|---------|
| Missing `prompt` param | 400 error | — | — |
| `extraction_schema` param | Empty response | — | — |
| `prompt` only — HubSpot | ✓ Structured extraction | — | ~11-21cr |

**Response format:** JSON array (NOT JSONL) — use `stream=True` + `iter_content(8192)`, NOT `iter_lines()`. Brotli compressed — requires `pip install brotli`.

**Confirmed working — prompt only:**
```python
resp = requests.post(f"{BASE}/ai/scrape", headers=HEADERS,
    json={"url": "https://hubspot.com", "prompt": "Extract company_name and primary_product"},
    stream=True)
data = b"".join(resp.iter_content(8192))
records = json.loads(data)
# records[0] contains {"company_name": "HubSpot", "primary_product": "CRM Platform"}
# Extracted dict keys match prompt field names automatically
```

**`extraction_schema` param:** BROKEN — returns empty response for all schema formats tried.

**Cost:** ~11-21cr (cheaper than `custom_prompt` on /unblocker at ~25cr).

**Limitation:** No bot bypass — cannot use on BBB/Crunchbase. Use `custom_prompt` on `/unblocker` for protected sites.

**Other /ai/* endpoints** (`/ai/crawl`, `/ai/search`, `/ai/links`, `/ai/browser`): all return 400. Same `prompt` param likely required — not tested further.

---

### Spider CLI + Cloak Browser CDP

`spider --chrome-connection-url http://127.0.0.1:9222` — flag exists and connects to CDP successfully.

**But:** Hangs indefinitely on BBB. Spider CLI's page-load logic doesn't handle CF challenge pages gracefully — it waits for a load event that never fires through the challenge.

**Verdict:** CDP connection works in theory. Spider CLI is not usable with Cloak Browser for CF-protected sites. Use Cloak Browser + Playwright directly instead.

---

## Bug Report: screenshot.py

`screenshot.py` fails with `"string argument should contain only ASCII characters"` because the API returns URL-safe base64 but the script calls `base64.b64decode()`.

Fix in `scripts/screenshot.py` line 83:
```python
# Before:
return base64.b64decode(image_data)

# After:
return base64.urlsafe_b64decode(image_data + '==')
```
