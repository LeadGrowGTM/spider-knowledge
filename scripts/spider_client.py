"""
Spider Cloud API Client (Python, async).

Ported from /home/del13s_ubuntu/MACH4_2/spider-llm-scraper/spider_api.py
with added batch support, retry logic, and rate limiting.
"""

import os
import json
import asyncio
import logging
from typing import Optional
from pathlib import Path

try:
    import aiohttp
except ImportError:
    print("ERROR: aiohttp required. Install with: pip install aiohttp")
    raise

try:
    from dotenv import load_dotenv
    # Try loading .env from multiple locations
    for env_path in [
        Path(__file__).parent / '.env',
        Path(__file__).parent.parent / '.env',
        Path.home() / 'MACH4_2' / 'gtme-skills' / '.env',
        Path.home() / '.env',
    ]:
        if env_path.exists():
            load_dotenv(env_path)
            break
except ImportError:
    pass

logger = logging.getLogger(__name__)

SPIDER_API_KEY = os.getenv("SPIDER_API_KEY")
SPIDER_API_ENDPOINT = "https://api.spider.cloud/v1/crawl"
SPIDER_REQUEST_TIMEOUT = 90  # seconds per page
MAX_RETRIES = 3
RETRY_BACKOFF = [1, 2, 4]  # seconds between retries


async def fetch_page(
    url: str,
    readability: bool = True,
    return_format: str = "markdown",
    use_proxy: bool = False,
    timeout: int = SPIDER_REQUEST_TIMEOUT,
) -> Optional[dict]:
    """
    Fetch a single page via Spider Cloud API.

    Args:
        url: URL to fetch
        readability: If True, strips nav/footer (Safari Reader mode).
                     Set False to keep full page content for signal detection.
        return_format: 'markdown' or 'raw' (HTML)
        use_proxy: Enable residential proxy (1.5x cost)
        timeout: Request timeout in seconds

    Returns:
        Dict with {url, content, json_data, metadata} or None if failed
    """
    if not SPIDER_API_KEY:
        raise ValueError("SPIDER_API_KEY not set. Add it to your .env file.")

    headers = {
        "Authorization": f"Bearer {SPIDER_API_KEY}",
        "Content-Type": "application/json",
    }

    params = {
        "url": url,
        "limit": 1,
        "return_format": return_format,
        "readability": readability,
        "return_json_data": True,
        "block_ads": True,
        "block_analytics": True,
        "block_stylesheets": True,
        "request": "chrome",
        "wait_for": {"delay": {"timeout": {"secs": 2, "nanos": 0}}},
        "metadata": True,
    }

    if use_proxy:
        params["proxy_enabled"] = True

    for attempt in range(MAX_RETRIES):
        try:
            client_timeout = aiohttp.ClientTimeout(total=timeout)
            async with aiohttp.ClientSession(timeout=client_timeout) as session:
                async with session.post(
                    SPIDER_API_ENDPOINT,
                    headers=headers,
                    json=params,
                ) as response:
                    response.raise_for_status()
                    text = await response.text()
                    data = json.loads(text)

                    if data and len(data) > 0:
                        page = data[0]
                        result = {
                            'url': page.get('url', url),
                            'content': page.get('content', ''),
                            'json_data': page.get('json_data'),
                            'metadata': page.get('metadata'),
                        }
                        return result
                    else:
                        logger.warning(f"No content returned for {url}")
                        return None

        except (aiohttp.ClientError, json.JSONDecodeError) as e:
            if attempt < MAX_RETRIES - 1:
                wait = RETRY_BACKOFF[attempt]
                logger.warning(f"Retry {attempt + 1}/{MAX_RETRIES} for {url} after {wait}s: {e}")
                await asyncio.sleep(wait)
            else:
                logger.error(f"Failed after {MAX_RETRIES} retries for {url}: {e}")
                return None
        except Exception as e:
            logger.error(f"Unexpected error for {url}: {e}")
            return None

    return None


async def fetch_pages_batch(
    urls: list[str],
    readability: bool = True,
    return_format: str = "markdown",
    concurrency: int = 5,
    delay: float = 0.2,
    use_proxy: bool = False,
    progress_callback=None,
) -> dict[str, Optional[dict]]:
    """
    Fetch multiple pages concurrently with rate limiting.

    Args:
        urls: List of URLs to fetch
        readability: Safari Reader mode (set False for full page with nav/footer)
        return_format: 'markdown' or 'raw'
        concurrency: Max concurrent requests
        delay: Seconds between requests (rate limiting)
        use_proxy: Enable residential proxy
        progress_callback: Called with (completed, total) after each page

    Returns:
        Dict mapping URL -> result dict (or None if failed)
    """
    semaphore = asyncio.Semaphore(concurrency)
    results: dict[str, Optional[dict]] = {}
    completed = 0
    total = len(urls)

    async def fetch_with_limit(url: str):
        nonlocal completed
        async with semaphore:
            result = await fetch_page(
                url,
                readability=readability,
                return_format=return_format,
                use_proxy=use_proxy,
            )
            results[url] = result
            completed += 1

            if progress_callback:
                progress_callback(completed, total)

            # Rate limiting
            await asyncio.sleep(delay)

    tasks = [fetch_with_limit(url) for url in urls]
    await asyncio.gather(*tasks)

    return results


def parse_spider_response(response) -> list:
    """
    Parse a Spider Cloud API streaming response.

    Spider Cloud returns chunked JSONL (one JSON record per line), NOT a
    standard JSON body. Calling .json() on the response is a latent bug
    that produces JSONDecodeError or 'Response ended prematurely' errors.

    Args:
        response: A requests.Response object (must be fetched without stream=True
                  for iter_lines() to work, or with stream=True — both are fine).

    Returns:
        List of parsed record dicts. Empty lines are skipped.
    """
    records = []
    for line in response.iter_lines():
        if not line:
            continue
        if isinstance(line, bytes):
            line = line.decode("utf-8")
        if not line.strip():
            continue
        records.append(json.loads(line))
    return records


def estimate_cost(num_urls: int, cost_per_page: float = 0.005) -> dict:
    """Estimate Spider API cost for a batch."""
    total = num_urls * cost_per_page
    return {
        'num_urls': num_urls,
        'cost_per_page': f"${cost_per_page:.4f}",
        'estimated_total': f"${total:.2f}",
        'estimated_credits': int(num_urls * cost_per_page * 10000),
    }
