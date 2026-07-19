from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from urllib.parse import urljoin, urlparse

import aiohttp

from src.analyzer.security_analyzer import SecurityAnalyzer
from src.analyzer.seo_analyzer import SeoAnalyzer
from src.models.crawl_data import CrawlSettings, PageRecord
from src.parser.html_parser import HtmlParser
from src.utils.url_tools import normalize_url, same_domain

PageCallback = Callable[[PageRecord], Awaitable[None] | None]
ProgressCallback = Callable[[int, int], Awaitable[None] | None]
StatusCallback = Callable[[str], Awaitable[None] | None]


class AsyncCrawler:
    def __init__(self, logger: logging.Logger) -> None:
        self.logger = logger
        self.parser = HtmlParser()
        self.seo = SeoAnalyzer()
        self.security = SecurityAnalyzer()
        self.settings = CrawlSettings()
        self._seen: set[str] = set()
        self._queue: asyncio.Queue[tuple[str, int]] = asyncio.Queue()
        self._stop = asyncio.Event()
        self._pause = asyncio.Event()
        self._pause.set()
        self._root_url = ""

    def pause(self) -> None:
        self._pause.clear()
        self.logger.info("Crawler paused")

    def resume(self) -> None:
        self._pause.set()
        self.logger.info("Crawler resumed")

    def stop(self) -> None:
        self._stop.set()
        self._pause.set()
        self.logger.info("Crawler stop requested")

    async def crawl(self, start_url: str, settings: CrawlSettings, on_page: PageCallback, on_progress: ProgressCallback, on_status: StatusCallback) -> None:
        normalized = normalize_url(start_url)
        if not normalized:
            await self._call(on_status, "Invalid start URL")
            return
        self.settings = settings
        self._root_url = normalized
        self._seen = {normalized}
        self._stop.clear()
        self._pause.set()
        await self._queue.put((normalized, 0))
        timeout = aiohttp.ClientTimeout(total=settings.timeout)
        connector = aiohttp.TCPConnector(limit=settings.max_threads, ssl=False)
        headers = {"User-Agent": settings.user_agent}
        async with aiohttp.ClientSession(timeout=timeout, connector=connector, headers=headers) as session:
            workers = [asyncio.create_task(self._worker(session, on_page, on_progress, on_status)) for _ in range(settings.max_threads)]
            await self._queue.join()
            for worker in workers:
                worker.cancel()
            await asyncio.gather(*workers, return_exceptions=True)
        await self._call(on_status, "Crawl complete")

    async def _worker(self, session: aiohttp.ClientSession, on_page: PageCallback, on_progress: ProgressCallback, on_status: StatusCallback) -> None:
        while not self._stop.is_set():
            url, depth = await self._queue.get()
            try:
                await self._pause.wait()
                page = await self._fetch_page(session, url, depth)
                if page:
                    await self._call(on_page, page)
                    await self._enqueue_links(page, depth)
                await self._call(on_progress, len(self._seen), self._queue.qsize())
            except Exception as exc:  # website failures must not crash the application
                self.logger.exception("Crawler worker error for %s: %s", url, exc)
                await self._call(on_status, f"Handled crawler error: {exc}")
            finally:
                self._queue.task_done()

    async def _fetch_page(self, session: aiohttp.ClientSession, url: str, depth: int) -> PageRecord | None:
        for attempt in range(3):
            start = time.perf_counter()
            try:
                async with session.get(url, allow_redirects=True, max_redirects=10) as response:
                    html = await response.text(errors="ignore")
                    elapsed = (time.perf_counter() - start) * 1000
                    parsed = self.parser.parse(str(response.url), html) if "html" in response.content_type else {"title": "", "word_count": 0, "links": [], "images": [], "resources": {}, "emails": set(), "socials": {}, "soup": None}
                    images = parsed["images"]
                    links = parsed["links"]
                    page_data = {"title": parsed["title"], "word_count": parsed["word_count"], "missing_alt": sum(1 for image in images if not image.alt)}
                    soup = parsed.get("soup")
                    record = PageRecord(str(response.url), response.status, str(parsed["title"]), depth, elapsed, response.content_type, int(parsed["word_count"]), dict(response.headers), html)
                    record.images = images
                    record.internal_links = [link for link in links if link.link_type == "Internal"]
                    record.external_links = [link for link in links if link.link_type == "External"]
                    record.resources = parsed["resources"]
                    record.emails = parsed["emails"]
                    record.socials = parsed["socials"]
                    record.security = self.security.analyze(record.url, record.headers)
                    record.seo = self.seo.analyze(soup, page_data) if soup else {"issues": [], "score": 0}
                    return record
            except (aiohttp.ClientError, asyncio.TimeoutError, UnicodeDecodeError) as exc:
                self.logger.warning("Fetch attempt %s failed for %s: %s", attempt + 1, url, exc)
                await asyncio.sleep(0.5 * (attempt + 1))
        return None

    async def _enqueue_links(self, page: PageRecord, depth: int) -> None:
        if depth >= self.settings.max_depth or len(self._seen) >= self.settings.max_pages:
            return
        for link in page.internal_links:
            url = normalize_url(link.url, page.url)
            if url and same_domain(self._root_url, url) and url not in self._seen and len(self._seen) < self.settings.max_pages:
                self._seen.add(url)
                await self._queue.put((url, depth + 1))

    async def _call(self, callback, *args) -> None:
        result = callback(*args)
        if asyncio.iscoroutine(result):
            await result
