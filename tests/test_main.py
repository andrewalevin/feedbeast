from __future__ import annotations

import logging
from pprint import pprint

from feedbeast import FeedBeast


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%H:%M:%S",
)


GOOGLE_NEWS_QUERIES = [
    (
        ["kommersant.ru", "vedomosti.ru"],
        ["economics", "politics"],
    ),
    (
        ["rbc.ru", "tass.ru"],
        ["technology", "science"],
    ),
    (
        ["interfax.ru"],
        ["world", "business"],
    ),
]


RSS_DIRECT_QUERIES = [
    "https://www.kommersant.ru/RSS/main.xml",
    "https://rssexport.rbc.ru/rbcnews/news/30/full.rss",
    "https://www.vedomosti.ru/rss/rubric/economics",
    "https://tass.ru/rss/v2.xml",
    "https://www.interfax.ru/rss",
]


def main():
    beast = FeedBeast(
        google_news_queries=GOOGLE_NEWS_QUERIES,
        rss_direct_queries=RSS_DIRECT_QUERIES,
        min_articles=50,
        max_age_seconds=432000,
        max_workers=10,
        timeout=2,
        retries=3,
    )

    print("\n========== RSS QUERIES ==========")
    pprint(beast.rss_queries)

    print("\n========== REFRESH ==========")
    beast.refresh()

    print(f"Total articles: {len(beast.articles)}")

    print("\n========== POP LATEST ==========")

    latest = beast.pop_latest_article()

    if latest:
        pprint(latest, sort_dicts=False)
    else:
        print("No articles")

    print(f"\nRemaining articles: {len(beast.articles)}")

    print("\n========== POP ALL ==========")

    while article := beast.pop_latest_article():
        print(
            article.get("published"),
            article.get("title"),
            article.get("url"),
        )

    import time

    while True:
        article = beast.pop_latest_article()

        print(
            f"remaining={len(beast.articles):4d} | "
            f"article={'OK' if article else 'EMPTY'}",
            flush=True,
        )

        time.sleep(0.1)


if __name__ == "__main__":
    main()
