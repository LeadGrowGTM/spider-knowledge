#!/usr/bin/env python3
"""
Test Crunchbase via Spider pre-built scraper directory.
SITE-COMPATIBILITY.md says Crunchbase is blocked at all tiers —
but the scraper directory claims to have a config for it.
This verifies which is true.
"""

import json
import os
import sys

import requests
from dotenv import load_dotenv

# Load from Everything_CC root
load_dotenv(r"C:\Users\mitch\Everything_CC\.env")

KEY = os.getenv("SPIDER_API_KEY")
BASE = "https://api.spider.cloud"
HEADERS = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}

TARGETS = [
    ("crunchbase.com", "/organization/stripe"),
    ("crunchbase.com", "/organization/openai"),
]


def fetch_scraper(domain, path):
    url = f"{BASE}/fetch/{domain}{path}"
    print(f"\nFetch API: POST {url}")
    try:
        resp = requests.post(
            url,
            headers=HEADERS,
            json={"return_format": "markdown", "metadata": True},
            timeout=60,
        )
        print(f"  Status: {resp.status_code}")
        print(f"  Raw length: {len(resp.text)} chars")

        if not resp.ok:
            print(f"  Error body: {resp.text[:300]}")
            return

        try:
            records = resp.json()
            if not records:
                print("  Empty records list")
                return
            rec = records[0]
            content = rec.get("content", "")
            print(f"  Content length: {len(content)} chars")
            if content:
                print(f"  Preview:\n{content[:600]}")
            else:
                print(f"  Keys in record: {list(rec.keys())}")
                print(f"  Full record: {json.dumps(rec, indent=2)[:500]}")
        except Exception as e:
            print(f"  JSON parse error: {e}")
            print(f"  Raw: {resp.text[:400]}")
    except Exception as e:
        print(f"  Request failed: {e}")


if not KEY:
    print("ERROR: SPIDER_API_KEY not set")
    sys.exit(1)

print(f"Key loaded: {KEY[:8]}...")

for domain, path in TARGETS:
    fetch_scraper(domain, path)
