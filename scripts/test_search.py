#!/usr/bin/env python3
"""
Spider Cloud /search endpoint test — web search + crawl.

Usage:
    python scripts/test_search.py
"""

import json
import os
import sys
import time

import requests
from dotenv import load_dotenv

# Load from root .env (same pattern as test_gauntlet.py)
load_dotenv(r"C:\Users\mitch\Everything_CC\.env")

KEY = os.getenv("SPIDER_API_KEY")
BASE = "https://api.spider.cloud"
HEADERS = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}

if not KEY:
    print("ERROR: SPIDER_API_KEY not set")
    sys.exit(1)

QUERY = "B2B SaaS companies Chicago 2025"
PAYLOAD = {
    "search": QUERY,
    "search_limit": 3,
    "limit": 1,
    "fetch_page_content": True,
    "return_format": "markdown",
    "request": "http",
}

print(f"Search query: {QUERY}")
print(f"Params: search_limit=3, limit=1, fetch_page_content=True, return_format=markdown")
print()

t0 = time.time()
resp = requests.post(f"{BASE}/search", headers=HEADERS, json=PAYLOAD, timeout=90, stream=True)
elapsed = time.time() - t0

print(f"HTTP status: {resp.status_code}")
print(f"Time: {elapsed:.1f}s")

raw = b""
for chunk in resp.iter_content(chunk_size=8192):
    raw += chunk
resp_text = raw.decode("utf-8", errors="replace")

# Try parsing
try:
    data = json.loads(resp_text)
    records = data if isinstance(data, list) else [data]
except Exception:
    records = []
    for line in resp_text.splitlines():
        line = line.strip()
        if line:
            try:
                obj = json.loads(line)
                records.extend(obj) if isinstance(obj, list) else records.append(obj)
            except Exception:
                pass

print(f"Records returned: {len(records)}")
print()

total_cost = 0
total_chars = 0

for i, rec in enumerate(records):
    url = rec.get("url", "N/A")
    content = rec.get("content", "")
    costs = rec.get("costs", {})
    cost = costs.get("total_cost", 0) if isinstance(costs, dict) else 0
    error = rec.get("error", "")
    metadata = rec.get("metadata", {})

    total_cost += cost
    total_chars += len(content)

    print(f"--- Record {i+1} ---")
    print(f"  URL: {url}")
    print(f"  Content chars: {len(content)}")
    print(f"  Cost: {cost:.2f}cr")
    print(f"  Error: {error[:100] if error else 'none'}")
    print(f"  Metadata keys: {list(metadata.keys()) if isinstance(metadata, dict) else 'N/A'}")
    if content:
        print(f"  Preview: {content[:300].replace(chr(10), ' ')}")
    print()

print(f"=== TOTALS ===")
print(f"Total chars: {total_chars}")
print(f"Total cost: {total_cost:.2f}cr")
print(f"Total time: {elapsed:.1f}s")
print()

# Show raw response structure for first record (for REFERENCE.md)
if records:
    print("=== FIRST RECORD KEYS ===")
    print(list(records[0].keys()))
