# Issue Tracker

## Location

Issues are tracked on GitHub:
**https://github.com/LeadGrowGTM/spider-knowledge/issues**

Remote confirmed via:
```
origin  https://github.com/LeadGrowGTM/spider-knowledge.git (fetch)
origin  https://github.com/LeadGrowGTM/spider-knowledge.git (push)
```

## Issue Categories for This Repo

Since spider-cli is a knowledge and scripting repo (not a product), issues tend to fall into two buckets:

1. **Site compatibility breakage** — a site that previously worked at a given tier now fails (bot detection upgraded, layout changed, JSONL parsing error).
2. **Script bugs** — a Python script raises an exception, returns wrong output, or incurs unexpected credit costs.

## Filing a Good Issue

Include:
- The exact command or script call that failed
- The target URL (or domain pattern)
- The tier that was attempted (T1-T8)
- Expected vs actual output (content length, error message, HTTP status)
- Credit cost if unexpected

## Cross-Reference

- Site-specific outcomes: `SITE-COMPATIBILITY.md`
- Live test data: `TEST-FINDINGS.md`
- Scraping tier rules: `.claude/rules/scraping-conventions.md`
