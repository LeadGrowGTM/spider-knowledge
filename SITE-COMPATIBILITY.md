# Spider Waterfall — Site Compatibility Benchmarks

Tested: 2026-05-04
Environment: Windows 11, Python 3.11, SeleniumBase 4.48.4, spider_cli 2.51.157
Spider Cloud: 201,113 credits confirmed available

---

## Consolidated Results

| Domain | Tier Required | Strategy | Content | Cost/page | Notes |
|--------|--------------|----------|---------|-----------|-------|
| Apollo | T1 | Spider CLI / plain HTTP | 541KB | $0.00 | Marketing shell — data behind auth |
| LinkedIn Public | T1 | Spider CLI / plain HTTP | 476KB | $0.00 | SSR shell — data behind auth |
| ZoomInfo | BLOCKED (Spider) / T8 (UC) | All 11 Spider tiers blocked (0 chars, 0.1s). SeleniumBase UC works. | 9.7KB | $0.00 | Limited public data via UC. Spider returns empty instantly — not even attempting. |
| BBB | T8 | SeleniumBase UC | 241KB | $0.00 | Full directory accessible |
| Owler | T8 | SeleniumBase UC | 259KB | $0.00 | Company profiles accessible |
| RocketReach | T8 | SeleniumBase UC | 167KB | $0.00 | Profile pages accessible |
| Clutch | T8 | SeleniumBase UC | 2.8MB | $0.00 | Full agency directory accessible |
| D&B | T8 | SeleniumBase UC | 4.6MB | $0.00 | Full company directory accessible |
| G2 | BLOCKED | DataDome — all tiers fail | — | — | Per-request reconnect + residential proxy needed |
| Crunchbase | BLOCKED | Cloudflare — all 11 tiers fail | — | — | Full gauntlet tested 2026-05-12. T1 returns 70-140 chars (CF challenge). T2+proxies ERRORs (CF kills connection mid-stream). T3 unblocker returns 45 chars in 0.1s (bails instantly). Fetch API 503. Only path: logged-in cookie injection. |

**Total cost: $0.00**

---

## Pass Details

### Pass 1 — Spider CLI T1 (plain HTTP)
Apollo and LinkedIn return 200 at T1. Both are SSR shells — the JS-rendered company data requires auth. Useful for tech stack detection and page structure, not lead data.

### Pass 2 — Spider Cloud T4-T7
Initial test showed false 401s due to streaming parse bug (`.json()` on chunked response). Fixed to `stream=True` + line-by-line JSON. Retested Crunchbase at T4/T5/T7 — all fail with empty response. Cloudflare blocks Spider Cloud including smart/unblocker mode. 201K credits confirmed available on account.

### Pass 3 — SeleniumBase UC T8 (no cookies)
6/8 bypassed cold. BBB, Owler, RocketReach, Clutch, D&B all yield real content. ZoomInfo returns minimal public data. Crunchbase (Cloudflare) and G2 (DataDome) remain blocked.

---

## Key Findings

1. **UC mode handles most commercial B2B sites for free.** BBB, Owler, RocketReach, Clutch, D&B are legitimate enrichment sources accessible at zero cost.

2. **Spider Cloud T4-T7 advantage is speed/scale, not bypass power.** For the 6 UC-passing sites, Cloud lets you run parallel batches without spinning up Chrome instances. Worth using for bulk enrichment runs once UC confirms a site is accessible.

3. **Two genuinely impenetrable targets:**
   - **Crunchbase** — Enterprise Cloudflare. Cookie injection (logged-in session) is the only viable path.
   - **G2** — DataDome. Requires per-request `uc_open_with_reconnect` + likely residential proxy. Not worth the effort for most use cases.

4. **"Plain HTTP pass" != usable data.** LinkedIn and Apollo return large payloads at T1 but actual contact/company data is gated.

5. **Spider CLI installed** at `spider_cli 2.51.157` via `cargo`. Requires VS 2022 Build Tools (C++ workload) on Windows — one-time install.

---

## Crunchbase Full Gauntlet (2026-05-12)

Tested all 11 meaningful tier/proxy combos via `scripts/test_gauntlet.py`:

| Tier | Status | Chars | Time | Detail |
|------|--------|-------|------|--------|
| T1 http | BLOCKED | 70 | 0.1s | Cloudflare challenge page |
| T1 smart | BLOCKED | 140 | 0.2s | Cloudflare challenge page |
| T2 chrome | BLOCKED | 140 | 0.1s | Cloudflare challenge page |
| T2 chrome + stealth | ERROR | 0 | 77.8s | "Response ended prematurely" — CF kills connection |
| T2 chrome + residential | ERROR | 0 | 107.2s | "Response ended prematurely" |
| T2 chrome + ISP | ERROR | 0 | 78.6s | "Response ended prematurely" |
| T2 chrome + mobile | ERROR | 0 | 120.1s | Timeout — CF kills before response |
| T3 unblocker | BLOCKED | 45 | 1.1s | Returns instantly, not penetrating |
| T3 unblocker + chrome | BLOCKED | 45 | 0.1s | Same |
| T3 unblocker + residential | BLOCKED | 45 | 0.1s | Same |
| T3 unblocker + ISP | BLOCKED | 45 | 0.1s | Same |

**Verdict:** Crunchbase is impenetrable to Spider Cloud at all tiers. T2 proxy variants get connection-killed by Cloudflare mid-stream (not a Spider bug — the proxy IP is fingerprinted). T3 unblocker bails in 0.1s — likely recognizes the domain and gives up. BrightData BYOP not tested (no key configured).

## Waterfall Correction

Original probe script had two bugs:
- Only implemented T1-T6 (missing T7 unblocker)
- Used `requests.json()` on Spider Cloud's chunked streaming response — caused false "Response ended prematurely" errors at T4-T6

Both fixed. T7 retest on Crunchbase confirmed it still blocks regardless.

---

## Next Steps

- [ ] Retest T4-T7 on BBB/Owler/Clutch/D&B to benchmark Cloud speed vs UC for bulk ops
- [ ] G2: test DataDome per-request reconnect pattern (`uc_open_with_reconnect` on every page)
- [ ] Wire Spider API calls through lg-llm-runtime `tracked_call()` when V3 Track A ships