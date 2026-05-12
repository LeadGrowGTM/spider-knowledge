# Spider Cloud API — Complete Reference

Full reference for all Spider Cloud API endpoints, parameters, and patterns.
Source: spider.cloud/docs/api | Python SDK: `pip install spider_client`

## Authentication

```
Authorization: Bearer sk-xxxx...
Content-Type: application/json
```

Base URL: `https://api.spider.cloud`

Set `SPIDER_API_KEY` in `.env`. Never hardcode.

## Credit System

- **10,000 credits = $1**
- Level 1 (smart): ~1 credit/page
- Level 2 (chrome): ~3-5 credits/page
- Level 3 (unblocker): ~10-15 credits/page
- Proxy: +50% per request
- Cache: 50% cost reduction (2-day default TTL)
- `estimate_cost(num_urls)` in `spider_client.py` before any batch >50 URLs

---

## Endpoints

### POST /crawl

Recursively crawl entire websites, follow all links.

```python
payload = {
    "url": "https://example.com",
    "limit": 25,           # max pages
    "depth": 2,            # max crawl depth
    **LEVEL_1_PARAMS       # from _config.py
}
```

**Crawl-only parameters:**
| Param | Type | Description |
|-------|------|-------------|
| `limit` | int | Max pages to crawl (default: unlimited) |
| `depth` | int | Max link depth (default: unlimited) |
| `delay` | int | ms between requests (polite crawling) |
| `budget` | object | Crawl budget by path prefix |
| `blacklist` | array | URL patterns to skip |
| `whitelist` | array | URL patterns to include only |
| `subdomains` | bool | Follow subdomains (default: false) |
| `tld` | bool | Follow TLD variations (default: false) |

**Response:** Chunked JSONL stream. Use `stream=True` + `iter_lines()` — never `.json()`.

---

### POST /scrape

Single page extraction. No crawl, no link following.

```python
payload = {
    "url": "https://example.com/page",
    **LEVEL_1_PARAMS  # or LEVEL_2_PARAMS for JS sites
}
```

**Not available on /scrape:** `limit`, `depth`, `delay`

---

### POST /unblocker

Anti-bot bypass for protected sites (Cloudflare, DataDome, G2, LinkedIn).

```python
payload = {
    "url": "https://protected-site.com",
    **LEVEL_3_PARAMS,
    # Optional: AI extraction
    "custom_prompt": "Extract company name, pricing, and contact info",
    # OR: Schema extraction
    "extraction_schema": {
        "name": "Company",
        "description": "Company profile data",
        "schema": '{"type":"object","properties":{"name":{"type":"string"}}}',
        "strict": True
    }
}
```

AI extraction result: `response[0]['metadata']['extracted_data']`

**Not available on /unblocker:** `limit`, `depth`, `delay`

---

### POST /search

Web search + crawl results.

```python
payload = {
    "search": "SaaS companies using HubSpot in Chicago",
    "search_limit": 10,    # number of search results
    "limit": 5,            # pages to crawl per result
    "fetch_page_content": True,
    "return_format": "markdown",
    "request": "http"
}
```

---

### POST /links

Extract all hyperlinks from a page or site.

```python
payload = {
    "url": "https://example.com",
    "limit": 50,
    "depth": 1
}
```

Returns list of `{url, text, internal}` objects.

---

### POST /screenshot

Capture full-page or viewport screenshot.

```python
payload = {
    "url": "https://example.com",
    "full_page": True,      # default: True
    "format": "png",        # png | jpeg | webp
    "quality": 90,          # 1-100 (jpeg/webp only)
    "viewport_width": 1280,
    "viewport_height": 800
}
```

**Not available on /screenshot:** `request`, `return_format`, `readability`

---

### POST /transform

Convert raw HTML or PDF to clean output. No external request — processes supplied content.

```python
payload = {
    "body": [{"html": "<html>...</html>"}],  # or PDF bytes
    "readability": True,
    "return_format": "markdown"  # markdown | text
}
```

Use for: post-processing raw HTML you already have, PDF extraction.

---

### POST /fetch/{domain}/{path}

Pre-configured scrapers. AI-discovered configs per domain, validated and cached.

```
POST https://api.spider.cloud/fetch/amazon.com/s?k=laptop
POST https://api.spider.cloud/fetch/linkedin.com/company/stripe
POST https://api.spider.cloud/fetch/google.com/search?q=crm+software
```

No additional configuration required — the config is pre-built and cached.
Returns structured data with fields specific to that domain/path combination.

See `SCRAPER-DIRECTORY.md` for the 30,090 available scrapers by category.

---

### WS /v1/browser

WebSocket browser automation via CDP or WebDriver BiDi.

```javascript
const browser = await puppeteer.connect({
    browserWSEndpoint: `wss://api.spider.cloud/v1/browser?key=${API_KEY}`
});
```

Use for: complex automation, multi-step interactions, session management.

---

### Proxy (HTTP proxy.spider.cloud)

Route your own requests through Spider's proxy pool.

```python
proxies = {
    "http": f"http://{API_KEY}:@proxy.spider.cloud",
    "https": f"http://{API_KEY}:@proxy.spider.cloud"
}
# Pool types via header:
headers = {"x-spider-pool": "residential"}  # residential | mobile | isp
```

50% cost reduction vs using `proxy_enabled` in API calls.

---

### GET /data/scraper-directory

Browse available scraper configs.

```python
response = requests.get(
    "https://api.spider.cloud/data/scraper-directory",
    headers={"Authorization": f"Bearer {SPIDER_API_KEY}"}
)
# Filter by domain or category
response = requests.get(
    "https://api.spider.cloud/data/scraper-directory?domain=amazon.com",
    headers=headers
)
```

---

### GET /data/crawl_logs

Last 24h of crawl/scrape logs for your account.

---

### GET /data/credits

Check remaining credit balance.

---

## Common Parameters (All Endpoints)

### Request Mode

| Value | Cost | Use When |
|-------|------|----------|
| `"http"` | 1x | Static HTML, no JS |
| `"smart"` | 1x | Default — auto-upgrades to Chrome if needed |
| `"chrome"` | 3-5x | JS-rendered SPAs (React, Vue, Webflow) |
| `"smart_mode"` | 1-3x | Like smart but with fingerprint evasion |

### Output Format

| Param | Values | Description |
|-------|--------|-------------|
| `return_format` | `markdown`, `text`, `raw`, `html` | Content format |
| `readability` | bool (default: true) | Strip nav/footer/ads. Set False for signal detection |
| `filter_output_main_only` | bool (default: true) | Keep only main content. **Set False to keep footer/sidebar** |
| `filter_output_images` | bool | Remove image markdown from output |
| `return_json_data` | bool | Include JSON-LD structured data from `<script>` tags |
| `metadata` | bool | Include page title, description, headers |

### Proxy & Anti-Bot

| Param | Type | Description |
|-------|------|-------------|
| `proxy_enabled` | bool | Enable residential proxy rotation |
| `proxy` | string | Pool: `residential`, `isp`, `mobile` |
| `remote_proxy` | string | BrightData BYOP proxy URL |
| `stealth` | bool | Fingerprint evasion (default: true for chrome) |

### Performance

| Param | Type | Description |
|-------|------|-------------|
| `cache` | bool | Enable HTTP cache (2-day TTL, 50% cost reduction) |
| `block_ads` | bool | Block ad requests |
| `block_analytics` | bool | Block analytics (GA, etc.) |
| `block_images` | bool | Skip image loading (faster headless) |
| `block_stylesheets` | bool | Skip CSS loading |
| `request_timeout` | int | Seconds before timeout |
| `max_credits_allowed` | int | Hard cap on credits for this request |
| `max_credits_per_page` | int | Per-page credit cap |

### Browser / JS Rendering

| Param | Type | Description |
|-------|------|-------------|
| `render_js` | bool | Enable JS execution (requires chrome mode) |
| `scroll` | int | Scroll for N milliseconds (triggers lazy-load) |
| `wait_for` | object | Wait condition before capture (see below) |
| `screenshot` | bool | Capture screenshot alongside content |
| `full_page` | bool | Full page vs viewport screenshot |

**wait_for object:**
```python
"wait_for": {
    "idle_network0": {"secs": 5, "nanos": 0},  # wait for network idle
    "delay": {"timeout": {"secs": 2, "nanos": 0}},  # fixed delay
    "selector": {"value": "#main-content"},  # wait for element
}
```

### Content Targeting

| Param | Type | Description |
|-------|------|-------------|
| `root_selector` | string | CSS selector — only extract this element |
| `exclude_selector` | string | CSS selector — exclude this element |
| `cookie` | string | Cookie header value for auth |
| `headers` | object | Custom request headers |

### Automation

| Param | Type | Description |
|-------|------|-------------|
| `run_in_background` | bool | Async execution — poll for result |
| `webhook_url` | string | POST result to URL when complete |
| `execution_scripts` | array | JavaScript to run before capture |

### Geolocation

| Param | Type | Description |
|-------|------|-------------|
| `geolocation` | string | Country code for geo-targeted proxy (e.g., `"US"`) |
| `locale` | string | Browser locale (e.g., `"en-US"`) |

---

## AI Studio Methods

Requires active AI Studio subscription (spider.cloud/ai/pricing).

```python
client = Spider(api_key=SPIDER_API_KEY)

# Natural language guided extraction
result = client.ai_scrape("https://example.com", "Extract all product names and prices")
result = client.ai_crawl("https://example.com", "Find all pricing information across the site")
result = client.ai_search("Chicago B2B SaaS companies using Salesforce")
result = client.ai_browser("https://example.com", "Login and navigate to the dashboard")
result = client.ai_links("https://example.com", "Return only links to pricing or plans pages")
```

---

## Response Format

**Most endpoints return chunked JSONL.** `/fetch/{domain}/{path}` returns a plain list.

Each record (live-verified 2026-05-12):

```json
{
  "url": "https://example.com/page",
  "content": "# Page Title\n\nContent in markdown...",
  "status": 200,
  "metadata": {
    "title": "Page Title",
    "description": "Meta description",
    "language": "en"
  },
  "json_data": { },
  "css_extracted": null,
  "duration_elasped_ms": 1234,
  "error": null,
  "costs": { "total_cost": 0.00001 }
}
```

### /fetch/{domain}/{path} — returns list, not JSONL

```python
# CORRECT for /fetch
resp = requests.post("https://api.spider.cloud/fetch/github.com/trending", ...)
results = resp.json()  # list, not JSONL
content = results[0]["content"]

# CORRECT for /crawl, /scrape, /unblocker (JSONL)
resp = requests.post(endpoint, json=payload, headers=headers, stream=True)
results = []
for line in resp.iter_lines():
    if line:
        results.append(json.loads(line))
```
```

**CRITICAL: Never use `.json()` on Spider Cloud responses.** Always stream:

```python
# CORRECT
resp = requests.post(endpoint, json=payload, headers=headers, stream=True)
results = []
for line in resp.iter_lines():
    if line:
        results.append(json.loads(line))

# ALSO CORRECT (aiohttp)
async with session.post(endpoint, json=payload) as resp:
    async for line in resp.content:
        if line.strip():
            record = json.loads(line)
```

---

## Python SDK Quick Reference

```python
from spider import Spider

client = Spider(api_key="sk-xxx")  # or uses SPIDER_API_KEY env var

# Scrape single page
result = client.scrape_url("https://example.com")

# Crawl site
result = client.crawl_url("https://example.com", params={"limit": 10})

# Stream crawl
def handle(data): print(data["url"])
client.crawl_url("https://example.com", stream=True, callback=handle)

# Search
result = client.search("SaaS CRM companies Chicago", params={"limit": 5})

# Links
links = client.links("https://example.com")

# Screenshot
img = client.screenshot("https://example.com")

# Transform HTML → markdown
result = client.transform([{"html": raw_html}], params={"return_format": "markdown"})

# Unblocker with AI extraction
result = client.unblocker("https://g2.com/products/hubspot", params={
    "custom_prompt": "Extract product name, rating, review count, and top 3 features"
})
extracted = result[0]["metadata"]["extracted_data"]

# Credits
balance = client.get_credits()

# Content-type variants (fourth arg)
result = client.crawl_url(url, params, stream, "text/csv")  # CSV output
```

---

## LeadGrow Config Reference

All production presets in `tools/spider/_config.py`:

| Preset | Mode | Cost | Use |
|--------|------|------|-----|
| `LEVEL_1_PARAMS` | smart + residential proxy | ~1cr/page | Static/server-rendered sites |
| `LEVEL_2_PARAMS` | chrome + scroll + stealth | ~3-5cr/page | JS SPAs, lazy-load |
| `LEVEL_3_PARAMS` | unblocker + BrightData ISP | ~10-15cr/page | Anti-bot protected |
| `LINKEDIN_EXTRACTION_PARAMS` | smart + html + JSON-LD | ~1cr/page | LinkedIn URL extraction pass 1 |
| `LINKEDIN_EXTRACTION_JS_PARAMS` | chrome + BrightData | ~10cr/page | LinkedIn URL extraction pass 2 |

`filter_output_main_only: False` is required whenever you need footer/sidebar/nav content.
`return_json_data: True` captures JSON-LD structured data embedded in `<script>` tags.
