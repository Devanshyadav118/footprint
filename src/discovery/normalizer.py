"""Normalisation and validation utilities for usernames and Instagram URLs."""
from __future__ import annotations

import re
from typing import Tuple
from urllib.parse import urlparse

from src.discovery.models import ContentType


class NormalizationError(ValueError):
    """Base exception for normalization and validation errors."""


class InvalidUsernameError(NormalizationError):
    """Raised when an Instagram username fails validation."""


class InvalidInstagramUrlError(NormalizationError):
    """Raised when an Instagram post/reel URL fails validation."""


_RESERVED_PATH_PREFIXES = {
    "p", "reel", "reels", "tv", "explore", "stories", "accounts", "direct",
    "about", "developer", "legal", "terms", "privacy", "help", "static"
}

_ALLOWED_DOMAINS = {
    "instagram.com",
    "www.instagram.com",
    "m.instagram.com",
    "instagr.am",
}

_USERNAME_REGEX = re.compile(r"^[a-z0-9._]+$")
_POST_PATH_REGEX = re.compile(r"/(p|reel|reels|tv)/([A-Za-z0-9_-]{5,})", re.IGNORECASE)
_BARE_SHORTCODE_REGEX = re.compile(r"^[A-Za-z0-9_-]{5,}$")


def normalize_username(raw_input: str) -> str:
    """Normalizes and validates an Instagram username.

    Accepts:
    - Plain username: "alice", " alice "
    - Handle with prefix: "@alice", "@@alice"
    - Instagram profile URL: "https://www.instagram.com/alice/" or "instagram.com/alice?igsh=..."

    Returns:
        Clean, lowercase username string.

    Raises:
        InvalidUsernameError: If input is empty, contains invalid characters, or violates Instagram rules.
    """
    if not raw_input or not isinstance(raw_input, str):
        raise InvalidUsernameError("Username cannot be empty.")

    value = raw_input.strip()

    # Handle profile URLs
    if "://" in value or value.startswith(("instagram.com", "www.instagram.com")):
        if not value.startswith(("http://", "https://")):
            value = "https://" + value
        try:
            parsed = urlparse(value)
            host = parsed.netloc.lower()
            if host and host not in _ALLOWED_DOMAINS:
                raise InvalidUsernameError(f"URL domain '{host}' is not a recognized Instagram domain.")
            
            # Extract first non-empty path segment
            segments = [s for s in parsed.path.strip("/").split("/") if s]
            if not segments:
                raise InvalidUsernameError("Instagram URL does not specify a profile path.")
            
            first_seg = segments[0]
            if first_seg.lower() in _RESERVED_PATH_PREFIXES:
                raise InvalidUsernameError(
                    f"URL path '/{first_seg}/' appears to be a post or system page, not a user profile."
                )
            value = first_seg
        except Exception as e:
            if isinstance(e, InvalidUsernameError):
                raise
            raise InvalidUsernameError(f"Failed to parse profile URL: {e}") from e

    # Strip @ prefixes
    value = value.lstrip("@").strip()
    if not value:
        raise InvalidUsernameError("Username cannot be empty.")

    value = value.lower()

    # Instagram username rules:
    # 1. 1 to 30 characters
    if len(value) < 1 or len(value) > 30:
        raise InvalidUsernameError(f"Username length must be between 1 and 30 characters (got {len(value)}).")

    # 2. Only letters, numbers, periods, and underscores
    if not _USERNAME_REGEX.match(value):
        raise InvalidUsernameError("Username can only contain letters, numbers, periods, and underscores.")

    # 3. Cannot start or end with a period
    if value.startswith("."):
        raise InvalidUsernameError("Username cannot start with a period.")
    if value.endswith("."):
        raise InvalidUsernameError("Username cannot end with a period.")

    # 4. Cannot contain consecutive periods
    if ".." in value:
        raise InvalidUsernameError("Username cannot contain consecutive periods.")

    return value


def normalize_instagram_url(raw_url: str) -> Tuple[str, str, ContentType]:
    """Validates and normalizes an Instagram post or Reel URL.

    Accepts:
    - Full post URL: "https://www.instagram.com/p/C123abc/"
    - Full reel URL: "https://instagram.com/reel/C123abc?igsh=xyz"
    - IGTV URL: "https://instagram.com/tv/C123abc"
    - Relative path: "/p/C123abc/" or "reel/C123abc"
    - Bare shortcode: "C123abc"

    Returns:
        Tuple of (canonical_url, shortcode, ContentType).

    Raises:
        InvalidInstagramUrlError: If domain is unrelated, URL malformed, or shortcode missing.
    """
    if not raw_url or not isinstance(raw_url, str):
        raise InvalidInstagramUrlError("URL cannot be empty.")

    value = raw_url.strip()

    # Strip query parameters and fragment anchors
    clean_value = value.split("?", 1)[0].split("#", 1)[0]
    had_domain = False

    # Check for domain if present
    if "://" in clean_value or clean_value.startswith(("instagram.com", "www.instagram.com", "m.instagram.com")):
        had_domain = True
        if not clean_value.startswith(("http://", "https://")):
            url_to_parse = "https://" + clean_value
        else:
            url_to_parse = clean_value
        try:
            parsed = urlparse(url_to_parse)
            host = parsed.netloc.lower()
            if host and host not in _ALLOWED_DOMAINS:
                raise InvalidInstagramUrlError(f"Unrelated domain '{host}'. Expected instagram.com.")
            path = parsed.path
        except InvalidInstagramUrlError:
            raise
        except Exception as e:
            raise InvalidInstagramUrlError(f"Malformed URL: {e}") from e
    else:
        path = clean_value

    if not path.startswith("/"):
        path = "/" + path

    # Match post/reel path
    match = _POST_PATH_REGEX.search(path)
    if match:
        tag = match.group(1).lower()
        shortcode = match.group(2)
        if tag == "p":
            content_type = ContentType.POST
            canonical = f"https://www.instagram.com/p/{shortcode}/"
        elif tag in ("reel", "reels"):
            content_type = ContentType.REEL
            canonical = f"https://www.instagram.com/reel/{shortcode}/"
        elif tag == "tv":
            content_type = ContentType.TV
            canonical = f"https://www.instagram.com/tv/{shortcode}/"
        else:
            content_type = ContentType.UNKNOWN
            canonical = f"https://www.instagram.com/p/{shortcode}/"
        return canonical, shortcode, content_type

    # If it has a known non-post path prefix, reject it immediately
    first_seg = [s.lower() for s in path.strip("/").split("/") if s]
    if first_seg and first_seg[0] in _RESERVED_PATH_PREFIXES:
        raise InvalidInstagramUrlError(f"URL path '/{first_seg[0]}/' is not a post or reel.")

    # A bare shortcode fallback only applies if the input did not contain a full domain URL pointing to something else
    if not had_domain:
        candidate_code = path.strip("/").rsplit("/", 1)[-1]
        if _BARE_SHORTCODE_REGEX.match(candidate_code):
            content_type = ContentType.POST
            canonical = f"https://www.instagram.com/p/{candidate_code}/"
            return canonical, candidate_code, content_type

    raise InvalidInstagramUrlError(
        f"Could not extract Instagram shortcode from '{raw_url}'. "
        "Expected a valid /p/, /reel/, or /tv/ post URL or shortcode."
    )
