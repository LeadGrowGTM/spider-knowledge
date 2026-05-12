# Spider Scraper Directory

30,090 pre-configured scrapers across 45 categories. No setup required.
Browser: spider.cloud/scrapers | API: `POST /fetch/{domain}/{path}`

## How It Works

Spider pre-builds extraction configs for popular websites using AI. Configs are validated, cached, and maintained. You call the Fetch API with the domain + path — Spider handles the rest.

```python
import requests

SPIDER_API_KEY = "sk-xxx"  # or from os.environ

def fetch_scraper(domain: str, path: str, **params) -> list[dict]:
    """
    Use a pre-configured Spider scraper.
    
    Returns list of dicts with keys: content, url, status, metadata, costs,
    css_extracted, duration_elasped_ms, error
    
    NOTE: Returns a list directly (not JSONL) — use resp.json(), not iter_lines().
    """
    url = f"https://api.spider.cloud/fetch/{domain}{path}"
    payload = {
        "return_format": "markdown",
        "metadata": True,
        **params
    }
    resp = requests.post(
        url,
        headers={
            "Authorization": f"Bearer {SPIDER_API_KEY}",
            "Content-Type": "application/json"
        },
        json=payload,
        timeout=30
    )
    resp.raise_for_status()
    return resp.json()  # returns list, not JSONL


# Examples — verified working live 2026-05-12
github_trending = fetch_scraper("github.com", "/trending")
quotes = fetch_scraper("quotes.toscrape.com", "/")

# Access content
print(github_trending[0]["content"])  # markdown
print(github_trending[0]["url"])
print(github_trending[0]["costs"])    # credit cost info
```

## Scraper Directory API

Browse and query available configurations. **Live-verified 2026-05-12: 3 entries in public directory.**

```python
# List all scrapers — response is paginated dict, entries in data["data"]
resp = requests.get(
    "https://api.spider.cloud/data/scraper-directory",
    headers={"Authorization": f"Bearer {SPIDER_API_KEY}"}
)
result = resp.json()
# result = {"data": [...], "total": 3, "page": 1, "limit": 20, "total_pages": 1}
entries = result["data"]

# Paginate
resp = requests.get(
    "https://api.spider.cloud/data/scraper-directory?page=2",
    headers={"Authorization": f"Bearer {SPIDER_API_KEY}"}
)

# Filter by domain or category (if supported)
resp = requests.get(
    "https://api.spider.cloud/data/scraper-directory?domain=amazon.com",
    headers={"Authorization": f"Bearer {SPIDER_API_KEY}"}
)
```

Each scraper entry includes:
- `id` — UUID
- `domain` — base domain
- `path_pattern` — URL path this config targets (e.g. `/trending`)
- `display_name` — human name
- `description` — what the page contains
- `category` — domain category (see below)
- `confidence_score` — extraction accuracy score (0-1)
- `fields_count` — number of structured fields extracted
- `validation_count` — times the config has been validated
- `slug` — URL-friendly identifier
- `tags` — array of tags (nullable)

## Available Categories (45 total, 30,090 scrapers)

### High-Value for LeadGrow

| Category | Count | Key Sites |
|----------|-------|-----------|
| **SaaS & B2B** | 603 | G2, Capterra, GetApp, Product Hunt, Crunchbase, PitchBook |
| **Jobs** | 274 | Indeed, LinkedIn Jobs, Glassdoor, Greenhouse, Lever, Workable |
| **Finance** | 426 | Crunchbase funding, AngelList, SEC EDGAR, Bloomberg, Yahoo Finance |
| **Real Estate** | 90 | Zillow, LoopNet, CoStar, Realtor.com |
| **Reviews** | 42 | G2, Capterra, TrustRadius, Trustpilot |

### Research & Intelligence

| Category | Count | Key Sites |
|----------|-------|-----------|
| **Search** | 28 | Google, Bing, DuckDuckGo, Yandex, Baidu, Google Maps, Google Scholar |
| **News** | 926 | Reuters, AP, TechCrunch, Forbes, Bloomberg, WSJ |
| **Science & Research** | 84 | PubMed, arXiv, Google Scholar, ResearchGate |
| **Education** | 620 | Coursera, Udemy, edX, LinkedIn Learning, Khan Academy |

### Consumer & E-Commerce

| Category | Count | Key Sites |
|----------|-------|-----------|
| **E-Commerce** | 463 | Amazon, Walmart, eBay, Target, Costco, Etsy, Best Buy |
| **Fashion & Beauty** | 75 | Nike, Sephora, ASOS, Zara, H&M |
| **Travel** | 282 | Expedia, Booking.com, Airbnb, TripAdvisor, Kayak |
| **Automotive** | 276 | CarGurus, AutoTrader, Cars.com, KBB, Edmunds |
| **Health** | 152 | WebMD, Healthgrades, Zocdoc, GoodRx |

### Tech & Developer

| Category | Count | Key Sites |
|----------|-------|-----------|
| **Gaming** | 372 | Steam, Twitch, IGN, Metacritic, itch.io |
| **Media** | 678 | YouTube, Netflix (metadata), Spotify, IMDb, Rotten Tomatoes |
| **Social** | 272 | LinkedIn, Twitter/X, Reddit, GitHub, ProductHunt |
| **Sports & Fitness** | 247 | ESPN, NFL.com, NBA.com, Strava |

## Confirmed Available Scrapers (Live-Verified 2026-05-12)

Directory API: 3 entries. Fetch API: confirmed working on github.com/trending (returns real repo data).

| Domain | Path | Category | Confidence | Fields | Validations |
|--------|------|----------|------------|--------|-------------|
| github.com | /trending | directory | 0.78 | — | 3 |
| quotes.toscrape.com | / | blog | 0.83 | 11 | 0 |
| httpbin.org | / | documentation | 0.72 | 9 | 0 |

**Note:** The directory API (`/data/scraper-directory`) only shows 3 entries. The spider.cloud/scrapers page claims 30,090 — those are likely accessible via `/fetch/{domain}/{path}` but not indexed in the directory API yet. Test any domain you want to use: if `/fetch/domain/path` returns content, it works.

Full catalog: spider.cloud/scrapers (browser playground with test capability)

## Decision: Fetch API vs. Standard Scrape

```
Have a pre-built scraper for this domain?
├─ YES → Use /fetch/{domain}/{path} (structured data, no config needed)
└─ NO  → Use /scrape or /crawl with appropriate LEVEL_* params
         └─ Need structured extraction? → Use unblocker + custom_prompt or extraction_schema
```

## LeadGrow Use Cases

### G2 Product Reviews
```python
# Extract company reviews from G2
results = fetch_scraper("g2.com", "/products/hubspot-crm/reviews")
# Returns: reviewer info, ratings, pros/cons, review text
```

### LinkedIn Company Page
```python
# Get company profile data
results = fetch_scraper("linkedin.com", "/company/stripe/about")
```

### Job Postings (competitor hiring signals)
```python
# Indeed company jobs
results = fetch_scraper("indeed.com", "/cmp/Stripe/jobs")

# Greenhouse ATS
results = fetch_scraper("greenhouse.io", "/company/stripe")
```

### Crunchbase Funding
```python
# Company funding data
results = fetch_scraper("crunchbase.com", "/organization/stripe")
```

### Google Search
```python
# SaaS companies in a niche
results = fetch_scraper("google.com", "/search?q=b2b+saas+cold+email+software")
```

### Product Hunt
```python
# New products in a category
results = fetch_scraper("producthunt.com", "/topics/sales")
```

## Error Handling

```python
def safe_fetch_scraper(domain: str, path: str, fallback_to_scrape=True) -> list[dict]:
    try:
        results = fetch_scraper(domain, path)
        if results:
            return results
    except requests.HTTPError as e:
        if e.response.status_code == 404:
            # No pre-built scraper for this domain/path
            if fallback_to_scrape:
                from spider._config import ENDPOINTS, get_headers, LEVEL_1_PARAMS
                resp = requests.post(
                    ENDPOINTS["scrape"],
                    headers=get_headers(),
                    json={"url": f"https://{domain}{path}", **LEVEL_1_PARAMS},
                    stream=True
                )
                # ... standard scrape flow
    return []
```

## Notes

- Fetch API uses the same auth and response format (chunked JSONL) as all Spider endpoints
- Pre-configured scrapers handle anti-bot protections internally — no need to set `proxy_enabled` or `stealth` manually
- Configs are maintained by Spider — they break on site redesigns, Spider fixes them
- `confidence` score = historical extraction accuracy. Below 0.7 = treat results as draft
- For sites NOT in the directory: fall back to `/unblocker` + `custom_prompt` for structured extraction
