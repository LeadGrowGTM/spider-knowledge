# Domain Layout

## Context Type: Single-Context

spider-cli is a **single-context repo**. There is one domain — Spider Cloud web scraping — and one primary concern: retrieving web content cheaply and reliably for LeadGrow's GTM pipeline.

There are no multi-tenant client partitions, no user accounts, no persistent state beyond the API key. Every script is stateless: input URL in, content out.

## Domain Document Locations

| Document | Location | What It Contains |
|----------|----------|-----------------|
| Waterfall tier rules | `.claude/rules/scraping-conventions.md` | 8-tier escalation logic, CLI commands, hard rules |
| API reference | `API-REFERENCE.md` | All Spider Cloud endpoints, every parameter |
| Pre-built scrapers | `SCRAPER-DIRECTORY.md` | 30,090+ Fetch API scrapers, categories |
| Live site results | `SITE-COMPATIBILITY.md` | Per-site test outcomes, confirmed blocked sites |
| Test data | `TEST-FINDINGS.md` | Real credit costs, timing, raw findings |
| Config presets | `scripts/_config.py` | Level 1/2/3 waterfall params, LinkedIn presets |

## Knowledge Tiers in This Repo

This repo stores knowledge at two maturity levels:

- **Verified findings** (`SITE-COMPATIBILITY.md`, `TEST-FINDINGS.md`) — real test results, real credit costs. Treat as ground truth.
- **Config presets** (`_config.py`) — distilled from findings. L1/L2/L3 params encode confirmed working combinations.

Anything in `scripts/test_*.py` is exploratory — findings from those scripts should be promoted to `SITE-COMPATIBILITY.md` once confirmed.

## Where New Domain Knowledge Goes

- New site test result → `SITE-COMPATIBILITY.md` (verified section)
- New confirmed waterfall shortcut → `.claude/rules/scraping-conventions.md`
- New pre-built scraper found → `SCRAPER-DIRECTORY.md`
- New API parameter behavior confirmed → `API-REFERENCE.md`
- Provisional observation → `TEST-FINDINGS.md`
