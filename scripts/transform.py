"""
Spider Cloud Transform - Convert HTML to other formats.

Usage:
    python transform.py https://example.com --to markdown
    python transform.py https://example.com --to text
    python transform.py https://example.com --prompt "Extract all prices"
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

from _config import ENDPOINTS, get_headers, merge_params


def transform_content(
    url: str,
    to_format: str = "markdown",
    prompt: str = None,
    timeout: int = 60,
) -> str:
    """
    Transform content from a URL to another format.

    Args:
        url: URL to transform
        to_format: Target format (markdown, text, json)
        prompt: AI extraction prompt (optional)
        timeout: Request timeout in seconds

    Returns:
        Transformed content
    """
    payload = merge_params({
        "url": url,
        "return_format": to_format,
    })

    if prompt:
        payload["custom_prompt"] = prompt

    response = requests.post(
        ENDPOINTS["transform"],
        headers=get_headers(),
        json=payload,
        timeout=timeout
    )
    response.raise_for_status()

    result = response.json()

    # Extract content from response
    if isinstance(result, list) and len(result) > 0:
        return result[0].get("content", "")
    elif isinstance(result, dict):
        return result.get("content", result.get("result", ""))

    return str(result)


def main():
    parser = argparse.ArgumentParser(
        description="Transform content using Spider Cloud API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python transform.py https://example.com --to markdown
  python transform.py https://example.com --to text
  python transform.py https://example.com --prompt "Extract all product names and prices"
  python transform.py https://example.com --to markdown -o output.md
        """
    )
    parser.add_argument(
        "url",
        help="URL to transform"
    )
    parser.add_argument(
        "--to", "-t",
        choices=["markdown", "text", "json"],
        default="markdown",
        help="Output format (default: markdown)"
    )
    parser.add_argument(
        "--prompt", "-p",
        help="AI extraction prompt for structured extraction"
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=60,
        help="Request timeout in seconds (default: 60)"
    )
    parser.add_argument(
        "--output", "-o",
        help="Save output to file"
    )

    args = parser.parse_args()

    print(f"Transforming: {args.url}")
    print(f"Target format: {args.to}")
    if args.prompt:
        print(f"Prompt: {args.prompt}")

    try:
        content = transform_content(
            url=args.url,
            to_format=args.to,
            prompt=args.prompt,
            timeout=args.timeout,
        )

        if args.output:
            Path(args.output).write_text(content, encoding="utf-8")
            print(f"Saved to: {args.output}")
        else:
            print("\n" + "=" * 50)
            print(content)

    except requests.exceptions.HTTPError as e:
        print(f"API Error: {e}")
        print(f"Response: {e.response.text}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
