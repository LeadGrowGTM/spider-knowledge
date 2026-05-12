# spider-cli — LeadGrow Spider Knowledge Repo

LeadGrow's complete Spider scraping reference, scripts, and findings.
Upstream tool: [spider-rs/spider](https://github.com/spider-rs/spider) | Cloud API: [spider.cloud](https://spider.cloud)

## What's Here

| File | Contents |
|------|----------|
| `CLAUDE.md` | 8-tier waterfall, standard commands, rules — start here |
| `API-REFERENCE.md` | All 11 endpoints, every parameter, credit costs, Python SDK |
| `SCRAPER-DIRECTORY.md` | 30,090 pre-built scrapers, Fetch API pattern, categories |
| `TEST-FINDINGS.md` | Live test results — what works, what doesn't, real costs |
| `SITE-COMPATIBILITY.md` | B2B site benchmarks — Apollo, LinkedIn, BBB, G2, Crunchbase, etc. |
| `scripts/` | Production Python scripts for all endpoints |
| `scripts/probe_tiers.py` | Auto-probe T4-T7 on any URL — stops at first passing tier |

## Quick Start

```bash
# Install dependencies
pip install requests aiohttp python-dotenv

# Set API key
export SPIDER_API_KEY=sk-xxx  # or add to .env

# Scrape a single page
python scripts/scrape.py https://example.com

# Crawl a site (5 pages)
python scripts/crawl.py https://example.com --limit 5

# Use pre-built scraper
python -c "
import requests, os
resp = requests.post('https://api.spider.cloud/fetch/github.com/trending',
    headers={'Authorization': f'Bearer {os.environ[\"SPIDER_API_KEY\"]}'},
    json={'return_format': 'markdown'})
print(resp.json()[0]['content'][:500])
"
```

## Waterfall Decision (Evidence-Based)

```
Problem: Need web content from a URL

Is it G2 / Crunchbase / DataDome-confirmed?
  YES → SeleniumBase UC (skip all Spider tiers)

Is it LinkedIn company about/profile?
  YES → Unblocker + BrightData ISP proxy + auth cookie (complex setup)
  LinkedIn jobs page? → T3 Unblocker (works without auth, 12cr, 13s)

Is it a pre-built scraper domain? (github, quotes sites, etc.)
  YES → Fetch API: POST /fetch/{domain}/{path} — structured data, ~9cr

Standard site:
  T1 HTTP/Smart:  9-10cr, 1-2s  → try first (95% of public sites)
  T2 Chrome:      9-10cr, 8s    → JS SPAs, no scroll unless lazy-load confirmed
  T2 scroll:      30-42cr, 6s   → lazy-loaded sections ONLY (scroll breaks cache = 4x cost)
  T2 residential: 28cr, 40s    → rate-limited sites (Indeed, etc.)
  T3 Unblocker:   11-13cr, 13s  → moderate bot protection
```

See `TEST-FINDINGS.md` for full live test data.

## Scripts

| Script | Purpose |
|--------|---------|
| `scripts/_config.py` | All waterfall presets (LEVEL_1/2/3, LinkedIn params) |
| `scripts/scrape.py` | Single page scrape |
| `scripts/crawl.py` | Multi-page crawl |
| `scripts/batch.py` | Batch URL processing |
| `scripts/links.py` | Link extraction |
| `scripts/screenshot.py` | Page screenshots |
| `scripts/transform.py` | HTML → markdown conversion |
| `scripts/spider_client.py` | Async batch client with retry/rate-limit |

## Environment Variables

```
SPIDER_API_KEY              Required — from spider.cloud dashboard
BRIGHTDATA_UNBLOCKER_PROXY  Optional — for LinkedIn profiles and hard targets
```

## Credits

10,000 credits = $1. Live-verified costs in `TEST-FINDINGS.md`.
Check balance: `GET https://api.spider.cloud/data/credits`
