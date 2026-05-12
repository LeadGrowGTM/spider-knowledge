#!/usr/bin/env python3
"""Query scraper directory for a domain — shows confidence_score, validation_count."""
import json, os, sys
import requests
from dotenv import load_dotenv

load_dotenv(r"C:\Users\mitch\Everything_CC\.env")
KEY = os.getenv("SPIDER_API_KEY")
HEADERS = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}

search = sys.argv[1] if len(sys.argv) > 1 else "crunchbase"

resp = requests.get("https://api.spider.cloud/data/scraper-directory", headers=HEADERS)
data = resp.json()
entries = data.get("data", [])
print(f"Total directory entries: {len(entries)}")

matches = [e for e in entries if search.lower() in e.get("domain", "").lower()]
print(f"Matches for '{search}': {len(matches)}\n")
for e in matches:
    print(json.dumps(e, indent=2))
