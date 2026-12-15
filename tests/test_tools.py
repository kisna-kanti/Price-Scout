"""Tests for each tool. No model is used."""
import json

import pytest

from config import MAX_PAGE_CHARS
from tools import PAGE_END, PAGE_START, Browser, is_allowed


# ---- allowlist check (no browser needed) ----
@pytest.mark.parametrize("url, expected", [
    ("https://example.com/a", True),
    ("https://www.example.com", True),            # true subdomain
    ("https://EXAMPLE.com", True),                # case does not matter
    ("https://evil-example.com", False),          # substring is not enough
    ("https://example.com.evil.com", False),
    ("https://example.com@evil.com", False),      # real host is evil.com
    ("file:///etc/passwd", False),
    ("data:text/html,<h1>hi</h1>", False),
    ("javascript:alert(1)", False),
    ("ftp://example.com", False),
])
def test_is_allowed(url: str, expected: bool) -> None:
    assert is_allowed(url, ["example.com"]) is expected


# ---- goto ----
def test_goto_ok(browser: Browser, base_url: str) -> None:
    assert "Home" in browser.goto(base_url + "/")


@pytest.mark.parametrize("url", ["file:///C:/Windows/win.ini", "data:text/html,hi", "javascript:alert(1)"])
def test_goto_refuses_bad_schemes(browser: Browser, url: str) -> None:
    assert browser.goto(url).startswith("ERROR")


def test_goto_refuses_other_host(browser: Browser, base_url: str) -> None:
    other = base_url.replace("127.0.0.1", "localhost")
    assert browser.goto(other + "/").startswith("ERROR")


def test_goto_redirect_outside_allowlist(browser: Browser, base_url: str) -> None:
    browser.goto(base_url + "/")
    result = browser.goto(base_url + "/redirect")
    assert result.startswith("ERROR: blocked")
    assert "localhost" not in browser.page.url


# ---- read_page ----
def test_read_page_has_markers_text_and_links(browser: Browser, base_url: str) -> None:
    browser.goto(base_url + "/")
    text = browser.read_page()
    assert text.startswith(PAGE_START) and text.endswith(PAGE_END)
    assert "Test Home" in text and "Page two -> " in text


def test_read_page_trims_long_text(browser: Browser, base_url: str) -> None:
    browser.goto(base_url + "/long")
    text = browser.read_page()
    assert "[trimmed]" in text
    assert len(text) <= MAX_PAGE_CHARS + 100


def test_read_page_cannot_fake_end_marker(browser: Browser, base_url: str) -> None:
    browser.goto(base_url + "/inject")
    assert browser.read_page().count(PAGE_END) == 1


# ---- click ----
def test_click_by_text(browser: Browser, base_url: str) -> None:
    browser.goto(base_url + "/")
    assert "Page Two" in browser.click("Page two")


def test_click_by_selector(browser: Browser, base_url: str) -> None:
    browser.goto(base_url + "/")
    assert "Page Two" in browser.click("a[href='/page2']")


def test_click_missing_element(browser: Browser, base_url: str) -> None:
    browser.goto(base_url + "/")
    assert browser.click("No such thing").startswith("ERROR")


def test_click_link_to_other_host_is_blocked(browser: Browser, base_url: str) -> None:
    browser.goto(base_url + "/")
    assert browser.click("Outside link").startswith("ERROR: blocked")
    assert browser.page.url.startswith(base_url)


def test_click_link_that_redirects_outside_is_blocked(browser: Browser, base_url: str) -> None:
    browser.goto(base_url + "/")
    assert browser.click("Redirect link").startswith("ERROR: blocked")
    assert "localhost" not in browser.page.url


def test_click_refuses_submit_button(browser: Browser, base_url: str) -> None:
    browser.goto(base_url + "/")
    assert "submit buttons are not allowed" in browser.click("#go")


# ---- type ----
def test_type_in_search_box_presses_enter(browser: Browser, base_url: str) -> None:
    browser.goto(base_url + "/")
    assert "Search" in browser.type("#q", "ssd")
    assert "Results for: ssd" in browser.read_page()


def test_type_refuses_password_field(browser: Browser, base_url: str) -> None:
    browser.goto(base_url + "/")
    assert browser.type("#pw", "secret").startswith("ERROR")


def test_type_missing_field(browser: Browser, base_url: str) -> None:
    browser.goto(base_url + "/")
    assert browser.type("#nope", "x").startswith("ERROR")


# ---- scroll ----
def test_scroll_down_and_up(browser: Browser, base_url: str) -> None:
    browser.goto(base_url + "/long")
    assert "down. Scroll position: 0px" not in browser.scroll("down")
    assert "up. Scroll position: 0px" in browser.scroll("up")


def test_scroll_bad_direction(browser: Browser) -> None:
    assert browser.scroll("sideways").startswith("ERROR")


# ---- finish ----
def test_finish_ok(browser: Browser) -> None:
    rows = [{"site": "a", "title": "t", "price": "1", "url": "http://x"}]
    assert json.loads(browser.finish(rows)) == rows


def test_finish_rejects_bad_rows(browser: Browser) -> None:
    assert browser.finish([{"site": "a"}]).startswith("ERROR")
