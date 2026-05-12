"""
Spider Cloud Links - Extract all URLs from a page.

Usage:
    python links.py https://example.com
    python links.py https://example.com --internal-only
    python links.py https://example.com --pattern "/blog/*"
    python links.py https://example.com -o links.json
"""

import argparse
import io
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import requests

# Fix Windows console encoding for Unicode characters
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from _config import ENDPOINTS, get_headers, merge_params


def extract_links(
    url: str,
    timeout: int = 60,
) -> list:
    """
    Extract all URLs from a page.

    Args:
        url: URL to extract links from
        timeout: Request timeout in seconds

    Returns:
        List of URLs found on the page
    """
    payload = merge_params({
        "url": url,
        "return_page_links": True,
    })

    response = requests.post(
        ENDPOINTS["links"],
        headers=get_headers(),
        json=payload,
        timeout=timeout
    )
    response.raise_for_status()

    result = response.json()

    # Extract links from response
    if isinstance(result, list) and len(result) > 0:
        return result[0].get("links", [])
    elif isinstance(result, dict):
        return result.get("links", [])

    return []


def filter_links(
    links: list,
    base_url: str,
    internal_only: bool = False,
    external_only: bool = False,
    pattern: str = None,
) -> list:
    """Filter links based on criteria."""
    base_domain = urlparse(base_url).netloc

    filtered = []
    for link in links:
        link_domain = urlparse(link).netloc

        # Internal/external filtering
        is_internal = link_domain == base_domain or link_domain == ""
        if internal_only and not is_internal:
            continue
        if external_only and is_internal:
            continue

        # Pattern filtering
        if pattern:
            if not re.search(pattern, link):
                continue

        filtered.append(link)

    return filtered


def main():
    parser = argparse.ArgumentParser(
        description="Extract links from a URL using Spider Cloud API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python links.py https://example.com
  python links.py https://example.com --internal-only
  python links.py https://example.com --pattern "/blog/*"
  python links.py https://example.com -o links.json
        """
    )
    parser.add_argument(
        "url",
        help="URL to extract links from"
    )
    parser.add_argument(
        "--internal-only", "-i",
        action="store_true",
        help="Only return same-domain links"
    )
    parser.add_argument(
        "--external-only", "-e",
        action="store_true",
        help="Only return external links"
    )
    parser.add_argument(
        "--pattern", "-p",
        help="Regex pattern to filter URLs"
    )
    parser.add_argument(
        "--timeout", "-t",
        type=int,
        default=60,
        help="Request timeout in seconds (default: 60)"
    )
    parser.add_argument(
        "--output", "-o",
        help="Save links to file (JSON format)"
    )

    args = parser.parse_args()

    if args.internal_only and args.external_only:
        print("Error: Cannot specify both --internal-only and --external-only")
        sys.exit(1)

    print(f"Extracting links from: {args.url}")

    try:
        links = extract_links(
            url=args.url,
            timeout=args.timeout,
        )

        # Apply filters
        links = filter_links(
            links=links,
            base_url=args.url,
            internal_only=args.internal_only,
            external_only=args.external_only,
            pattern=args.pattern,
        )

        print(f"Found {len(links)} links")

        if args.output:
            Path(args.output).write_text(
                json.dumps(links, indent=2),
                encoding="utf-8"
            )
            print(f"Saved to: {args.output}")
        else:
            for i, link in enumerate(links, 1):
                print(f"  {i}. {link}")

    except requests.exceptions.HTTPError as e:
        print(f"API Error: {e}")
        print(f"Response: {e.response.text}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
