
from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed, wait
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import xml.etree.ElementTree as ET

import requests

LOG = logging.getLogger(__name__)


def retry_delay(value, attempt):
    fallback = min(30, 0.5 * 2**attempt)

    if not value:
        return fallback

    try:
        return min(30, max(0, float(value)))
    except ValueError:
        try:
            date = parsedate_to_datetime(value)
            date = date.replace(tzinfo=date.tzinfo or timezone.utc)
            return min(30, max(0, (date - datetime.now(timezone.utc)).total_seconds()))
        except (TypeError, ValueError, OverflowError):
            return fallback

def fetch_url(url, timeout=(3, 5), retries=1, session=None):
    session = session or requests.Session()

    for attempt in range(max(0, int(retries)) + 1):
        response = None
        started = time.perf_counter()

        try:
            LOG.debug("GET %s", url)

            response = session.get(
                url,
                timeout=timeout,
                stream=False,
            )
            response.raise_for_status()

            return response.content, None

        except requests.RequestException as exc:
            if attempt >= retries:
                LOG.warning(
                    "Request failed after %.2fs: %s: %s",
                    time.perf_counter() - started,
                    url,
                    exc,
                )
                return None, str(exc)

            delay = min(
                2.0,
                retry_delay(
                    response.headers.get("Retry-After")
                    if response is not None
                    else None,
                    attempt,
                ),
            )

            LOG.debug("Retry in %.1fs: %s", delay, url)
            time.sleep(delay)

        finally:
            if response is not None:
                response.close()

    return None, "Request failed"


def parse_xml(content):
    try:
        return ET.fromstring(content), None
    except ET.ParseError as exc:
        return None, str(exc)


def xml_text(element, name):
    for child in element:
        if child.tag.rsplit("}", 1)[-1] == name:
            return "".join(child.itertext()).strip()

    return ""


def parse_date(value):
    """Return an aware UTC datetime, or None for absent/invalid dates."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        result = value
    else:
        try:
            result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except (TypeError, ValueError):
            try:
                result = parsedate_to_datetime(str(value))
            except (TypeError, ValueError, OverflowError):
                return None
    if result.tzinfo is None:
        result = result.replace(tzinfo=timezone.utc)
    return result.astimezone(timezone.utc)


def iso_date(value):
    parsed = parse_date(value)
    return parsed.isoformat() if parsed else None


def published_datetime(value):
    if not value:
        return None

    if isinstance(value, datetime):
        dt = value
    else:
        try:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)

    return dt.astimezone(timezone.utc)


def unix_timestamp(value):
    parsed = parse_date(value)
    return int(parsed.timestamp()) if parsed else None

def fetch_parallel(
    urls,
    fetch_func,
    max_workers=10,
    overall_timeout=15,
    *args,
    **kwargs,
):
    """Fetch URLs concurrently, preserving input order."""

    urls = list(dict.fromkeys(url for url in urls if url))

    if not urls:
        return []

    executor = ThreadPoolExecutor(
        max_workers=min(max_workers, len(urls))
    )

    futures = {
        executor.submit(fetch_func, url, *args, **kwargs): url
        for url in urls
    }

    done, pending = wait(
        futures,
        timeout=overall_timeout,
    )

    results = {}

    for future in done:
        url = futures[future]

        try:
            results[url] = future.result()
        except Exception:
            LOG.exception("Request failed: %s", url)

    for future in pending:
        url = futures[future]

        LOG.warning(
            "TIMEOUT after %.1fs: %s",
            overall_timeout,
            url,
        )

        future.cancel()

    executor.shutdown(
        wait=False,
        cancel_futures=True,
    )

    return [
        (url, results[url])
        for url in urls
        if url in results
    ]