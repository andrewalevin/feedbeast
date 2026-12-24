from __future__ import annotations

import logging

from feedbeast.rss import fetch_rss_direct

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%H:%M:%S",
)

FEEDS = [
    "https://www.kommersant.ru/RSS/main.xml",
    "https://rssexport.rbc.ru/rbcnews/news/30/full.rss",
    "https://www.vedomosti.ru/rss/rubric/economics",
    "https://tass.ru/rss/v2.xml",
    "https://www.interfax.ru/rss",
]


FEEDS = [
    'https://news.google.com/rss/search?q=%28site%3Arbc.ru%29+%28%22%D0%BD%D0%B0%D1%83%D0%BA%D0%B0%22%29&hl=ru&gl=RU&ceid=RU%3Aru'
]

def main():
    for url in FEEDS:
        print(f"\n{'=' * 100}")
        print(url)

        articles, requests_count, errors = fetch_rss_direct(url)

        print(f"Requests: {requests_count}")
        print(f"Articles: {len(articles)}")
        print(f"Errors: {errors}")

        for article in articles[:5]:
            print()
            print(f"\n  {article['title']}")
            print(f"  Date: {article['published']}")
            print(f"  URL: {article['url']}")
            print(f"  Source: {article['source']}")

            if article["description"]:
                print(f"  Description: {article['description'][:200]}")


if __name__ == "__main__":
    main()