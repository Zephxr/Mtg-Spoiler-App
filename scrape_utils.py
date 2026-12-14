import time
import requests

try:
    import cloudscraper
    USE_CLOUDSCRAPER = True
except ImportError:
    USE_CLOUDSCRAPER = False

DEFAULT_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:144.0) Gecko/20100101 Firefox/144.0',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.5',
    'Accept-Encoding': 'gzip, deflate, br, zstd',
    'Sec-GPC': '1',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1',
    'Sec-Fetch-Dest': 'document',
    'Sec-Fetch-Mode': 'navigate',
    'Sec-Fetch-Site': 'none',
    'Sec-Fetch-User': '?1',
    'Priority': 'u=0, i',
    'TE': 'trailers',
}

RETRYABLE_EXCEPTIONS = (
    requests.exceptions.ConnectionError,
    requests.exceptions.Timeout,
    requests.exceptions.ChunkedEncodingError,
)


def _create_scraper():
    if USE_CLOUDSCRAPER:
        return cloudscraper.create_scraper(
            browser={
                'browser': 'firefox',
                'platform': 'windows',
                'desktop': True,
            }
        )
    return requests.Session()


def fetch_url(url, retries=4, base_delay=2):
    """GET a URL with retries for transient connection resets / timeouts."""
    last_error = None

    for attempt in range(1, retries + 1):
        try:
            scraper = _create_scraper()
            if USE_CLOUDSCRAPER:
                response = scraper.get(url, timeout=30)
            else:
                response = scraper.get(url, headers=DEFAULT_HEADERS, timeout=30)
            response.raise_for_status()
            return response
        except RETRYABLE_EXCEPTIONS as e:
            last_error = e
            if attempt == retries:
                break
            delay = base_delay * (2 ** (attempt - 1))
            print(
                f"Connection error fetching {url} "
                f"(attempt {attempt}/{retries}): {e}. "
                f"Retrying in {delay}s..."
            )
            time.sleep(delay)
        except requests.exceptions.HTTPError:
            raise

    raise last_error
