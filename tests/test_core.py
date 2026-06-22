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
