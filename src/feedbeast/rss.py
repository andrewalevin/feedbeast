
from __future__ import annotations

import logging
from urllib.parse import urljoin, urlencode

from .utils import fetch_url, parse_xml, xml_text, iso_date, unix_timestamp

LOG = logging.getLogger(__name__)



ENDPOINT = "https://news.google.com/rss/search"

DEFAULT_PARAMS = {
    "hl": "ru",
    "gl": "RU",
    "ceid": "RU:ru",
}


def build_google_news_url(sites=None, categories=None, params=None):
    sites = [str(x).strip() for x in (sites or []) if str(x).strip()]
    categories = [str(x).strip() for x in (categories or []) if str(x).strip()]

    parts = []

    if sites:
        parts.append("(" + " OR ".join(f"site:{x}" for x in sites) + ")")

    if categories:
        parts.append("(" + " OR ".join(f'"{x}"' for x in categories) + ")")

    if not parts:
        return None

    query = " ".join(parts)

    query_params = {
        **DEFAULT_PARAMS,
        **(params or {}),
        "q": query,
    }

    return f"{ENDPOINT}?{urlencode(query_params)}"


def fetch_rss_direct(url, timeout=15, session=None, retries=3):
    try:
        content, error = fetch_url(url, timeout, retries, session)

        if error:
            LOG.warning("RSS request failed: %s (%s)", error, url)
            return [], 1, [url]

        root, error = parse_xml(content)

        if error:
            LOG.warning("Invalid RSS XML: %s (%s)", error, url)
            return [], 1, [url]

        channel = next(
            (
                element for element in root.iter()
                if element.tag.rsplit("}", 1)[-1] == "channel"
            ),
            root,
        )

        source = xml_text(channel, "title")
        source_url = xml_text(channel, "link")

        articles = []

        for item in channel:
            if item.tag.rsplit("}", 1)[-1] not in ("item", "entry"):
                continue

            title = xml_text(item, "title")

            link = next(
                (
                    child.attrib.get("href") or "".join(child.itertext()).strip()
                    for child in item
                    if child.tag.rsplit("}", 1)[-1] == "link"
                    and (
                        child.attrib.get("href")
                        or "".join(child.itertext()).strip()
                    )
                ),
                "",
            )

            if not title or not link:
                continue

            published = (
                xml_text(item, "pubDate")
                or xml_text(item, "published")
                or xml_text(item, "updated")
                or xml_text(item, "date")
            )

            description = (
                xml_text(item, "description")
                or xml_text(item, "summary")
                or xml_text(item, "encoded")
                or xml_text(item, "content")
            )

            articles.append({
                "title": title,
                "url": urljoin(url, link),
                "published": unix_timestamp(published),
                "description": description,
                "source": source,
                "source_url": source_url,
            })

        LOG.debug("RSS articles: %d (%s)", len(articles), url)

        return articles, 1, []

    except Exception:
        LOG.exception("RSS processing failed: %s", url)
        return [], 1, [url]