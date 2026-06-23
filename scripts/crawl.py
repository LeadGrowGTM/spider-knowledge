"""
Spider Cloud Crawler - Multi-page site extraction.

Usage:
    python crawl.py https://example.com --limit 20
    python crawl.py https://example.com --depth 3 --sitemap
    python crawl.py https://docs.example.com --whitelist "/api/*"
    python crawl.py https://example.com -o ./output/
"""

import argparse
import io
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

import requests

# Fix Windows console encoding for Unicode characters
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from _config import ENDPOINTS, get_headers, merge_params, CRAWL_DEFAULTS
from spider_client import parse_spider_response


def crawl_site(
    url: str,
    limit: int = 10,
    depth: int = 2,
    sitemap: bool = False,
    whitelist: list = None,
    blacklist: list = None,
    delay: int = 0,
    budget: dict = None,
    return_format: str = "markdown",
    readability: bool = True,
    timeout: int = 180,
) -> list:
    """
    Crawl a website and return multiple pages.

    Args:
        url: Starting URL to crawl
        limit: Maximum pages to crawl (0 = unlimited)
        depth: Maximum crawl depth (default: 2)
        sitemap: Include sitemap URLs
        whitelist: Regex paths to include
        blacklist: Regex paths to exclude
        delay: Delay between requests in ms
        budget: Per-path page limits
        return_format: 'markdown', 'text', 'raw'
        readability: Apply readability extraction
        timeout: Request timeout in seconds

    Returns:
        List of page results
    """
    payload = merge_params({
        "url": url,
        "limit": limit,
        "depth": depth,
        "return_format": return_format,
        "readability": readability,
    })

    if sitemap:
        payload["sitemap"] = True
    if whitelist:
        payload["whitelist"] = whitelist
    if blacklist:
        payload["blacklist"] = blacklist
    if delay > 0:
        payload["delay"] = delay
    if budget:
        payload["budget"] = budget

    response = requests.post(
        ENDPOINTS["crawl"],
        headers=get_headers(),
        json=payload,
        timeout=timeout,
        stream=True,
    )
    response.raise_for_status()

    return parse_spider_response(response)


def url_to_filename(url: str) -> str:
    """Convert URL to safe filename."""
    parsed = urlparse(url)
    path = parsed.path.strip("/").replace("/", "_") or "index"
    return f"{path}.md"


def main():
    parser = argparse.ArgumentParser(
        description="Crawl a website using Spider Cloud API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python crawl.py https://example.com
  python crawl.py https://docs.example.com --limit 50 --depth 3
  python crawl.py https://example.com --sitemap --whitelist "/blog/*"
  python crawl.py https://example.com -o ./output/
        """
    )
    parser.add_argument(
        "url",
        help="Starting URL to crawl"
    )
    parser.add_argument(
        "--limit", "-l",
        type=int,
        default=CRAWL_DEFAULTS["limit"],
        help=f"Maximum pages to crawl (default: {CRAWL_DEFAULTS['limit']}, 0 = unlimited)"
    )
    parser.add_argument(
        "--depth", "-d",
        type=int,
        default=CRAWL_DEFAULTS["depth"],
        help=f"Maximum crawl depth (default: {CRAWL_DEFAULTS['depth']})"
    )
    parser.add_argument(
        "--sitemap",
        action="store_true",
        help="Include sitemap URLs in crawl"
    )
    parser.add_argument(
        "--whitelist", "-w",
        action="append",
        help="Regex paths to include (can specify multiple)"
    )
    parser.add_argument(
        "--blacklist", "-b",
        action="append",
        help="Regex paths to exclude (can specify multiple)"
    )
    parser.add_argument(
        "--delay",
        type=int,
        default=0,
        help="Delay between requests in milliseconds"
    )
    parser.add_argument(
        "--budget",
        type=str,
        help='Per-path page limits as JSON (e.g., \'{"*": 5, "/api/*": 10}\')'
    )
    parser.add_argument(
        "--format", "-f",
        choices=["markdown", "text", "raw"],
        default="markdown",
        help="Output format (default: markdown)"
    )
    parser.add_argument(
        "--no-readability",
        action="store_true",
        help="Disable readability extraction"
    )
    parser.add_argument(
        "--timeout", "-t",
        type=int,
        default=180,
        help="Request timeout in seconds (default: 180)"
    )
    parser.add_argument(
        "--output", "-o",
        help="Output directory for crawled pages"
    )
    parser.add_argument(
        "--json", "-j",
        action="store_true",
        help="Output raw JSON response"
    )

    args = parser.parse_args()

    # Parse budget if provided
    budget = None
    if args.budget:
        try:
            budget = json.loads(args.budget)
        except json.JSONDecodeError:
            print(f"Error: Invalid JSON for --budget: {args.budget}")
            sys.exit(1)

    print(f"Crawling: {args.url}")
    print(f"Limit: {args.limit} pages, Depth: {args.depth}")

    try:
        results = crawl_site(
            url=args.url,
            limit=args.limit,
            depth=args.depth,
            sitemap=args.sitemap,
            whitelist=args.whitelist,
            blacklist=args.blacklist,
            delay=args.delay,
            budget=budget,
            return_format=args.format,
            readability=not args.no_readability,
            timeout=args.timeout,
        )

        print(f"Crawled {len(results)} pages")

        if args.json:
            print(json.dumps(results, indent=2))
        elif args.output:
            output_dir = Path(args.output)
            output_dir.mkdir(parents=True, exist_ok=True)

            for page in results:
                page_url = page.get("url", "unknown")
                content = page.get("content", "")
                filename = url_to_filename(page_url)
                filepath = output_dir / filename

                # Add URL as header
                full_content = f"# {page_url}\n\n{content}"
                filepath.write_text(full_content, encoding="utf-8")
                print(f"  Saved: {filename}")

            print(f"\nAll pages saved to: {output_dir}")
        else:
            # Print summary
            for page in results:
                page_url = page.get("url", "unknown")
                content = page.get("content", "")
                preview = content[:200] + "..." if len(content) > 200 else content
                print(f"\n{'=' * 50}")
                print(f"URL: {page_url}")
                print(f"Preview: {preview}")

        # Show total cost
        total_cost = sum(
            page.get("costs", {}).get("total_cost", 0)
            for page in results
        )
        if total_cost > 0:
            print(f"\n[Total cost: {total_cost:.5f} credits]")

    except requests.exceptions.HTTPError as e:
        print(f"API Error: {e}")
        print(f"Response: {e.response.text}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
