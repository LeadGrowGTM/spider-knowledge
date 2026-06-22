# Triage Labels

Five canonical states for all issues in this repo.

## Labels

### `needs-triage`
**When to apply:** Issue just opened. No one has verified the failure or confirmed scope.
**Who acts next:** Repo owner or on-call engineer. Reproduce the failure, identify tier, assign correct label.
**Example:** "scrape.py returns empty content on apollo.io"

---

### `needs-info`
**When to apply:** The failure can't be reproduced without more details from the reporter — missing URL, missing error message, or unclear tier used.
**Who acts next:** Reporter must reply. If no reply within 5 business days, close.
**Example:** "batch.py doesn't work" with no URL or error attached.

---

### `ready-for-agent`
**When to apply:** Issue is fully scoped — URL known, tier known, expected output defined. An AI agent can attempt a fix or test update without human access.
**Who acts next:** Claude Code subagent. Invoke the `tdd` skill to reproduce, then fix.
**Example:** "probe_tiers.py crashes on T4 when API returns 429 — add retry handling for 429"

---

### `ready-for-human`
**When to apply:** Fix requires human judgment: API key rotation, BrightData proxy credential change, site unblocking strategy decision, or external vendor escalation.
**Who acts next:** Mitch or the GTM engineer with Spider Cloud account access.
**Example:** "LinkedIn unblocker stopped working — BrightData zone may need reconfiguration"

---

### `wontfix`
**When to apply:** The failing site is confirmed as DataDome / CF-JS protected and belongs at Tier 8 (SeleniumBase) which is out of scope for this repo. Or the site is explicitly listed as blocked in `SITE-COMPATIBILITY.md`.
**Who acts next:** Close the issue with a comment pointing to the correct tool/tier.
**Example:** "Crunchbase returns empty — tried all tiers" (documented blocked — use SeleniumBase)
