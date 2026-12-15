"""Playwright tools. Each tool takes simple arguments and returns text, never crashes."""
import json
import logging
from typing import Callable
from urllib.parse import urlparse

from playwright.sync_api import Request, Route, sync_playwright

from config import ALLOWED_SITES, MAX_PAGE_CHARS, TOOL_TIMEOUT_MS

log = logging.getLogger(__name__)

PAGE_START = "[PAGE DATA START]"
PAGE_END = "[PAGE DATA END]"
TEXT_INPUT_TYPES = {"text", "search"}  # the only fields the agent may type in
RESULT_KEYS = {"site", "title", "price", "url"}
# True for submit buttons inside a form (the agent may only type + press Enter).
IS_SUBMIT_JS = (
    "el => el.matches('input[type=submit],input[type=image],"
    "button[type=submit],button:not([type])') && !!el.closest('form')"
)


def is_allowed(url: str, allowed_sites: list[str]) -> bool:
    """Return True if url is http(s) and its host is an allowed host or a true subdomain."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False
    host = (parsed.hostname or "").lower()
    return any(host == s or host.endswith("." + s) for s in allowed_sites)


def short_error(e: Exception) -> str:
    """Return the first line of an exception as a short 'ERROR: ...' text."""
    return "ERROR: " + (str(e).strip().splitlines() or [type(e).__name__])[0][:200]


class Browser:
    """One clean Chromium browser (no saved logins) with one tool method per tool."""

    def __init__(self, allowed_sites: list[str] | None = None) -> None:
        """Create the object. allowed_sites defaults to config.ALLOWED_SITES (tests may override)."""
        self.allowed_sites = ALLOWED_SITES if allowed_sites is None else allowed_sites
        self.blocked: list[str] = []  # top-level navigations we refused
        self.last_ok = "about:blank"  # last page that was on an allowed site

    def __enter__(self) -> "Browser":
        """Start the browser and return self."""
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch()
        context = self._browser.new_context()  # new context = empty profile
        context.set_default_timeout(TOOL_TIMEOUT_MS)
        context.route("**/*", self._route)
        self.page = context.new_page()
        context.on("page", lambda p: p.close())  # close popups and new tabs
        return self

    def __exit__(self, *_: object) -> None:
        """Close the browser."""
        self._browser.close()
        self._pw.stop()

    def _route(self, route: Route, request: Request) -> None:
        """Abort any page navigation to a site that is not allowed."""
        if request.is_navigation_request() and not is_allowed(request.url, self.allowed_sites):
            if request.frame.parent_frame is None:  # remember top-level blocks only
                self.blocked.append(request.url)
            route.abort()
        else:
            route.continue_()

    def _guard(self) -> str | None:
        """Return an error text if we were sent off the allowed sites, and go back to safety."""
        url = self.page.url
        on_allowed = url == "about:blank" or is_allowed(url, self.allowed_sites)
        if on_allowed and not self.blocked:
            self.last_ok = url
            return None
        bad = self.blocked[0] if self.blocked else url
        self.blocked.clear()
        if not on_allowed:
            try:
                self.page.goto(self.last_ok, timeout=TOOL_TIMEOUT_MS)
            except Exception as e:
                log.warning("could not go back to %s: %s", self.last_ok, e)
        log.warning("blocked navigation to %s", bad)
        return f"ERROR: blocked, {bad} is not an allowed site. Stayed on {self.last_ok}"

    def _act(self, action: Callable[[], object]) -> str:
        """Run an action that may change the page, check the site, and report where we are."""
        error = None
        try:
            action()
            self.page.wait_for_load_state("domcontentloaded", timeout=TOOL_TIMEOUT_MS)
        except Exception as e:
            error = short_error(e)
        result = self._guard() or error or f"OK. Now at: {self.page.title()} ({self.page.url})"
        log.info("%s", result)
        return result

    def goto(self, url: str) -> str:
        """Open an allowed http(s) URL. Return the new title and URL, or an error text."""
        if not is_allowed(url, self.allowed_sites):
            return f"ERROR: {url} is not an allowed http(s) site"
        return self._act(lambda: self.page.goto(url, timeout=TOOL_TIMEOUT_MS))

    def read_page(self) -> str:
        """Return the visible text and links, trimmed, wrapped in page-data markers."""
        try:
            text = self.page.inner_text("body", timeout=TOOL_TIMEOUT_MS)
            links = self.page.eval_on_selector_all(
                "a[href]", "els => els.map(e => (e.innerText.trim() || '(no text)') + ' -> ' + e.href)"
            )
        except Exception as e:
            return short_error(e)
        body = text + "\n\nLINKS:\n" + "\n".join(links)
        body = body.replace("[PAGE DATA", "[PAGE_DATA")  # page text cannot fake the markers
        if len(body) > MAX_PAGE_CHARS:
            body = body[:MAX_PAGE_CHARS] + "\n...[trimmed]"
        return f"{PAGE_START}\n{body}\n{PAGE_END}"

    def _find(self, target: str):  # -> Locator | None
        """Find an element by CSS selector first, then by visible text."""
        for locator in (self.page.locator(target), self.page.get_by_text(target)):
            try:
                if locator.count() > 0:
                    return locator.first
            except Exception:
                pass  # not a valid selector, try the next way
        return None

    def click(self, text_or_selector: str) -> str:
        """Click one element (not a form submit button). Return the new page or an error text."""
        element = self._find(text_or_selector)
        if element is None:
            return f"ERROR: no element found for {text_or_selector!r}"
        try:
            if element.evaluate(IS_SUBMIT_JS, timeout=TOOL_TIMEOUT_MS):
                return "ERROR: submit buttons are not allowed. Use type() to search."
        except Exception as e:
            return short_error(e)
        return self._act(lambda: element.click(timeout=TOOL_TIMEOUT_MS))

    def type(self, selector: str, text: str) -> str:
        """Type text in a text or search field and press Enter. Return the new page or an error."""
        try:
            if self.page.locator(selector).count() == 0:
                return f"ERROR: no field found for {selector!r}"
            field = self.page.locator(selector).first
            tag, kind = field.evaluate("el => [el.tagName, (el.type || '').toLowerCase()]",
                                       timeout=TOOL_TIMEOUT_MS)
        except Exception as e:
            return short_error(e)
        if tag != "INPUT" or kind not in TEXT_INPUT_TYPES:
            return "ERROR: only plain text or search fields are allowed"

        def fill_and_enter() -> None:
            field.fill(text, timeout=TOOL_TIMEOUT_MS)
            field.press("Enter", timeout=TOOL_TIMEOUT_MS)

        return self._act(fill_and_enter)

    def scroll(self, direction: str) -> str:
        """Scroll one screen 'up' or 'down'. Return the scroll position, or an error text."""
        step = {"down": 1, "up": -1}.get(direction)
        if step is None:
            return "ERROR: direction must be 'up' or 'down'"
        try:
            y = self.page.evaluate(
                "s => { window.scrollBy(0, s * window.innerHeight); return Math.round(window.scrollY); }",
                step,
            )
        except Exception as e:
            return short_error(e)
        return f"Scrolled {direction}. Scroll position: {y}px"

    def finish(self, results: list[dict]) -> str:
        """Check the result rows (site, title, price, url). Return them as JSON text, or an error."""
        if not isinstance(results, list) or not all(
            isinstance(r, dict) and RESULT_KEYS <= r.keys() for r in results
        ):
            return "ERROR: results must be a list of {site, title, price, url}"
        return json.dumps(results)
