# Spider Knowledge Repo — Session Handoff
Date: 2026-05-12

## What Was Built This Session

### Repos
- **spider-knowledge** (`CLI/spider-cli/`, GitHub: LeadGrowGTM/spider-knowledge) — LeadGrow's Python reference repo
- **spider-cli** (`https://github.com/leadgrowgtm/spider-cli`) — upstream Rust monorepo (spider-rs/spider fork). NOT the same thing.

### Files Added/Changed in spider-knowledge
| File | What |
|------|------|
| `SITE-COMPATIBILITY.md` | Live-tested B2B site benchmark — which tier works per domain |
| `scripts/probe_tiers.py` | Auto-probe T4-T7 on unknown URL, stops at first passing tier |
| `scripts/test_gauntlet.py` | Full 11-tier gauntlet tester — runs every proxy/mode combo against a URL |
| `scripts/test_crunchbase.py` | Crunchbase-specific fetch API test |
| `scripts/query_directory.py` | Query /data/scraper-directory for a domain |
| `scripts/test_browser_endpoint.py` | Confirmed /browser = 404 |

### Skill Updated
`.claude/skills/spider/SKILL.md` — split from 528 lines → 94 lines. All detail moved to `REFERENCE.md`.
`.claude/skills/spider/REFERENCE.md` — new file, all endpoint docs.

---

## What We Learned (Live-Verified)

### Scraper Directory
- `/data/scraper-directory` returns **3 entries** on this account: github.com, quotes.toscrape.com, httpbin.org
- Spider markets "30,090 scrapers" — aspirational/marketing, NOT accessible via API
- `/fetch/crunchbase.com/...` = 503 despite directory listing it

### /browser Endpoint
- **Does not exist.** 404. Browser rendering = `request: "chrome"` on `/scrape` or `/unblocker`.

### Site Gauntlet Results
| Site | Spider Result | Working Path |
|------|--------------|--------------|
| Crunchbase | All 11 tiers blocked. T2+proxies = CF kills connection. T3 = 45 chars/0.1s (bails). | Logged-in cookie only |
| ZoomInfo | All 11 tiers = 0 chars/0.1s (Spider doesn't even attempt) | SeleniumBase UC (T8) |
| GitHub | T1 HTTP works. Fetch API works (9cr, 77k chars). | T1 or Fetch API |
| LinkedIn Jobs | T3 Unblocker works (12cr, 13s, 13k chars) | T3 Unblocker |
| Indeed | T2 Chrome + residential proxy (28cr, 40s, 38k chars) | T2 + resi proxy |

### Proxy Behavior
- `proxy: "residential"/"isp"/"mobile"` = Spider's own proxy pools
- `remote_proxy` = BYOP (any provider URL) — not tested, no key configured
- Unblocker internals unknown — Spider doesn't document it

---

## What's NOT Tested Yet
- `/search` endpoint on real targets
- `/crawl` on multi-page sites
- `custom_prompt` AI extraction on unblocker
- `extraction_schema` structured output
- `automation_scripts` / `execution_scripts` (JS injection)
- `wait_for` variants on real JS-heavy sites
- Gauntlet on BBB, Owler, RocketReach (T8 sites — do any Spider tiers work?)

---

## Key Commands
```bash
# Run full tier gauntlet on any URL
python CLI/spider-cli/scripts/test_gauntlet.py https://target.com

# Probe T4-T7 (stop at first win)
python CLI/spider-cli/scripts/probe_tiers.py https://target.com

# Query scraper directory
python CLI/spider-cli/scripts/query_directory.py domain.com
```

## Repos
- spider-knowledge: https://github.com/LeadGrowGTM/spider-knowledge
- spider-cli (Rust): https://github.com/leadgrowgtm/spider-cli
