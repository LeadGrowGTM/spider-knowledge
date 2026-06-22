# Automation Recommendations

Claude Code automation recommendations specific to spider-cli.

---

## Pre-commit Hooks

### 1. Run offline tests on commit
**What:** Run `pytest tests/test_core.py` before any commit lands.
**Why it helps:** The test suite is fast (0.28s, 28 tests, no network calls). Catches config regressions — e.g., a refactor that accidentally sets `LEVEL_3_PARAMS["cache"] = True` or strips `filter_output_main_only` from LinkedIn presets.
**Implementation:**
```bash
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: pytest-core
        name: pytest (offline)
        entry: bash -c "cd scripts && python -m pytest ../tests/test_core.py -q"
        language: system
        pass_filenames: false
```

### 2. Check for hardcoded API key
**What:** Grep for `SPIDER_API_KEY` literal string values (not env references) before commit.
**Why it helps:** Prevents credential leaks. The `credential-safety` workspace rule requires this, and the `.env` is gitignored — but a developer copy-pasting from a test could accidentally hardcode a key.
**Implementation:**
```bash
# pre-commit hook
if git diff --cached | grep -E "sk-[a-zA-Z0-9]{20,}"; then
  echo "ERROR: Possible API key in diff"; exit 1
fi
```

### 3. Block `.json()` calls on Spider Cloud responses
**What:** Static grep check that no new calls to `.json()` appear on Spider Cloud response objects in `scripts/`.
**Why it helps:** The JSONL streaming gotcha is documented in two places but `scrape.py` and `crawl.py` still use `.json()`. A hook that warns on new `.json()` patterns in scripts prevents the pattern spreading while existing cases are tracked.
**Implementation:**
```bash
# Check for response.json() in new/modified script files
git diff --cached -- scripts/*.py | grep "^\+" | grep "response\.json()"
```

---

## Skills That Benefit This Repo

### `tdd` skill
**What:** Test-driven development loop.
**Why it helps:** When adding a new tier to the waterfall or modifying `_config.py` presets, the TDD skill enforces writing the test before the change. This matters here because config bugs (wrong `filter_output_main_only`, wrong proxy setting) are silent — they don't raise exceptions, they just return wrong content.

### `diagnosing-bugs` skill
**What:** Structured bug diagnosis workflow.
**Why it helps:** Spider Cloud failures are ambiguous — empty content could mean bot block, JSONL parse error, wrong tier, insufficient credits, or a site-side change. The diagnosing-bugs skill provides a structured checklist that prevents jumping to "upgrade the tier" before confirming the actual failure mode.

### `caveman` skill
**What:** Simplification review.
**Why it helps:** `batch.py` and `spider_client.py` have duplicated logic. When consolidating `url_to_filename` and `estimate_cost` into a shared utils module, the caveman skill prevents over-engineering the extraction (no abstract base classes needed — a simple utility module is fine).

---

## MCP Server Connections

### Spider Cloud API via HTTP (no MCP needed)
Spider Cloud has a clean REST API already wrapped by this repo's scripts. No MCP server needed — the scripts ARE the interface. Adding an MCP layer here would be indirection for no gain.

### File system MCP (if doing bulk result analysis)
**What:** When running batch scrapes that produce hundreds of output `.md` files, a file-system MCP would let Claude search/filter results without manual glob commands.
**Why it helps:** Post-batch analysis (find all pages where content < 500 bytes, find all failed URLs) currently requires custom scripts. A filesystem MCP makes ad-hoc analysis conversational.
**Implementation sketch:** Use the built-in filesystem MCP server, scoped to `results/` output directories.

---

## Custom Agents for Common Tasks

### `tier-prober` agent
**What:** Given a list of new domains, probe each one with `probe_tiers.py` and append results to `SITE-COMPATIBILITY.md`.
**Why it helps:** Currently a manual process — run the script, read the output, hand-edit the markdown. An agent automates the record-keeping.
**Implementation sketch:**
```
For each domain in input list:
  1. Run: python scripts/probe_tiers.py {url}
  2. Parse winning tier and cost from output
  3. Append row to SITE-COMPATIBILITY.md in correct table section
  4. Commit with message "chore: add {domain} to site compatibility table"
```

### `cost-guard` agent
**What:** Before any batch run, scan the URL list, estimate cost via `estimate_cost()`, and block execution if estimated cost exceeds $5.
**Why it helps:** The `estimate_cost()` call is documented as required before any batch >50 URLs, but it's not enforced. This agent makes the gate automatic.
**Implementation sketch:**
```python
from spider_client import estimate_cost
estimate = estimate_cost(len(urls))
if float(estimate["estimated_total"].strip("$")) > 5.0:
    raise ValueError(f"Batch cost {estimate['estimated_total']} exceeds $5 limit. Run with --override-cost-gate to proceed.")
```

---

## File Watchers / Background Automations

### Reindex `SITE-COMPATIBILITY.md` into knowledge graph on change
**What:** When `SITE-COMPATIBILITY.md` is modified, trigger a nexus_remember write with the updated site tier data.
**Why it helps:** Site compatibility findings are institutional knowledge that benefits all LeadGrow engineers. Currently the data lives only in a file; contributing it to the Nexus KG makes it searchable across projects.
**Implementation sketch:** Pre-commit hook or file watcher that calls `nexus_remember` with new/changed site rows.

### Auto-run `probe_tiers.py` on 429/empty-content errors
**What:** When any script logs a failure (HTTP 429, content < 500 bytes, empty response), automatically re-run `probe_tiers.py` against the failing URL to find the correct tier.
**Why it helps:** Currently failures require manual investigation. An error handler that automatically runs the tier probe and reports the winning tier turns a manual debugging step into an automated recommendation.
