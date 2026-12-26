# FeedBeast

[![GitHub Tag](https://img.shields.io/github/v/tag/andrewalevin/feedbeast?logo=github&logoColor=white)](https://github.com/andrewalevin/feedbeast/tags)
[![PyPI Release](https://github.com/andrewalevin/feedbeast/actions/workflows/release-pypi.yml/badge.svg)](https://github.com/andrewalevin/feedbeast/actions/workflows/release-pypi.yml)
[![PyPI](https://img.shields.io/pypi/v/feedbeast?logo=pypi&logoColor=white)](https://pypi.org/project/feedbeast/)

https://github.com/andrewalevin/feedbeast

**FeedBeast** is a lightweight Python library for collecting, managing, and consuming RSS news articles from multiple sources.

It combines direct RSS feeds and Google News search queries, fetches them concurrently, removes duplicates, and maintains a thread-safe collection of articles sorted by publication date.

FeedBeast automatically refreshes articles in the background when the collection needs replenishing.

## Features

- **Multiple sources** — combine direct RSS feeds with Google News queries.
- **Google News integration** — build search queries using domains and keywords.
- **Concurrent fetching** — retrieve articles from multiple sources in parallel.
- **Automatic background refresh** — fetch articles without blocking the main application.
- **Thread-safe collection** — safely add and retrieve articles from multiple threads.
- **Duplicate detection** — prevent duplicate articles based on their URLs.
- **Automatic cleanup** — remove articles older than the configured retention period.
- **Latest-first consumption** — retrieve the newest available article with a single method call.
- **Configurable HTTP requests** — customize timeouts, retries, and HTTP sessions.

## Installation

```bash
pip install feedbeast
```

## Quick Start

```python
from feedbeast import FeedBeast

beast = FeedBeast(
    google_news_queries=[
        (
            ["kommersant.ru", "vedomosti.ru"],
            ["economics", "politics"],
        ),
    ],
    rss_direct_queries=[
        "https://www.kommersant.ru/RSS/main.xml",
        "https://rssexport.rbc.ru/rbcnews/news/30/full.rss",
    ],
)

# Retrieve the latest available article.
article = beast.pop_latest_article()

if article:
    print(article["title"])
    print(article["url"])
```

FeedBeast starts its initial refresh automatically in the background during initialization. There is no need to call `refresh()` unless an immediate manual refresh is required.

## Configuration

FeedBeast accepts the following parameters:

| Parameter | Default | Description |
|---|---:|---|
| `google_news_queries` | `None` | Google News search queries |
| `rss_direct_queries` | `None` | Direct RSS feed URLs |
| `min_articles` | `50` | Minimum collection size that triggers background refresh |
| `max_age_seconds` | `432000` | Maximum article age (5 days) |
| `max_workers` | `10` | Maximum concurrent workers |
| `timeout` | `15` | HTTP request timeout in seconds |
| `retries` | `3` | Number of request retries |
| `session` | `None` | Optional HTTP session |

### Google News Queries

Each query consists of two lists:

1. Domains — restrict search results to specific websites.
2. Categories — keywords used to search for relevant articles.

```python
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
```

FeedBeast automatically converts these definitions into Google News RSS search URLs.

For example, the first query searches for economics or politics articles published by Kommersant or Vedomosti.

### Direct RSS Sources

Direct RSS feeds can be specified alongside Google News queries:

```python
RSS_DIRECT_QUERIES = [
    "https://www.kommersant.ru/RSS/main.xml",
    "https://rssexport.rbc.ru/rbcnews/news/30/full.rss",
    "https://www.vedomosti.ru/rss/rubric/economics",
    "https://tass.ru/rss/v2.xml",
    "https://www.interfax.ru/rss",
]
```

All generated and direct RSS URLs are combined into a single collection. Duplicate feed URLs are automatically removed.

## Usage

### Retrieving Articles

Use `pop_latest_article()` to retrieve and remove the newest article from the collection:

```python
article = beast.pop_latest_article()

if article:
    print(article["title"])
    print(article["published"])
    print(article["url"])
```

The method returns `None` when the collection is empty.

When the number of remaining articles falls below `min_articles`, FeedBeast automatically schedules a background refresh.

### Consuming All Articles

Articles can be consumed one by one in publication order, newest first:

```python
while article := beast.pop_latest_article():
    print(
        article["published"],
        article["title"],
        article["url"],
    )
```

### Continuous Consumption

FeedBeast can be used as a background news source for applications that continuously process incoming articles:

```python
import time

while True:
    article = beast.pop_latest_article()

    if article:
        process_article(article)

    time.sleep(0.1)
```

The consumer does not need to manage RSS requests or coordinate background refreshes manually.

### Manual Refresh

To explicitly request an update:

```python
beast.refresh()
```

This method performs the refresh synchronously.

If another refresh is already running, the new request is ignored.

### Collection Size

Get the current number of available articles:

```python
print(len(beast.articles))
```

### Cleanup

Remove articles older than the configured retention period:

```python
beast.cleanup()
```

You can also override the retention period:

```python
beast.cleanup(max_age_seconds=86400)
```

This example retains only articles published within the last 24 hours.

## Article Structure

Each article is represented as a dictionary:

```python
{
    "title": "Article title",
    "url": "https://example.com/article",
    "published": 1797763200,
    "description": "Article description",
    "source": "Example News",
    "source_url": "https://example.com",
}
```

| Field | Type | Description |
|---|---|---|
| `title` | `str` | Article title |
| `url` | `str` | Absolute article URL |
| `published` | `int` | Publication timestamp (Unix) |
| `description` | `str` | Article description or summary |
| `source` | `str` | RSS source name |
| `source_url` | `str` | RSS source website |

Publication dates are converted to Unix timestamps for consistent sorting and age-based cleanup.

## Logging

FeedBeast uses Python's standard `logging` module.

Configure logging in your application:

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%H:%M:%S",
)
```

Use `logging.DEBUG` to enable more detailed RSS processing messages.

## How It Works

FeedBeast maintains an internal collection of articles and manages the fetching lifecycle automatically.

1. **Initialization** — Google News queries are converted into RSS URLs and combined with direct RSS sources.
2. **Initial refresh** — a background thread starts fetching articles immediately.
3. **Concurrent fetching** — RSS sources are processed using a configurable thread pool.
4. **Deduplication** — articles are added only if their URLs are not already present.
5. **Sorting** — articles are sorted by publication timestamp.
6. **Consumption** — `pop_latest_article()` retrieves the newest article and removes it from the collection.
7. **Background replenishment** — when the collection drops below `min_articles`, another refresh is scheduled.
8. **Cleanup** — outdated articles are removed automatically after a successful refresh.

Collection operations are protected by a thread lock, while refresh operations are protected against concurrent execution.

## Requirements

- Python 3.11+
- Internet connection for RSS sources and Google News.

## License

See the [LICENSE](LICENSE) file.