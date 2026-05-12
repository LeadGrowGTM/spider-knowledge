"""
Spider Cloud API Configuration

Full parameter reference: https://spider.cloud/docs/api
Browser API: https://spider.cloud/docs/api/browser

Waterfall levels for scraping:
  LEVEL_1_PARAMS  - Smart (fast, no JS, cheap) — most sites
  LEVEL_2_PARAMS  - Chrome + scroll + wait (JS-rendered sites)
  LEVEL_3_PARAMS  - Unblocker + BrightData (anti-bot protected)

LinkedIn-specific presets handle footer extraction correctly.
"""

import os
from dotenv import load_dotenv

load_dotenv()

SPIDER_API_KEY = os.getenv("SPIDER_API_KEY")
SPIDER_BASE_URL = "https://api.spider.cloud"

ENDPOINTS = {
    "scrape": f"{SPIDER_BASE_URL}/scrape",
    "crawl": f"{SPIDER_BASE_URL}/crawl",
    "unblocker": f"{SPIDER_BASE_URL}/unblocker",  # anti-bot bypass
    "links": f"{SPIDER_BASE_URL}/links",
    "screenshot": f"{SPIDER_BASE_URL}/screenshot",
    "transform": f"{SPIDER_BASE_URL}/transform",
    "search": f"{SPIDER_BASE_URL}/search",
}

BRIGHTDATA_PROXY_URL = os.getenv(
    "BRIGHTDATA_UNBLOCKER_PROXY",
    "http://brd-customer-hl_0719f08c-zone-enrichment_agent:oti9h43ztjrn@brd.superproxy.io:33335"
)

# =============================================================================
# Waterfall Level 1 — Smart (fast, no JS, cheap)
# Use for: most public pages, static sites, server-rendered HTML
# Cost: ~1 credit/page
# =============================================================================
LEVEL_1_PARAMS = {
    "return_format": "markdown",
    "readability": True,
    "request": "smart",          # adaptive: tries HTTP first, upgrades if needed
    "cache": True,
    "max_credits_allowed": 20,
    "request_timeout": 60,
    "proxy": "residential",
    "metadata": True,
    "block_ads": True,
    "block_analytics": True,
    "block_images": True,
    "block_stylesheets": True,
    "filter_output_images": True,
    # filter_output_main_only intentionally OMITTED — default true strips footer.
    # Set explicitly to False when you need nav/footer/sidebar content.
}

# =============================================================================
# Waterfall Level 2 — Chrome + scroll (JS-rendered sites)
# Use for: React/Vue/Webflow SPAs, lazy-loaded content, cookie consent gates
# Cost: ~3-5 credits/page
# =============================================================================
LEVEL_2_PARAMS = {
    "return_format": "markdown",
    "readability": True,
    "request": "chrome",
    "render_js": True,
    "scroll": 3000,              # infinite scroll for 3s — triggers lazy-loaded sections
    "wait_for": {
        "idle_network0": {"secs": 5, "nanos": 0},  # wait for network idle (max 5s)
    },
    "cache": True,
    "max_credits_allowed": 40,
    "request_timeout": 90,
    "proxy": "residential",
    "metadata": True,
    "block_ads": True,
    "block_analytics": True,
    "block_images": True,
    "block_stylesheets": True,
    "filter_output_images": True,
    "stealth": True,
}

# =============================================================================
# Waterfall Level 3 — Unblocker + BrightData (anti-bot protected)
# Use for: LinkedIn, G2, Crunchbase, Cloudflare-protected sites
# Endpoint: ENDPOINTS["unblocker"] (not /scrape)
# Cost: ~10-15 credits/page
# =============================================================================
LEVEL_3_PARAMS = {
    "return_format": "markdown",
    "readability": True,
    "request": "chrome",
    "render_js": True,
    "scroll": 3000,
    "wait_for": {
        "idle_network0": {"secs": 5, "nanos": 0},
    },
    "cache": False,
    "max_credits_allowed": 60,
    "request_timeout": 120,
    "proxy": "isp",
    "remote_proxy": BRIGHTDATA_PROXY_URL,
    "metadata": True,
    "block_ads": True,
    "block_analytics": True,
    "stealth": True,
}

# =============================================================================
# LinkedIn URL Extraction Presets
# Key differences from default:
#   - filter_output_main_only: False  → INCLUDE footer (default True strips it)
#   - return_format: html             → preserve JSON-LD in script tags
#   - readability: False              → no content stripping
#   - return_json_data: True          → capture SSR JSON-LD with social links
# =============================================================================

# Pass 1: fast smart scrape — catches most sites with server-rendered footer
LINKEDIN_EXTRACTION_PARAMS = {
    "return_format": "html",
    "readability": False,
    "request": "smart",
    "filter_output_main_only": False,  # MUST be False — default True strips footer
    "return_json_data": True,          # capture JSON-LD social links from script tags
    "cache": False,                    # Spider cache ignores readability/format params
    "max_credits_allowed": 20,
    "request_timeout": 60,
}

# Pass 2: Chrome + scroll — for JS-rendered footers (Webflow, React, etc.)
LINKEDIN_EXTRACTION_JS_PARAMS = {
    "return_format": "html",
    "readability": False,
    "request": "chrome",
    "render_js": True,
    "scroll": 5000,                    # scroll for 5s to trigger lazy-loaded footer
    "wait_for": {
        "idle_network0": {"secs": 5, "nanos": 0},
    },
    "filter_output_main_only": False,  # MUST be False — default True strips footer
    "return_json_data": True,
    "cache": False,
    "max_credits_allowed": 50,
    "request_timeout": 120,
    "proxy": "isp",
    "remote_proxy": BRIGHTDATA_PROXY_URL,
    "stealth": True,
}

# Regex for extracting LinkedIn company/showcase URLs from HTML
LINKEDIN_URL_PATTERN = r"https?://(?:www\.)?linkedin\.com/(?:company|showcase)/[a-zA-Z0-9_\-]+"

# =============================================================================
# Legacy aliases (backward compat)
# =============================================================================
DEFAULT_PARAMS = LEVEL_1_PARAMS
PREMIUM_PARAMS = LEVEL_3_PARAMS

# Crawl-specific defaults
CRAWL_DEFAULTS = {
    "limit": 10,
    "depth": 2,
}

SCREENSHOT_DEFAULTS = {
    "full_page": True,
    "format": "png",
    "quality": 90,
}


def get_headers():
    if not SPIDER_API_KEY:
        raise ValueError("SPIDER_API_KEY not found in environment variables")
    return {
        "Authorization": f"Bearer {SPIDER_API_KEY}",
        "Content-Type": "application/json"
    }


def merge_params(custom_params: dict = None, base: dict = None) -> dict:
    if base is None:
        base = LEVEL_1_PARAMS.copy()
    else:
        base = base.copy()
    if custom_params:
        base.update(custom_params)
    return base


# =============================================================================
# Post-processing utilities
# =============================================================================

import re

def strip_markdown_images(content: str) -> str:
    """Remove markdown image syntax ![alt](url) from content."""
    if not content:
        return content
    return re.sub(r'!\[[^\]]*\]\([^)]+\)', '', content)
