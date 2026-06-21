---
paths:
  - "scripts/**/*.py"
---

# Scraping Conventions

## Waterfall Tiers

Start at Tier 1. Escalate only when the current tier fails. Never jump tiers preemptively.

| Tier | Tool | Cost | When to Use |
|------|------|------|-------------|
| 1 | Spider CLI -- HTTP mode | Free | Static pages, no JS required |
| 2 | Spider CLI -- headless (`--headless`) | Free | JS-rendered, no bot protection |
| 3 | Spider CLI -- stealth headless | Free | Light bot detection |
| 4 | Spider Cloud API -- basic (`request: http`) | ~$0.001/page | Batches >50 URLs |
| 5 | Spider Cloud API -- chrome + readability | ~$0.005/page | JS-heavy, need clean markdown |
| 6 | Spider Cloud API -- proxy enabled | ~$0.0075/page | Rate-limited or geo-restricted |
| 7 | Spider Cloud -- unblocker mode | ~$0.01/page | Moderate bot protection |
| 8 | SeleniumBase UC (Python) | Time only | DataDome, CF JS challenges -- last resort |

- Tiers 1-3: Spider CLI binary (`cargo install spider_cli`)
- Tiers 4-7: Spider Cloud API. Clients in `scripts/spider_client.py` and `scripts/_config.py`
- Tier 8: Separate tool outside this repo

## Escalation Flow

```
CLI HTTP -> blocked/empty? -> CLI headless -> JS challenge? -> Cloud chrome
-> rate limited? -> Add proxy -> bot protected? -> Use unblocker
-> DataDome/CF challenge? -> SeleniumBase (Tier 8)
```

If a site is known-hard (DataDome confirmed, CF JS verified), skip to Tier 8.

## Hard Rules

- **CLI before Cloud.** CLI is free. Cloud costs credits. Only upgrade when CLI fails.
- **`--limit 25 --depth 2`** is the standard research crawl. Extra pages rarely add value.
- **`--return-format markdown`** for any output going to an LLM prompt.
- **`readability=True`** (API) for clean content. `readability=False` when you need nav/footer signals.
- **`estimate_cost()` before any batch run >50 URLs.**
- **Never hardcode `SPIDER_API_KEY`.** Load from `.env` via `load_dotenv()` only.
- **`block-images` + `stealth` together** for headless runs on commercial sites.

## Spider Cloud API -- Streaming Gotcha

Spider Cloud returns chunked JSONL, not standard JSON. Never call `.json()` on the response.

```python
# WRONG -- causes "Response ended prematurely" or JSONDecodeError
resp = requests.post(ENDPOINT, json=payload, headers=headers)
data = resp.json()  # will fail on chunked JSONL

# CORRECT -- stream=True + iter_lines()
resp = requests.post(ENDPOINT, json=payload, headers=headers, stream=True)
for line in resp.iter_lines():
    if line:
        record = json.loads(line)
        break
```

This applies to all Spider Cloud endpoints. If a Cloud tier (T4-T7) returns errors that CLI doesn't, check for `.json()` usage first.

## Use Cases by Task

| Task | Tier | Command/Method |
|------|------|----------------|
| Competitor homepage intel | 1 | CLI HTTP, `--return-format markdown --limit 1` |
| Competitor full site crawl | 1 | CLI HTTP, `--limit 25 --depth 2` |
| Playbook research | 1-2 | CLI HTTP first, headless if empty |
| Company website enrichment (batch) | 4-5 | Cloud API, `fetch_pages_batch` |
| JS-heavy SaaS site | 2-3 | CLI headless + stealth |
| Gated/auth-walled content | 2 + cookie | CLI headless + `--cookie` |
| Protected site (no DataDome) | 7 | Cloud unblocker mode |
| DataDome-protected | 8 | SeleniumBase UC -- skip all Spider tiers |

## Standard CLI Commands

```bash
# Research crawl
spider --url URL --return-format markdown --limit 25 --depth 2 scrape --output-html

# Link map
spider --url URL --limit 50 crawl --output-links

# Full-site download
spider --url URL download -t _temp_downloads

# JS-rendered (headless)
spider --url URL --headless scrape --output-html

# Stealth + headless
spider --url URL --stealth --headless scrape --output-html

# With auth cookie
spider --url URL --cookie "session=abc123; token=xyz" scrape --output-html

# With proxy
spider --url URL --proxy-url http://proxy:8080 --stealth scrape --output-html

# Cloud unblocker via CLI
spider --url URL --spider-cloud-key $SPIDER_API_KEY --spider-cloud-mode unblocker scrape --output-html
```

## Standard Flag Reference

| Flag | Default | Purpose |
|------|---------|---------|
| `--limit` | unlimited | Max pages. Use 25 for research, 10 for quick intel |
| `--depth` | unlimited | Max crawl depth. Use 1-2 for most tasks |
| `--return-format markdown` | raw | Convert HTML to markdown (LLM input) |
| `--headless` | off | Enable browser rendering (JS sites) |
| `--stealth` | off | Bot detection evasion |
| `--delay` | 0 | Polite delay between requests (ms) |
| `--respect-robots-txt` | off | Honor robots.txt |
| `--block-images` | off | Skip image loading (faster headless) |
| `readability=True` (API) | True | Strip nav/footer. Set False for signal detection |
