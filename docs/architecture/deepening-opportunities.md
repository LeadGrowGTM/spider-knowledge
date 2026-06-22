# Deepening Opportunities

Concrete improvement candidates based on interface-depth analysis. Each entry includes the problem, a proposed solution, and impact rating.

---

## 1. Duplicated `url_to_filename` function

**Problem:** `url_to_filename(url)` is copy-pasted identically in `crawl.py` and `batch.py`. Any change (e.g., handling query strings, Windows-safe characters) must be applied in two places. This is a shallow interface leak masquerading as convenience.

**Proposed Solution:** Move `url_to_filename` into `_config.py` (or a new `scripts/utils.py`) and import it in both callers.

```python
# scripts/utils.py
from urllib.parse import urlparse

def url_to_filename(url: str) -> str:
    parsed = urlparse(url)
    path = parsed.path.strip("/").replace("/", "_") or "index"
    return f"{path}.md"
```

**Impact: LOW** — Safe mechanical refactor. No behavior change. Prevents drift between the two implementations.

---

## 2. Divergent `estimate_cost()` implementations

**Problem:** `spider_client.py` and `batch.py` each have an `estimate_cost()` function with different formulas and different return shapes.

- `spider_client.py`: takes `cost_per_page=0.005`, returns dict with `estimated_credits` as `int(num_urls * cost_per_page * 10000)`
- `batch.py`: hardcodes `credits_per_url=50`, returns `estimated_credits` as `num_urls * 50`

These produce different estimates for the same input and can't be reasoned about together.

**Proposed Solution:** Consolidate into one function in `scripts/utils.py` with a `tier` parameter that maps to a known credit cost:

```python
TIER_CREDIT_COSTS = {"T4": 10, "T5": 50, "T6": 75, "T7": 100}

def estimate_cost(num_urls: int, tier: str = "T5") -> dict:
    credits = num_urls * TIER_CREDIT_COSTS[tier]
    return {"urls": num_urls, "tier": tier, "credits": credits, "usd": credits / 10000}
```

**Impact: MEDIUM** — Aligns cost estimation with the waterfall tier model, makes batch planning more accurate, and removes silent inconsistency between the two entry points.

---

## 3. `strip_markdown_images` in `_config.py` (wrong abstraction level)

**Problem:** `strip_markdown_images(content)` is a post-processing utility. It has no business living in a config module. Config modules should hold constants and credential loading — not content transformation logic. Placing it here widens the config interface unnecessarily and makes it harder to discover.

**Proposed Solution:** Move to `scripts/utils.py`. Update the one known import site.

**Impact: LOW** — No behavior change. Config interface shrinks. Post-processing utilities have a proper home.

---

## 4. JSONL streaming not abstracted

**Problem:** The correct Spider Cloud response parsing pattern (`stream=True` + `iter_lines()` + `json.loads(line)`) is manually implemented in `probe_tiers.py`. Meanwhile, `scrape.py`, `crawl.py`, and `batch.py` all call `.json()` directly on the response — which is documented as incorrect in `scraping-conventions.md`. The streaming pattern is a seam that doesn't exist as a shared abstraction.

**Proposed Solution:** Add a `parse_spider_response(response)` function in `scripts/utils.py` or `spider_client.py`:

```python
def parse_spider_response(response) -> list[dict]:
    """Parse Spider Cloud JSONL streaming response. Never call .json() directly."""
    records = []
    for line in response.iter_lines():
        if line:
            record = json.loads(line)
            if isinstance(record, list):
                records.extend(record)
            else:
                records.append(record)
    return records
```

Then update all callers to use this. The `.json()` calls in `scrape.py` and `crawl.py` are latent bugs — they work until Spider Cloud changes its response chunking behavior.

**Impact: HIGH** — Prevents a class of `JSONDecodeError` / "Response ended prematurely" failures that are already documented as gotchas. This is the most important missing seam in the codebase.

---

## 5. `spider_client.py` has a side-effect import (multi-path `.env` loader)

**Problem:** On import, `spider_client.py` walks a hardcoded list of `.env` file paths including `Path.home() / 'MACH4_2' / 'gtme-skills' / '.env'` — a path specific to the developer's old machine. This side effect runs silently at import time and leaks machine-specific state into a shared module.

**Proposed Solution:** Remove the multi-path search. Require callers to call `load_dotenv()` before importing, or accept the API key as a parameter to `fetch_page` / `fetch_pages_batch`. The module should not do credential discovery on its own.

```python
# Before any import of spider_client, callers should:
from dotenv import load_dotenv
load_dotenv()  # respects .env in cwd or DOTENV_PATH
```

**Impact: MEDIUM** — Removes a stale machine path, prevents silent failures when the env file isn't found (currently fails quietly, leaving `SPIDER_API_KEY=None` and producing a confusing error at request time).

---

## 6. `probe_tier` is not importable

**Problem:** `probe_tier(url, tier)` in `probe_tiers.py` is a useful function — test whether a given tier works for a URL. But it's locked inside a CLI script with no `if __name__ == "__main__"` guard on its tier-list constant, making it awkward to import and reuse in tests or other scripts.

**Proposed Solution:** Extract `probe_tier` and `TIERS` into `spider_client.py` or `utils.py`, leaving `probe_tiers.py` as a thin CLI wrapper:

```python
# probe_tiers.py becomes:
from spider_client import probe_tier, TIERS
# ... just the main() function
```

**Impact: MEDIUM** — Enables unit-testing the tier probe logic without subprocess calls, and makes `TIERS` available as the authoritative tier registry for `estimate_cost` and documentation generation.
