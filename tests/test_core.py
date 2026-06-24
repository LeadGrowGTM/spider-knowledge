"""
Tests for spider-cli core logic.

These tests cover the pure (non-network) functions in _config.py and spider_client.py.
No API calls are made — all tests are offline.

Run with:
    cd scripts && python -m pytest ../tests/test_core.py -v
"""

import sys
import os
import json
from pathlib import Path
from unittest.mock import MagicMock, patch

# Add scripts/ to path so we can import _config and spider_client
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))


# =============================================================================
# _config.py tests
# =============================================================================

class TestMergeParams:
    """merge_params() should safely overlay custom params onto a base preset."""

    def test_custom_overrides_base(self):
        from _config import merge_params, LEVEL_1_PARAMS
        result = merge_params({"readability": False}, base=LEVEL_1_PARAMS)
        assert result["readability"] is False

    def test_base_keys_preserved_when_no_override(self):
        from _config import merge_params, LEVEL_1_PARAMS
        result = merge_params({"url": "https://example.com"}, base=LEVEL_1_PARAMS)
        assert result["return_format"] == "markdown"
        assert result["cache"] is True

    def test_defaults_to_level1_when_no_base(self):
        from _config import merge_params, LEVEL_1_PARAMS
        result = merge_params({"url": "https://example.com"})
        # Should have all Level 1 keys
        assert result["request"] == "smart"
        assert result["proxy"] == "residential"

    def test_returns_copy_not_mutating_base(self):
        from _config import merge_params, LEVEL_1_PARAMS
        original_cache = LEVEL_1_PARAMS["cache"]
        merge_params({"cache": False})
        # Original preset should not be mutated
        assert LEVEL_1_PARAMS["cache"] == original_cache

    def test_none_custom_params_returns_base_copy(self):
        from _config import merge_params, LEVEL_1_PARAMS
        result = merge_params(None, base=LEVEL_1_PARAMS)
        assert result == LEVEL_1_PARAMS
        assert result is not LEVEL_1_PARAMS  # must be a copy


class TestStripMarkdownImages:
    """strip_markdown_images() should remove ![alt](url) syntax."""

    def test_removes_inline_image(self):
        from _config import strip_markdown_images
        content = "Before ![logo](https://example.com/logo.png) after"
        result = strip_markdown_images(content)
        assert "![" not in result
        assert "before" in result.lower()
        assert "after" in result

    def test_removes_multiple_images(self):
        from _config import strip_markdown_images
        content = "![img1](url1) text ![img2](url2) end"
        result = strip_markdown_images(content)
        assert result.count("![") == 0

    def test_preserves_regular_links(self):
        from _config import strip_markdown_images
        content = "Click [here](https://example.com) for info"
        result = strip_markdown_images(content)
        assert "[here](https://example.com)" in result

    def test_handles_empty_string(self):
        from _config import strip_markdown_images
        assert strip_markdown_images("") == ""

    def test_handles_none(self):
        from _config import strip_markdown_images
        # The function returns content as-is when falsy
        assert strip_markdown_images(None) is None

    def test_preserves_text_only_content(self):
        from _config import strip_markdown_images
        content = "No images here. Just text."
        assert strip_markdown_images(content) == content


class TestGetHeaders:
    """get_headers() should return correct auth header structure."""

    def test_raises_when_no_api_key(self):
        import _config as cfg
        original = cfg.SPIDER_API_KEY
        cfg.SPIDER_API_KEY = None
        try:
            import pytest
            with pytest.raises(ValueError, match="SPIDER_API_KEY"):
                cfg.get_headers()
        finally:
            cfg.SPIDER_API_KEY = original

    def test_returns_bearer_token_format(self):
        import _config as cfg
        original = cfg.SPIDER_API_KEY
        cfg.SPIDER_API_KEY = "test-key-123"
        try:
            headers = cfg.get_headers()
            assert headers["Authorization"] == "Bearer test-key-123"
            assert headers["Content-Type"] == "application/json"
        finally:
            cfg.SPIDER_API_KEY = original


# =============================================================================
# spider_client.py tests
# =============================================================================

class TestEstimateCost:
    """estimate_cost() should return correct credit/USD estimates."""

    def test_basic_estimate(self):
        from spider_client import estimate_cost
        result = estimate_cost(100)
        assert result["num_urls"] == 100
        assert "estimated_total" in result
        assert "estimated_credits" in result

    def test_cost_per_page_default(self):
        from spider_client import estimate_cost
        result = estimate_cost(10)
        # Default cost_per_page=0.005, so 10 pages = $0.05
        assert result["estimated_total"] == "$0.05"

    def test_custom_cost_per_page(self):
        from spider_client import estimate_cost
        result = estimate_cost(100, cost_per_page=0.001)
        assert result["estimated_total"] == "$0.10"

    def test_credits_calculation(self):
        from spider_client import estimate_cost
        result = estimate_cost(10, cost_per_page=0.005)
        # 10 * 0.005 * 10000 = 500 credits
        assert result["estimated_credits"] == 500

    def test_zero_urls(self):
        from spider_client import estimate_cost
        result = estimate_cost(0)
        assert result["estimated_total"] == "$0.00"
        assert result["estimated_credits"] == 0


# =============================================================================
# Config presets integrity checks
# =============================================================================

class TestConfigPresets:
    """Config presets should have required fields and correct types."""

    def test_level1_has_required_keys(self):
        from _config import LEVEL_1_PARAMS
        required = {"return_format", "readability", "request", "cache"}
        assert required.issubset(LEVEL_1_PARAMS.keys())

    def test_level2_uses_chrome(self):
        from _config import LEVEL_2_PARAMS
        assert LEVEL_2_PARAMS["request"] == "chrome"
        assert LEVEL_2_PARAMS["render_js"] is True

    def test_level3_uses_isp_proxy(self):
        from _config import LEVEL_3_PARAMS
        assert LEVEL_3_PARAMS["proxy"] == "isp"
        assert "remote_proxy" in LEVEL_3_PARAMS

    def test_linkedin_params_disable_readability(self):
        """LinkedIn extraction MUST have readability=False to capture footer."""
        from _config import LINKEDIN_EXTRACTION_PARAMS, LINKEDIN_EXTRACTION_JS_PARAMS
        assert LINKEDIN_EXTRACTION_PARAMS["readability"] is False
        assert LINKEDIN_EXTRACTION_JS_PARAMS["readability"] is False

    def test_linkedin_params_disable_filter_output_main_only(self):
        """filter_output_main_only must be False for LinkedIn footer extraction."""
        from _config import LINKEDIN_EXTRACTION_PARAMS, LINKEDIN_EXTRACTION_JS_PARAMS
        assert LINKEDIN_EXTRACTION_PARAMS["filter_output_main_only"] is False
        assert LINKEDIN_EXTRACTION_JS_PARAMS["filter_output_main_only"] is False

    def test_linkedin_params_enable_return_json_data(self):
        """JSON-LD social links require return_json_data=True."""
        from _config import LINKEDIN_EXTRACTION_PARAMS
        assert LINKEDIN_EXTRACTION_PARAMS["return_json_data"] is True

    def test_level1_cache_enabled(self):
        from _config import LEVEL_1_PARAMS
        assert LEVEL_1_PARAMS["cache"] is True

    def test_level3_cache_disabled(self):
        """Unblocker tier must not use cache — stale cached blocks defeat the purpose."""
        from _config import LEVEL_3_PARAMS
        assert LEVEL_3_PARAMS["cache"] is False

    def test_endpoints_dict_has_all_required_keys(self):
        from _config import ENDPOINTS
        required = {"scrape", "crawl", "unblocker", "links", "screenshot", "transform", "search"}
        assert required.issubset(ENDPOINTS.keys())

    def test_all_endpoints_point_to_spider_cloud(self):
        from _config import ENDPOINTS
        for name, url in ENDPOINTS.items():
            assert "api.spider.cloud" in url, f"Endpoint '{name}' does not point to api.spider.cloud: {url}"


# =============================================================================
# Issue #19: parse_spider_response() — JSONL streaming abstraction
# =============================================================================

class TestParseSpiderResponse:
    """
    parse_spider_response(response) must be the single entry point for
    decoding Spider Cloud API responses.

    Spider Cloud returns chunked JSONL, not standard JSON. Calling .json()
    on the response object is a latent bug that surfaces as JSONDecodeError
    or 'Response ended prematurely' on streaming endpoints.

    The function must handle:
      1. A mock response whose .iter_lines() yields JSONL records.
      2. Multiple JSONL lines — returns a list of all parsed records.
      3. Empty lines in the stream are skipped (chunked transfer padding).
      4. A single-record JSONL response returns a list with one item.
    """

    def _make_response(self, lines: list) -> MagicMock:
        """Build a mock requests.Response that streams the given byte lines."""
        mock_resp = MagicMock()
        mock_resp.iter_lines.return_value = iter(lines)
        return mock_resp

    def test_parse_spider_response_exists(self):
        """parse_spider_response must be importable from spider_client."""
        from spider_client import parse_spider_response  # noqa: F401

    def test_single_jsonl_record_returns_list(self):
        """A single JSONL line must return a list with one dict."""
        from spider_client import parse_spider_response
        record = {"url": "https://example.com", "content": "hello"}
        resp = self._make_response([json.dumps(record).encode()])
        result = parse_spider_response(resp)
        assert isinstance(result, list)
        assert len(result) == 1
        assert result[0]["url"] == "https://example.com"

    def test_multiple_jsonl_records_returns_all(self):
        """Multiple JSONL lines (one record per line) must all be returned."""
        from spider_client import parse_spider_response
        records = [
            {"url": "https://a.com", "content": "page a"},
            {"url": "https://b.com", "content": "page b"},
        ]
        lines = [json.dumps(r).encode() for r in records]
        resp = self._make_response(lines)
        result = parse_spider_response(resp)
        assert len(result) == 2
        assert result[1]["url"] == "https://b.com"

    def test_empty_lines_are_skipped(self):
        """Empty / whitespace-only lines (chunked padding) must be ignored."""
        from spider_client import parse_spider_response
        record = {"url": "https://example.com", "content": "data"}
        lines = [b"", b"  ", json.dumps(record).encode(), b""]
        resp = self._make_response(lines)
        result = parse_spider_response(resp)
        assert len(result) == 1
        assert result[0]["content"] == "data"

    def test_does_not_call_response_json(self):
        """parse_spider_response must NOT call response.json() — that breaks on JSONL."""
        from spider_client import parse_spider_response
        record = {"url": "https://example.com", "content": "x"}
        resp = self._make_response([json.dumps(record).encode()])
        parse_spider_response(resp)
        resp.json.assert_not_called()

    def test_scrape_py_uses_parse_spider_response(self):
        """scrape.py scrape_url() must not call response.json() directly."""
        import ast
        src = (Path(__file__).parent.parent / "scripts" / "scrape.py").read_text()
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute):
                assert not (node.attr == "json" and isinstance(node.ctx, ast.Load) and
                            isinstance(node.value, ast.Name) and node.value.id == "response"), \
                    "scrape.py calls response.json() directly — use parse_spider_response() instead"

    def test_crawl_py_uses_parse_spider_response(self):
        """crawl.py crawl_site() must not call response.json() directly."""
        import ast
        src = (Path(__file__).parent.parent / "scripts" / "crawl.py").read_text()
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute):
                assert not (node.attr == "json" and isinstance(node.ctx, ast.Load) and
                            isinstance(node.value, ast.Name) and node.value.id == "response"), \
                    "crawl.py calls response.json() directly — use parse_spider_response() instead"

    def test_batch_py_uses_parse_spider_response(self):
        """batch.py scrape_single() must not call response.json() directly."""
        import ast
        src = (Path(__file__).parent.parent / "scripts" / "batch.py").read_text()
        tree = ast.parse(src)
        banned_receivers = {"response", "result"}
        for node in ast.walk(tree):
            if (isinstance(node, ast.Attribute) and
                    node.attr == "json" and
                    isinstance(node.ctx, ast.Load) and
                    isinstance(node.value, ast.Name) and
                    node.value.id in banned_receivers):
                raise AssertionError(
                    f"batch.py calls {node.value.id}.json() directly — use parse_spider_response() instead"
                )
