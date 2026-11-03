"""Unit tests for Footprint Discovery normalizer and validation."""
import pytest

from src.discovery.models import ContentType
from src.discovery.normalizer import (
    InvalidInstagramUrlError,
    InvalidUsernameError,
    normalize_instagram_url,
    normalize_username,
)


class TestUsernameNormalizer:
    def test_clean_username_passthrough(self):
        assert normalize_username("johndoe") == "johndoe"
        assert normalize_username("john_doe_99") == "john_doe_99"
        assert normalize_username("john.doe") == "john.doe"

    def test_strips_whitespace_and_casefolds(self):
        assert normalize_username("  JohnDoe  ") == "johndoe"
        assert normalize_username("ALICE_SMITH") == "alice_smith"

    def test_strips_at_prefix(self):
        assert normalize_username("@johndoe") == "johndoe"
        assert normalize_username("@@johndoe") == "johndoe"
        assert normalize_username("  @alice.bob  ") == "alice.bob"

    def test_extracts_from_profile_url(self):
        assert normalize_username("https://www.instagram.com/johndoe/") == "johndoe"
        assert normalize_username("http://instagram.com/johndoe?igsh=12345#profile") == "johndoe"
        assert normalize_username("instagram.com/alice_in_wonderland") == "alice_in_wonderland"

    def test_rejects_empty_or_whitespace(self):
        with pytest.raises(InvalidUsernameError, match="cannot be empty"):
            normalize_username("")
        with pytest.raises(InvalidUsernameError, match="cannot be empty"):
            normalize_username("   ")
        with pytest.raises(InvalidUsernameError, match="cannot be empty"):
            normalize_username("@")

    def test_rejects_reserved_post_or_system_paths(self):
        with pytest.raises(InvalidUsernameError, match="post or system page"):
            normalize_username("https://www.instagram.com/p/C123abc/")
        with pytest.raises(InvalidUsernameError, match="post or system page"):
            normalize_username("https://www.instagram.com/reel/C123abc/")
        with pytest.raises(InvalidUsernameError, match="post or system page"):
            normalize_username("https://www.instagram.com/explore/")

    def test_rejects_unrelated_domains_in_profile_url(self):
        with pytest.raises(InvalidUsernameError, match="not a recognized Instagram domain"):
            normalize_username("https://twitter.com/johndoe")
        with pytest.raises(InvalidUsernameError, match="not a recognized Instagram domain"):
            normalize_username("https://facebook.com/johndoe")

    def test_rejects_invalid_length(self):
        with pytest.raises(InvalidUsernameError, match="between 1 and 30 characters"):
            normalize_username("a" * 31)

    def test_rejects_disallowed_characters(self):
        with pytest.raises(InvalidUsernameError, match="letters, numbers, periods, and underscores"):
            normalize_username("john!doe")
        with pytest.raises(InvalidUsernameError, match="letters, numbers, periods, and underscores"):
            normalize_username("john doe")
        with pytest.raises(InvalidUsernameError, match="letters, numbers, periods, and underscores"):
            normalize_username("john$")

    def test_rejects_period_rule_violations(self):
        with pytest.raises(InvalidUsernameError, match="cannot start with a period"):
            normalize_username(".johndoe")
        with pytest.raises(InvalidUsernameError, match="cannot end with a period"):
            normalize_username("johndoe.")
        with pytest.raises(InvalidUsernameError, match="cannot contain consecutive periods"):
            normalize_username("john..doe")


class TestInstagramUrlNormalizer:
    def test_post_url(self):
        url, code, ctype = normalize_instagram_url("https://www.instagram.com/p/C123abc/")
        assert url == "https://www.instagram.com/p/C123abc/"
        assert code == "C123abc"
        assert ctype == ContentType.POST

    def test_reel_url_with_query_params(self):
        url, code, ctype = normalize_instagram_url("https://instagram.com/reel/C_xyz123/?igsh=abcde#comments")
        assert url == "https://www.instagram.com/reel/C_xyz123/"
        assert code == "C_xyz123"
        assert ctype == ContentType.REEL

    def test_tv_url(self):
        url, code, ctype = normalize_instagram_url("https://instagram.com/tv/B99abc_12/")
        assert url == "https://www.instagram.com/tv/B99abc_12/"
        assert code == "B99abc_12"
        assert ctype == ContentType.TV

    def test_relative_paths(self):
        url, code, ctype = normalize_instagram_url("/p/C123abc/")
        assert url == "https://www.instagram.com/p/C123abc/"
        assert code == "C123abc"
        assert ctype == ContentType.POST

        url, code, ctype = normalize_instagram_url("reel/R123abc")
        assert url == "https://www.instagram.com/reel/R123abc/"
        assert code == "R123abc"
        assert ctype == ContentType.REEL

    def test_bare_shortcode(self):
        url, code, ctype = normalize_instagram_url("C123abc456")
        assert url == "https://www.instagram.com/p/C123abc456/"
        assert code == "C123abc456"
        assert ctype == ContentType.POST

    def test_rejects_unrelated_domain(self):
        with pytest.raises(InvalidInstagramUrlError, match="Unrelated domain"):
            normalize_instagram_url("https://youtube.com/watch?v=12345")
        with pytest.raises(InvalidInstagramUrlError, match="Unrelated domain"):
            normalize_instagram_url("https://malicious.org/p/C123abc/")

    def test_rejects_unparseable_string(self):
        with pytest.raises(InvalidInstagramUrlError, match="is not a post or reel"):
            normalize_instagram_url("https://www.instagram.com/about/us/")
        with pytest.raises(InvalidInstagramUrlError, match="Could not extract Instagram shortcode"):
            normalize_instagram_url("xyz/123")
        with pytest.raises(InvalidInstagramUrlError, match="URL cannot be empty"):
            normalize_instagram_url("")
