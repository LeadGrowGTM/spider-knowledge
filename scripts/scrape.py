"""
Spider Cloud Scraper - Single page content extraction.

Usage:
    python scrape.py https://example.com
    python scrape.py https://example.com --selector "article"
    python scrape.py https://example.com --no-readability --format text
    python scrape.py https://example.com -o output.md --json
"""

import argparse
import io
import json
import sys
from pathlib import Path

import requests

# Fix Windows console encoding for Unicode characters
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from _config import ENDPOINTS, get_headers, merge_params, DEFAULT_PARAMS
from spider_client import parse_spider_response


def scrape_url(
    url: str,
    return_format: str = "markdown",
    readability: bool = True,
    root_selector: str = None,
    exclude_selector: str = None,
    cache: bool = True,
    metadata: bool = True,
    timeout: int = 60,
) -> dict:
    """
    Scrape a single URL and return content.

    Args:
        url: URL to scrape
        return_format: 'markdown', 'text', 'raw'
        readability: Apply readability extraction
        root_selector: CSS selector for main content
        exclude_selector: CSS selector to exclude
        cache: Use HTTP caching
        metadata: Include title/description
        timeout: Request timeout in seconds

    Returns:
        API response with content
    """
    payload = merge_params({
        "url": url,
        "return_format": return_format,
        "readability": readability,
        "cache": cache,
        "metadata": metadata,
    })

    if root_selector:
        payload["root_selector"] = root_selector
    if exclude_selector:
        payload["exclude_selector"] = exclude_selector

    response = requests.post(
        ENDPOINTS["scrape"],
        headers=get_headers(),
        json=payload,
        timeout=timeout,
        stream=True,
    )
    response.raise_for_status()

    return parse_spider_response(response)


def main():
    parser = argparse.ArgumentParser(
        description="Scrape a URL using Spider Cloud API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scrape.py https://example.com
  python scrape.py https://example.com --selector "article"
  python scrape.py https://example.com --format text --no-readability
  python scrape.py https://example.com -o result.md
        """
    )
    parser.add_argument(
        "url",
        help="URL to scrape"
    )
    parser.add_argument(
        "--format", "-f",
        choices=["markdown", "text", "raw"],
        default="markdown",
        help="Output format (default: markdown)"
    )
    parser.add_argument(
        "--selector", "-s",
        help="CSS selector for root content extraction"
    )
    parser.add_argument(
        "--exclude", "-e",
        help="CSS selector to exclude from content"
    )
    parser.add_argument(
        "--no-readability",
        action="store_true",
        help="Disable readability extraction"
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Bypass cache (fresh request)"
    )
    parser.add_argument(
        "--no-metadata",
        action="store_true",
        help="Exclude title/description metadata"
    )
    parser.add_argument(
        "--timeout", "-t",
        type=int,
        default=60,
        help="Request timeout in seconds (default: 60)"
    )
    parser.add_argument(
        "--output", "-o",
        help="Save output to file"
    )
    parser.add_argument(
        "--json", "-j",
        action="store_true",
        help="Output raw JSON response"
    )

    args = parser.parse_args()

    print(f"Scraping: {args.url}")

    try:
        result = scrape_url(
            url=args.url,
            return_format=args.format,
            readability=not args.no_readability,
            root_selector=args.selector,
            exclude_selector=args.exclude,
            cache=not args.no_cache,
            metadata=not args.no_metadata,
            timeout=args.timeout,
        )

        if args.json:
            output = json.dumps(result, indent=2)
        else:
            # Extract content from response
            if isinstance(result, list) and len(result) > 0:
                page = result[0]
                content = page.get("content", "")
                # Add metadata header if available
                if not args.no_metadata:
                    title = page.get("metadata", {}).get("title", "")
                    if title:
                        content = f"# {title}\n\n{content}"
            else:
                content = result.get("content", str(result))
            output = content

        if args.output:
            Path(args.output).write_text(output, encoding="utf-8")
            print(f"Saved to: {args.output}")
        else:
            print("\n" + "=" * 50)
            print(output)

        # Show cost info
        if isinstance(result, list) and len(result) > 0:
            costs = result[0].get("costs", {})
            if costs:
                total = costs.get("total_cost", 0)
                print(f"\n[Cost: {total:.5f} credits]")

    except requests.exceptions.HTTPError as e:
        print(f"API Error: {e}")
        print(f"Response: {e.response.text}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
