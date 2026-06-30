import asyncio
from typing import TypedDict
from urllib.parse import urlparse, urljoin
import aiohttp
from bs4 import BeautifulSoup as soup, Tag


class PageData(TypedDict):
    url: str
    heading: str
    first_paragraph: str
    outgoing_links: list[str]
    image_urls: list[str]

def normalize_url(url: str) -> str:
    parsed_url = urlparse(url)
    return f"{parsed_url.netloc}{parsed_url.path}"

def get_heading_from_html(html: str) -> str:
    heading = soup(html, 'html.parser').find('h1')
    return heading.get_text() if isinstance(heading,Tag) else ""

def get_first_paragraph_from_html(html: str) -> str:
    parsed = soup(html, 'html.parser')
    main = parsed.find('main')
    container = main if isinstance(main, Tag) else parsed
    paragraph = container.find('p')
    return paragraph.get_text() if isinstance(paragraph, Tag) else ""

def get_urls_from_html(html: str, base_url: str) -> list[str]:
    urls = []
    for anchor in soup(html, 'html.parser').find_all('a'):
        if not isinstance(anchor, Tag):
            continue
        href = anchor.get('href')
        if not isinstance(href, str):
            continue
        urls.append(urljoin(base_url, href))
    return urls

def get_images_from_html(html: str, base_url: str) -> list[str]:
    images = []
    for img in soup(html, 'html.parser').find_all('img'):
        if not isinstance(img, Tag):
            continue
        src = img.get('src')
        if not isinstance(src, str):
            continue
        images.append(urljoin(base_url, src))
    return images

def extract_page_data(html: str, page_url: str) -> PageData:
    return {
        "url": page_url,
        "heading": get_heading_from_html(html),
        "first_paragraph": get_first_paragraph_from_html(html),
        "outgoing_links": get_urls_from_html(html, page_url),
        "image_urls": get_images_from_html(html, page_url),
    }

class AsyncCrawler:
    def __init__(self, base_url: str, max_concurrency: int = 5, max_pages: int = 1000):
        self.base_url = base_url
        self.base_domain = urlparse(base_url).netloc
        self.page_data: dict[str, PageData | None] = {}
        self.lock = asyncio.Lock()
        self.max_concurrency = max_concurrency
        self.semaphore = asyncio.Semaphore(max_concurrency)
        self.session: aiohttp.ClientSession | None = None
        self.max_pages = max_pages
        self.should_stop = False
        self.all_tasks: set[asyncio.Task] = set()

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        assert self.session is not None
        await self.session.close()

    async def add_page_visit(self, normalized_url: str) -> bool:
        async with self.lock:
            if self.should_stop:
                return False
            if normalized_url in self.page_data:
                return False
            if len(self.page_data) >= self.max_pages:
                self.should_stop = True
                print("Reached maximum number of pages to crawl.")
                for task in self.all_tasks:
                    task.cancel()
                return False
            self.page_data[normalized_url] = None
            return True

    async def get_html(self, url: str) -> str:
        assert self.session is not None
        async with self.session.get(url, headers={"User-Agent": "BootCrawler/1.0"}) as response:
            response.raise_for_status()
            content_type = response.headers.get("content-type", "")
            if "text/html" not in content_type:
                raise ValueError(f"expected text/html, got {content_type!r} for {url}")
            return await response.text()

    async def crawl_page(self, current_url: str | None = None) -> None:
        if self.should_stop:
            return

        if current_url is None:
            current_url = self.base_url

        if urlparse(current_url).netloc != self.base_domain:
            return

        normalized_url = normalize_url(current_url)

        async with self.semaphore:
            is_new_page = await self.add_page_visit(normalized_url)
            if not is_new_page:
                return

            print(f"crawling: {current_url}")
            try:
                html = await self.get_html(current_url)
            except Exception as e:
                print(f"error fetching {current_url}: {e}")
                return

        page_data = extract_page_data(html, current_url)
        async with self.lock:
            self.page_data[normalized_url] = page_data

        tasks = []
        for next_url in get_urls_from_html(html, current_url):
            task = asyncio.create_task(self.crawl_page(next_url))
            self.all_tasks.add(task)
            tasks.append(task)

        try:
            await asyncio.gather(*tasks, return_exceptions=True)
        finally:
            for task in tasks:
                self.all_tasks.discard(task)

    async def crawl(self) -> dict[str, PageData | None]:
        await self.crawl_page(self.base_url)
        return self.page_data

async def crawl_site_async(base_url: str, max_concurrency: int = 5, max_pages: int = 1000) -> dict[str, PageData | None]:
    async with AsyncCrawler(base_url, max_concurrency=max_concurrency, max_pages=max_pages) as crawler:
        return await crawler.crawl()