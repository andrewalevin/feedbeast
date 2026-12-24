from __future__ import annotations

import logging
import threading
import time

from .utils import fetch_parallel
from .rss import fetch_rss_direct, build_google_news_url

LOG = logging.getLogger(__name__)


class Articles:

    def __init__(self, max_age_seconds=432000):
        self.max_age_seconds = max_age_seconds

        self.articles = []
        self.urls = set()

        self._lock = threading.Lock()

    def add(self, articles):
        with self._lock:
            for article in articles:
                url = article.get("url")

                if not url or url in self.urls:
                    continue

                self.articles.append(article)
                self.urls.add(url)

            self.articles.sort(
                key=lambda article: article.get("published", 0),
            )


    def pop(self):
        with self._lock:
            if not self.articles:
                return None

            article = self.articles.pop()
            self.urls.discard(article["url"])

            return article

    def cleanup(self, max_age_seconds: int | None = None):
        if max_age_seconds is None:
            max_age_seconds = self.max_age_seconds

        threshold = int(time.time()) - max_age_seconds

        with self._lock:
            self.articles = [
                article
                for article in self.articles
                if article.get("published", 0) >= threshold
            ]

            self.urls = {
                article["url"]
                for article in self.articles
                if article.get("url")
            }

    def clear(self):
        with self._lock:
            self.articles.clear()
            self.urls.clear()

    def __len__(self):
        with self._lock:
            return len(self.articles)


class FeedBeast:

    def __init__(
        self,
        google_news_queries=None,
        rss_direct_queries=None,
        min_articles=50,
        max_age_seconds=432000,
        max_workers=10,
        timeout=15,
        retries=3,
        session=None,
    ):
        self.min_articles = min_articles

        self.timeout = timeout
        self.retries = retries
        self.session = session
        self.max_age_seconds = max_age_seconds
        self.articles = Articles(
            max_age_seconds=max_age_seconds,
        )

        self._refresh_lock = threading.Lock()

        urls = [
            build_google_news_url(
                sites=sites,
                categories=categories,
            )
            for sites, categories in (google_news_queries or [])
        ]

        urls.extend(rss_direct_queries or [])

        self.rss_queries = list(dict.fromkeys(
            url for url in urls if url
        ))

        self.max_workers = min(max_workers, len(self.rss_queries)) or 1

        self._refresh_thread = None
        self._refresh_thread_lock = threading.Lock()

        self._refresh_background()


    def _fetch_articles(self):
        """Параллельно загружает статьи из всех RSS-источников."""

        results = fetch_parallel(
            urls=self.rss_queries,
            fetch_func=fetch_rss_direct,
            max_workers=self.max_workers,
            timeout=self.timeout,
            session=self.session,
            retries=self.retries,
            overall_timeout=self.timeout,
        )

        return [
            (url, articles, errors)
            for url, (articles, _, errors) in results
        ]

    def _refresh_background(self):
        """Запускает обновление статей в фоновом режиме."""

        with self._refresh_thread_lock:
            if self._refresh_thread and self._refresh_thread.is_alive():
                return

            self._refresh_thread = threading.Thread(
                target=self.refresh,
                daemon=True,
                name="feed-refresh",
            )
            self._refresh_thread.start()

    # ---------------------------------------------------------
    # PUBLIC API
    # ---------------------------------------------------------

    def pop_latest_article(self):
        """Извлекает самую свежую статью."""

        article = self.articles.pop()

        if len(self.articles) < self.min_articles:
            self._refresh_background()

        return article


    def refresh(self):
        """Обновляет коллекцию статей из RSS-источников."""

        if not self._refresh_lock.acquire(blocking=False):
            LOG.info("Refresh already running")
            return

        try:
            new_articles = [
                article
                for _, articles, _ in self._fetch_articles()
                for article in articles
            ]

            self.articles.add(new_articles)
            self.articles.cleanup()

        except Exception:
            LOG.exception("Refresh failed")

        finally:
            self._refresh_lock.release()


    def cleanup(self, max_age_seconds: int | None = None):
        """Удаляет устаревшие статьи."""

        if max_age_seconds is None:
            max_age_seconds = self.max_age_seconds

        self.articles.cleanup(max_age_seconds)

