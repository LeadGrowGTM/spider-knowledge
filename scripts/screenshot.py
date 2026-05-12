"""
Spider Cloud Screenshot - Capture page as image.

Usage:
    python screenshot.py https://example.com -o page.png
    python screenshot.py https://example.com --format jpeg --quality 80 -o page.jpg
    python screenshot.py https://example.com --no-full-page -o viewport.png
"""

import argparse
import base64
import io
import sys
from pathlib import Path

import requests

# Fix Windows console encoding for Unicode characters
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from _config import ENDPOINTS, get_headers, merge_params, SCREENSHOT_DEFAULTS


def take_screenshot(
    url: str,
    full_page: bool = True,
    format: str = "png",
    quality: int = 90,
    clip: dict = None,
    timeout: int = 60,
) -> bytes:
    """
    Capture a screenshot of a page.

    Args:
        url: URL to screenshot
        full_page: Capture entire scrollable page
        format: Image format (png, jpeg, webp)
        quality: JPEG/WebP quality (0-100)
        clip: Crop region {x, y, width, height}
        timeout: Request timeout in seconds

    Returns:
        Image data as bytes
    """
    payload = merge_params({
        "url": url,
        "full_page": full_page,
    })

    # Add CDP params for format/quality
    cdp_params = {"format": format}
    if format in ["jpeg", "webp"]:
        cdp_params["quality"] = quality
    if clip:
        cdp_params["clip"] = clip

    payload["cdp_params"] = cdp_params

    response = requests.post(
        ENDPOINTS["screenshot"],
        headers=get_headers(),
        json=payload,
        timeout=timeout
    )
    response.raise_for_status()

    result = response.json()

    # Extract image data
    if isinstance(result, list) and len(result) > 0:
        image_data = result[0].get("content", "")
    else:
        image_data = result.get("content", "")

    # Decode base64 if needed
    if image_data.startswith("data:image"):
        # Remove data URL prefix
        image_data = image_data.split(",", 1)[1]

    return base64.b64decode(image_data)


def parse_clip(clip_str: str) -> dict:
    """Parse clip string 'x,y,width,height' to dict."""
    try:
        parts = [int(p.strip()) for p in clip_str.split(",")]
        if len(parts) != 4:
            raise ValueError("Clip must have 4 values")
        return {
            "x": parts[0],
            "y": parts[1],
            "width": parts[2],
            "height": parts[3],
        }
    except ValueError as e:
        raise ValueError(f"Invalid clip format: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Capture screenshot using Spider Cloud API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python screenshot.py https://example.com -o page.png
  python screenshot.py https://example.com --format jpeg --quality 80 -o page.jpg
  python screenshot.py https://example.com --no-full-page -o viewport.png
  python screenshot.py https://example.com --clip "0,0,800,600" -o cropped.png
        """
    )
    parser.add_argument(
        "url",
        help="URL to screenshot"
    )
    parser.add_argument(
        "--format", "-f",
        choices=["png", "jpeg", "webp"],
        default=SCREENSHOT_DEFAULTS["format"],
        help=f"Image format (default: {SCREENSHOT_DEFAULTS['format']})"
    )
    parser.add_argument(
        "--quality", "-q",
        type=int,
        default=SCREENSHOT_DEFAULTS["quality"],
        help=f"JPEG/WebP quality 0-100 (default: {SCREENSHOT_DEFAULTS['quality']})"
    )
    parser.add_argument(
        "--full-page",
        action="store_true",
        default=True,
        help="Capture entire scrollable page (default)"
    )
    parser.add_argument(
        "--no-full-page",
        action="store_true",
        help="Capture viewport only"
    )
    parser.add_argument(
        "--clip", "-c",
        help='Crop region as "x,y,width,height"'
    )
    parser.add_argument(
        "--timeout", "-t",
        type=int,
        default=60,
        help="Request timeout in seconds (default: 60)"
    )
    parser.add_argument(
        "--output", "-o",
        required=True,
        help="Output file path (required)"
    )

    args = parser.parse_args()

    # Parse clip if provided
    clip = None
    if args.clip:
        try:
            clip = parse_clip(args.clip)
        except ValueError as e:
            print(f"Error: {e}")
            sys.exit(1)

    full_page = not args.no_full_page

    print(f"Taking screenshot: {args.url}")
    print(f"Format: {args.format}, Full page: {full_page}")

    try:
        image_data = take_screenshot(
            url=args.url,
            full_page=full_page,
            format=args.format,
            quality=args.quality,
            clip=clip,
            timeout=args.timeout,
        )

        # Save to file
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(image_data)

        print(f"Saved to: {args.output} ({len(image_data)} bytes)")

    except requests.exceptions.HTTPError as e:
        print(f"API Error: {e}")
        print(f"Response: {e.response.text}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
