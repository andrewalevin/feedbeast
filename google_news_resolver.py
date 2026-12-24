
from __future__ import annotations

import asyncio
import logging
from urllib.parse import urlparse

from googlenewsdecoder import gnewsdecoder


LOG = logging.getLogger(__name__)


def resolve_google_news_url(
    url: str,
    timeout: float = 15.0,
    interval: float | None = None,
    proxy: str | None = None,
) -> str:
    """
    Resolve a Google News URL to its original publisher URL.

    Returns the original URL on success.
    Returns the input URL if decoding fails.
    """

    if not isinstance(url, str) or not url.strip():
        return url

    url = url.strip()

    parsed = urlparse(url)

    if parsed.hostname not in {
        "news.google.com",
        "www.news.google.com",
    }:
        return url

    if not any(
        path in parsed.path
        for path in ("/articles/", "/rss/articles/", "/read/")
    ):
        return url

    try:
        result = gnewsdecoder(
            url,
            interval=interval,
            proxy=proxy,
            timeout=timeout,
        )

        if not isinstance(result, dict):
            LOG.warning("Google News decoder returned unexpected result")
            return url

        if not result.get("success"):
            LOG.warning(
                "Google News URL decoding failed: %s",
                result.get("message", "Unknown error"),
            )
            return url

        decoded_url = result.get("decoded_url")

        if not isinstance(decoded_url, str) or not decoded_url:
            LOG.warning("Google News decoder returned an empty URL")
            return url

        decoded = urlparse(decoded_url)

        if decoded.scheme not in {"http", "https"} or not decoded.hostname:
            LOG.warning("Google News decoder returned an invalid URL")
            return url

        if decoded.hostname.endswith("google.com"):
            LOG.warning("Google News decoder returned another Google URL")
            return url

        return decoded_url

    except Exception:
        LOG.exception("Failed to resolve Google News URL")
        return url


async def resolve_google_news_url_async(
    url: str,
    timeout: float = 15.0,
    interval: float | None = None,
    proxy: str | None = None,
) -> str:
    """Async wrapper that does not block the event loop."""

    return await asyncio.to_thread(
        resolve_google_news_url,
        url,
        timeout,
        interval,
        proxy,
    )
