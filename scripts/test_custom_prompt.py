#!/usr/bin/env python3
"""
Spider Cloud /unblocker with custom_prompt — AI extraction test.

Usage:
    python scripts/test_custom_prompt.py
"""

import json
import os
import sys
import time

import requests
from dotenv import load_dotenv

load_dotenv(r"C:\Users\mitch\Everything_CC\.env")

KEY = os.getenv("SPIDER_API_KEY")
BASE = "https://api.spider.cloud"
HEADERS = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}

if not KEY:
    print("ERROR: SPIDER_API_KEY not set")
    sys.exit(1)

TEST_URL = "https://stripe.com"
PROMPT = "Extract: company name, primary product, pricing model, and key customer segments"

PAYLOAD = {
    "url": TEST_URL,
    "request": "smart",
    "return_format": "markdown",
    "readability": True,
    "metadata": True,
    "custom_prompt": PROMPT,
}

print(f"URL: {TEST_URL}")
print(f"Prompt: {PROMPT}")
print(f"Request: smart, return_format: markdown")
print()

t0 = time.time()
resp = requests.post(f"{BASE}/unblocker", headers=HEADERS, json=PAYLOAD, timeout=120, stream=True)
elapsed = time.time() - t0

print(f"HTTP status: {resp.status_code}")
print(f"Time: {elapsed:.1f}s")

raw = b""
for chunk in resp.iter_content(chunk_size=8192):
    raw += chunk
resp_text = raw.decode("utf-8", errors="replace")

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

print(f"Records: {len(records)}")
print()

if not records:
    print("ERROR: No records returned")
    print("Raw response (first 500 chars):", resp_text[:500])
    sys.exit(1)

rec = records[0]
content = rec.get("content", "")
costs = rec.get("costs", {})
cost = costs.get("total_cost", 0) if isinstance(costs, dict) else 0
metadata = rec.get("metadata", {})
error = rec.get("error", "")

print(f"=== RESPONSE STRUCTURE ===")
print(f"Top-level keys: {list(rec.keys())}")
print()

print(f"=== CONTENT ({len(content)} chars) ===")
print(content[:500] if content else "(empty)")
print()

print(f"=== METADATA ===")
if isinstance(metadata, dict):
    print(f"Metadata keys: {list(metadata.keys())}")
    # Check for extracted_data — this is where custom_prompt results may land
    extracted = metadata.get("extracted_data")
    ai_data = metadata.get("ai_data")
    extraction = metadata.get("extraction")
    print(f"  extracted_data: {extracted}")
    print(f"  ai_data: {ai_data}")
    print(f"  extraction: {extraction}")
    # Print all metadata for discovery
    for k, v in metadata.items():
        print(f"  {k}: {str(v)[:200]}")
else:
    print(f"Metadata: {metadata}")
print()

print(f"=== COST & TIMING ===")
print(f"Cost: {cost:.2f}cr")
print(f"Elapsed: {elapsed:.1f}s")
print(f"Error: {error[:100] if error else 'none'}")
