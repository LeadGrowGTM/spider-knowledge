#!/usr/bin/env python3
"""Test Spider /browser endpoint — unknown if it exists or differs from /scrape chrome."""
import os, requests, json
from dotenv import load_dotenv

load_dotenv(r"C:\Users\mitch\Everything_CC\.env")
KEY = os.getenv("SPIDER_API_KEY")
HEADERS = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}
BASE = "https://api.spider.cloud"

TESTS = [
    ("POST /browser basic", f"{BASE}/browser", {
        "url": "https://example.com",
        "return_format": "markdown",
        "readability": True,
        "metadata": True,
    }),
    ("POST /browser chrome+render_js", f"{BASE}/browser", {
        "url": "https://example.com",
        "request": "chrome",
        "render_js": True,
        "return_format": "markdown",
        "readability": True,
    }),
]

for label, url, payload in TESTS:
    print(f"\n{label}")
    resp = requests.post(url, headers=HEADERS, json=payload, timeout=30, stream=True)
    print(f"  Status: {resp.status_code}")
    body = b""
    for chunk in resp.iter_content(8192):
        body += chunk
    text = body.decode("utf-8", errors="replace")
    print(f"  Length: {len(text)} chars")
    print(f"  Body: {text[:400]}")
