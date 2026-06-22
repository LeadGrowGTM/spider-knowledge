# ADR-0001: Waterfall Tier Escalation Model

## Status
Accepted

## Context

LeadGrow's GTM pipeline needs to scrape thousands of company websites for enrichment. These sites vary widely: some are static HTML, others are React SPAs, and some use enterprise anti-bot solutions (DataDome, Cloudflare JS challenge). Scraping costs money (Spider Cloud credits) and time. The naive approach — always using the most capable (most expensive) tier — burns credits on sites that would have yielded fine content at Tier 1.

Three competing pressures shaped the design:
1. **Cost control** — Chrome + proxy costs ~7.5x more per page than basic HTTP.
2. **Coverage** — Some sites genuinely require JS rendering or unblocker routing.
3. **Operational simplicity** — Engineers should not need to guess which tier to use on each run.

## Decision

Implement a deterministic 8-tier waterfall: always start at the cheapest tier that could plausibly work; escalate only when the current tier returns empty, blocked, or too-short content. Hard exceptions are pre-baked as routing rules (known DataDome sites skip directly to Tier 8; LinkedIn always uses the Unblocker + BrightData path).

Tiers 1-3 use the free Spider CLI binary. Tiers 4-7 use the paid Spider Cloud API with `_config.py` presets (LEVEL_1 / LEVEL_2 / LEVEL_3). Tier 8 (SeleniumBase UC) is outside this repo's scope.

The `probe_tiers.py` script operationalizes this: it tests T4-T7 in sequence, stops at the first tier that returns content above `MIN_CONTENT_BYTES` (500), and reports the winning tier + cost. This result is then recorded in `SITE-COMPATIBILITY.md` so future calls to the same domain skip the probe.

## Consequences

**Good:**
- Typical enrichment runs (public SaaS sites) stay at T1 or T4, costing ~$0.001/page.
- The waterfall is teachable and auditable — any engineer can read `scraping-conventions.md` and understand the routing decision.
- Known-blocked sites (Crunchbase, ZoomInfo) are explicitly documented rather than retried wastefully.
- `estimate_cost()` enforces a cost-gate before any batch over 50 URLs.

**Bad:**
- Multi-tier probing adds latency when a site genuinely requires T6/T7. The probe itself consumes credits.
- The waterfall requires maintenance: when a site upgrades its bot detection, its tier entry in `SITE-COMPATIBILITY.md` goes stale and must be re-probed.
- LinkedIn's separate preset path (LINKEDIN_EXTRACTION_PARAMS / LINKEDIN_EXTRACTION_JS_PARAMS) is a fork in the waterfall that must be kept in sync with any changes to the shared `_config.py` presets.
- `filter_output_main_only` defaulting to True in LEVEL_1 and being intentionally omitted (not set to False) is a subtle trap — the comment in `_config.py` documents this but any refactor that "cleans up" the omission breaks LinkedIn footer extraction.
