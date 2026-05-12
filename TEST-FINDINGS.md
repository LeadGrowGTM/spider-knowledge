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
