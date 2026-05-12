#!/usr/bin/env python3
"""
Spider Cloud full gauntlet — tests every meaningful tier/proxy combo against a target URL.
Records: status, content_length, cost_credits, duration_ms, preview.

Usage:
    python scripts/test_gauntlet.py [URL]
    python scripts/test_gauntlet.py https://www.crunchbase.com/organization/stripe
"""

import json
import os
import sys
import time

import requests
from dotenv import load_dotenv

load_dotenv(r"C:\Users\mitch\Everything_CC\.env")

KEY = os.getenv("SPIDER_API_KEY")
BRIGHTDATA = os.getenv("BRIGHTDATA_UNBLOCKER_PROXY", "")
BASE = "https://api.spider.cloud"
HEADERS = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}

URL = sys.argv[1] if len(sys.argv) > 1 else "https://www.crunchbase.com/organization/stripe"
MIN_USEFUL = 500  # chars — below this = blocked/empty

TIERS = [
    {
        "id": "T1-http",
        "label": "HTTP (plain)",
        "endpoint": "/scrape",
        "params": {
            "request": "http",
            "return_format": "markdown",
            "readability": True,
            "metadata": True,
        },
    },
    {
        "id": "T1-smart",
        "label": "Smart (http-first, auto-upgrades)",
        "endpoint": "/scrape",
        "params": {
            "request": "smart",
            "return_format": "markdown",
            "readability": True,
            "metadata": True,
        },
    },
    {
        "id": "T2-chrome",
        "label": "Chrome (headless)",
        "endpoint": "/scrape",
        "params": {
            "request": "chrome",
            "render_js": True,
            "return_format": "markdown",
            "readability": True,
            "metadata": True,
            "block_ads": True,
            "block_images": True,
        },
    },
    {
        "id": "T2-chrome-stealth",
        "label": "Chrome + stealth",
        "endpoint": "/scrape",
        "params": {
            "request": "chrome",
            "render_js": True,
            "stealth": True,
            "return_format": "markdown",
            "readability": True,
            "metadata": True,
        },
    },
    {
        "id": "T2-chrome-resi",
        "label": "Chrome + residential proxy",
        "endpoint": "/scrape",
        "params": {
            "request": "chrome",
            "render_js": True,
            "stealth": True,
            "proxy": "residential",
            "return_format": "markdown",
            "readability": True,
            "metadata": True,
        },
    },
    {
        "id": "T2-chrome-isp",
        "label": "Chrome + ISP proxy",
        "endpoint": "/scrape",
        "params": {
            "request": "chrome",
            "render_js": True,
            "stealth": True,
            "proxy": "isp",
            "return_format": "markdown",
            "readability": True,
            "metadata": True,
        },
    },
    {
        "id": "T2-chrome-mobile",
        "label": "Chrome + mobile proxy",
        "endpoint": "/scrape",
        "params": {
            "request": "chrome",
            "render_js": True,
            "stealth": True,
            "proxy": "mobile",
            "return_format": "markdown",
            "readability": True,
            "metadata": True,
        },
    },
    {
        "id": "T3-unblocker",
        "label": "Unblocker (basic)",
        "endpoint": "/unblocker",
        "params": {
            "request": "smart",
            "return_format": "markdown",
            "readability": True,
            "metadata": True,
        },
    },
    {
        "id": "T3-unblocker-chrome",
        "label": "Unblocker + chrome + render_js",
        "endpoint": "/unblocker",
        "params": {
            "request": "chrome",
            "render_js": True,
            "return_format": "markdown",
            "readability": True,
            "stealth": True,
            "metadata": True,
        },
    },
    {
        "id": "T3-unblocker-resi",
        "label": "Unblocker + residential proxy",
        "endpoint": "/unblocker",
        "params": {
            "request": "chrome",
            "render_js": True,
            "stealth": True,
            "proxy": "residential",
            "return_format": "markdown",
            "readability": True,
            "metadata": True,
        },
    },
    {
        "id": "T3-unblocker-isp",
        "label": "Unblocker + ISP proxy",
        "endpoint": "/unblocker",
        "params": {
            "request": "chrome",
            "render_js": True,
            "stealth": True,
            "proxy": "isp",
            "return_format": "markdown",
            "readability": True,
            "metadata": True,
        },
    },
]

# Add BrightData tier if key available
if BRIGHTDATA:
    TIERS.append({
        "id": "T3-unblocker-brightdata",
        "label": "Unblocker + BrightData ISP (BYOP)",
        "endpoint": "/unblocker",
        "params": {
            "request": "chrome",
            "render_js": True,
            "stealth": True,
            "proxy": "isp",
            "remote_proxy": BRIGHTDATA,
            "return_format": "markdown",
            "readability": True,
            "metadata": True,
        },
    })
else:
    print("NOTE: BRIGHTDATA_UNBLOCKER_PROXY not set — skipping BrightData tier\n")


def parse_response(resp):
    """Handle both list and JSONL Spider responses."""
    if not resp.text.strip():
        return []
    try:
        d = json.loads(resp.text)
        return d if isinstance(d, list) else [d]
    except Exception:
        records = []
        for line in resp.text.splitlines():
            line = line.strip()
            if line:
                try:
                    obj = json.loads(line)
                    records.extend(obj) if isinstance(obj, list) else records.append(obj)
                except Exception:
                    pass
        return records


def run_tier(tier):
    payload = {"url": URL, **tier["params"]}
    endpoint = f"{BASE}{tier['endpoint']}"

    t0 = time.time()
    try:
        resp = requests.post(endpoint, headers=HEADERS, json=payload, timeout=120, stream=True)
        elapsed = time.time() - t0

        http_status = resp.status_code
        raw = b""
        for chunk in resp.iter_content(chunk_size=8192):
            raw += chunk
        resp_text = raw.decode("utf-8", errors="replace")

        if http_status != 200:
            return {
                "status": "FAIL",
                "http": http_status,
                "elapsed": round(elapsed, 1),
                "content_len": 0,
                "cost_cr": 0,
                "error": resp_text[:200],
            }

        records = parse_response(type("R", (), {"text": resp_text, "ok": True})())
        if not records:
            return {
                "status": "EMPTY",
                "http": http_status,
                "elapsed": round(elapsed, 1),
                "content_len": 0,
                "cost_cr": 0,
                "error": resp_text[:200],
            }

        rec = records[0]
        content = rec.get("content", "")
        costs = rec.get("costs", {})
        total_cost = costs.get("total_cost", 0) if isinstance(costs, dict) else 0
        duration_ms = rec.get("duration_elasped_ms", 0)

        ok = len(content) >= MIN_USEFUL
        return {
            "status": "OK" if ok else "BLOCKED",
            "http": http_status,
            "elapsed": round(elapsed, 1),
            "content_len": len(content),
            "cost_cr": round(total_cost, 2),
            "duration_ms": duration_ms,
            "preview": content[:300].replace("\n", " ") if ok else rec.get("error", resp_text[:200]),
        }

    except Exception as e:
        return {
            "status": "ERROR",
            "http": 0,
            "elapsed": round(time.time() - t0, 1),
            "content_len": 0,
            "cost_cr": 0,
            "error": str(e)[:200],
        }


# ── Run ──────────────────────────────────────────────────────────────────────

if not KEY:
    print("ERROR: SPIDER_API_KEY not set")
    sys.exit(1)

print(f"Target: {URL}")
print(f"Key: {KEY[:8]}...")
print(f"Tiers: {len(TIERS)}\n")
print(f"{'ID':<26} {'Status':<8} {'HTTP':<5} {'Chars':<8} {'Cr':<6} {'Sec':<6}")
print("-" * 65)

results = []
for tier in TIERS:
    print(f"  {tier['id']:<24} ...", end="", flush=True)
    r = run_tier(tier)
    results.append({"tier": tier, "result": r})

    status_str = r["status"]
    print(
        f"\r  {tier['id']:<24} {status_str:<8} {r['http']:<5} "
        f"{r.get('content_len', 0):<8} {r.get('cost_cr', 0):<6} {r['elapsed']:<6}"
    )

# ── Summary ──────────────────────────────────────────────────────────────────

print("\n\n=== RESULTS SUMMARY ===\n")
winners = [r for r in results if r["result"]["status"] == "OK"]
if winners:
    print(f"WORKING TIERS ({len(winners)}):")
    for r in winners:
        t, res = r["tier"], r["result"]
        print(f"  {t['id']} — {res['content_len']} chars, {res['cost_cr']}cr, {res['elapsed']}s")
        print(f"  Preview: {res.get('preview', '')[:200]}\n")
else:
    print("NO TIERS RETURNED USEFUL CONTENT.")

print("\nFULL RESULTS (JSON):")
for r in results:
    t, res = r["tier"], r["result"]
    print(f"  {t['id']}: {res['status']} | {res.get('content_len', 0)} chars | "
          f"{res.get('cost_cr', 0)}cr | {res['elapsed']}s"
          + (f" | {res.get('error', '')[:80]}" if res["status"] != "OK" else ""))
