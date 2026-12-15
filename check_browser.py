"""Milestone 1 check: open one page with Playwright and print its title."""
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

from config import ALLOWED_SITES

URL = "https://example.com"


def is_allowed(url: str) -> bool:
    """Return True if the URL's host is in ALLOWED_SITES."""
    return urlparse(url).hostname in ALLOWED_SITES


def get_title(url: str) -> str:
    """Open the URL in a fresh browser and return the page title, or an error text."""
    if not is_allowed(url):
        return f"ERROR: {url} is not in ALLOWED_SITES"
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()  # new browser, no saved logins
            page = browser.new_page()
            page.goto(url)
            title = page.title()
            browser.close()
            return title
    except Exception as e:
        return f"ERROR: {e}"


if __name__ == "__main__":
    print(get_title(URL))
