# Python Web Crawler

An asynchronous web crawler that extracts structured data from entire websites and exports it to JSON. Built with Python's `asyncio` and `aiohttp` for concurrent page fetching, it recursively follows internal links across a domain and collects page content, headings, outgoing links, and image URLs into a clean, analysis-ready output.

## What it collects

For every page crawled, the crawler extracts:

| Field | Description |
|---|---|
| `url` | Full URL of the page |
| `heading` | The main `<h1>` heading |
| `first_paragraph` | The first paragraph of body content |
| `outgoing_links` | All internal and external links found on the page |
| `image_urls` | All image sources found on the page |

## Output

Results are written to `report.json` as a sorted JSON array, one record per page:

```json
[
  {
    "url": "https://example.com/about",
    "heading": "About Us",
    "first_paragraph": "We are a company that...",
    "outgoing_links": [
      "https://example.com/",
      "https://example.com/contact"
    ],
    "image_urls": [
      "https://example.com/images/logo.png"
    ]
  }
]
```

The JSON output can be loaded directly into pandas, a SQL database, or any other analysis tool for further processing.

## Installation

Requires Python 3.13+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone <repo-url>
cd python-web-crawler
uv sync
```

## Usage

```bash
uv run main.py <URL> [max_concurrency] [max_pages]
```

| Argument | Default | Description |
|---|---|---|
| `URL` | required | The starting URL to crawl |
| `max_concurrency` | 5 | Number of pages fetched simultaneously |
| `max_pages` | 1000 | Maximum number of pages to crawl before stopping |

**Examples:**

```bash
# Crawl an entire small site with defaults
uv run main.py https://example.com/

# Crawl up to 50 pages with 3 concurrent requests (polite for real sites)
uv run main.py https://example.com/ 3 50

# Quick test run — stop after 10 pages
uv run main.py https://example.com/ 3 10
```

The crawler stays within the starting domain — it will not follow links to external sites.

## Running tests

```bash
uv run python -m unittest test_crawl -v
```

## Tech stack

- **Python 3.13**
- **aiohttp** — async HTTP client for concurrent requests
- **asyncio** — concurrency via coroutines, semaphores, and locks
- **BeautifulSoup4** — HTML parsing and content extraction
- **uv** — dependency management and packaging
