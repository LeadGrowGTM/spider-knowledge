"""
Spider Cloud Batch - Process multiple URLs at scale.

Usage:
    python batch.py urls.txt -o ./results/
    python batch.py --urls "url1,url2,url3" --parallel 5
    python batch.py urls.csv --column url --estimate-only
"""

import argparse
import csv
import io
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlparse

import requests

# Fix Windows console encoding for Unicode characters
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from _config import ENDPOINTS, get_headers, merge_params, DEFAULT_PARAMS
from spider_client import parse_spider_response


def scrape_single(url: str, timeout: int = 60) -> dict:
    """Scrape a single URL and return result."""
    payload = merge_params({"url": url})

    try:
        response = requests.post(
            ENDPOINTS["scrape"],
            headers=get_headers(),
            json=payload,
            timeout=timeout,
            stream=True,
        )
        response.raise_for_status()
        result = parse_spider_response(response)

        if result:
            return {
                "url": url,
                "success": True,
                "content": result[0].get("content", ""),
                "metadata": result[0].get("metadata", {}),
                "costs": result[0].get("costs", {}),
            }
        return {
            "url": url,
            "success": True,
            "content": "",
            "costs": {},
        }

    except Exception as e:
        return {
            "url": url,
            "success": False,
            "error": str(e),
        }


def url_to_filename(url: str) -> str:
    """Convert URL to safe filename."""
    parsed = urlparse(url)
    domain = parsed.netloc.replace(".", "_")
    path = parsed.path.strip("/").replace("/", "_") or "index"
    return f"{domain}_{path}.md"


def load_urls(source: str, column: str = None) -> list:
    """Load URLs from file or comma-separated string."""
    urls = []

    if "," in source and not Path(source).exists():
        # Comma-separated URLs
        urls = [u.strip() for u in source.split(",") if u.strip()]
    else:
        path = Path(source)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {source}")

        if path.suffix == ".csv":
            # CSV file
            with open(path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                col = column or "url"
                for row in reader:
                    if col in row and row[col]:
                        urls.append(row[col].strip())
        elif path.suffix == ".json":
            # JSON file
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                urls = [u if isinstance(u, str) else u.get("url", "") for u in data]
            elif isinstance(data, dict) and "urls" in data:
                urls = data["urls"]
        else:
            # Plain text file (one URL per line)
            urls = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    return urls


def estimate_cost(num_urls: int) -> dict:
    """Estimate cost for batch operation."""
    credits_per_url = 50  # Assuming max_credits_allowed
    total_credits = num_urls * credits_per_url
    cost_usd = total_credits / 10000

    return {
        "urls": num_urls,
        "estimated_credits": total_credits,
        "estimated_cost_usd": cost_usd,
        "cost_per_url": credits_per_url / 10000,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Batch process URLs using Spider Cloud API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python batch.py urls.txt -o ./results/
  python batch.py --urls "https://a.com,https://b.com" -o ./results/
  python batch.py urls.csv --column website_url -o ./results/
  python batch.py urls.txt --estimate-only
  python batch.py urls.txt -o ./results/ --parallel 10 --progress
        """
    )
    parser.add_argument(
        "source",
        nargs="?",
        help="File with URLs (txt, csv, json) or use --urls for inline"
    )
    parser.add_argument(
        "--urls", "-u",
        help="Comma-separated URLs (alternative to file)"
    )
    parser.add_argument(
        "--column", "-c",
        help="Column name for CSV files (default: url)"
    )
    parser.add_argument(
        "--parallel", "-p",
        type=int,
        default=5,
        help="Concurrent requests (default: 5, max: 10)"
    )
    parser.add_argument(
        "--output", "-o",
        help="Output directory for results"
    )
    parser.add_argument(
        "--format", "-f",
        choices=["markdown", "json"],
        default="markdown",
        help="Output format per file (default: markdown)"
    )
    parser.add_argument(
        "--estimate-only", "-e",
        action="store_true",
        help="Show cost estimate without executing"
    )
    parser.add_argument(
        "--progress",
        action="store_true",
        help="Show progress during execution"
    )
    parser.add_argument(
        "--timeout", "-t",
        type=int,
        default=60,
        help="Timeout per URL in seconds (default: 60)"
    )

    args = parser.parse_args()

    # Determine URL source
    if args.urls:
        source = args.urls
    elif args.source:
        source = args.source
    else:
        print("Error: Provide either a file or --urls")
        sys.exit(1)

    # Load URLs
    try:
        urls = load_urls(source, args.column)
    except Exception as e:
        print(f"Error loading URLs: {e}")
        sys.exit(1)

    if not urls:
        print("No URLs found")
        sys.exit(1)

    print(f"Found {len(urls)} URLs")

    # Estimate only mode
    if args.estimate_only:
        estimate = estimate_cost(len(urls))
        print("\nCost Estimate:")
        print(f"  URLs: {estimate['urls']}")
        print(f"  Estimated credits: {estimate['estimated_credits']}")
        print(f"  Estimated cost: ${estimate['estimated_cost_usd']:.4f}")
        print(f"  Cost per URL: ${estimate['cost_per_url']:.5f}")
        return

    # Require output directory for actual execution
    if not args.output:
        print("Error: --output is required for batch processing")
        sys.exit(1)

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Limit parallelism
    parallel = min(args.parallel, 10)

    print(f"Processing with {parallel} parallel requests...")

    results = []
    success_count = 0
    error_count = 0
    total_cost = 0

    start_time = time.time()

    with ThreadPoolExecutor(max_workers=parallel) as executor:
        futures = {
            executor.submit(scrape_single, url, args.timeout): url
            for url in urls
        }

        for i, future in enumerate(as_completed(futures), 1):
            result = future.result()
            results.append(result)

            if result["success"]:
                success_count += 1
                total_cost += result.get("costs", {}).get("total_cost", 0)

                # Save content
                filename = url_to_filename(result["url"])
                filepath = output_dir / filename

                if args.format == "json":
                    filepath = filepath.with_suffix(".json")
                    filepath.write_text(json.dumps(result, indent=2), encoding="utf-8")
                else:
                    content = result.get("content", "")
                    title = result.get("metadata", {}).get("title", result["url"])
                    full_content = f"# {title}\n\nSource: {result['url']}\n\n{content}"
                    filepath.write_text(full_content, encoding="utf-8")

                if args.progress:
                    print(f"  [{i}/{len(urls)}] OK: {result['url'][:50]}...")
            else:
                error_count += 1
                if args.progress:
                    print(f"  [{i}/{len(urls)}] FAIL: {result['url'][:50]}... - {result['error']}")

    elapsed = time.time() - start_time

    # Summary
    print(f"\n{'=' * 50}")
    print("Batch Complete")
    print(f"  Success: {success_count}/{len(urls)}")
    print(f"  Errors: {error_count}")
    print(f"  Time: {elapsed:.1f}s")
    print(f"  Total cost: {total_cost:.5f} credits (${total_cost/10000:.5f})")
    print(f"  Output: {output_dir}")

    # Save summary
    summary_path = output_dir / "_batch_summary.json"
    summary = {
        "total_urls": len(urls),
        "success": success_count,
        "errors": error_count,
        "elapsed_seconds": elapsed,
        "total_cost": total_cost,
        "results": results,
    }
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
