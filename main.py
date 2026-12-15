"""Entry point. Usage: python main.py "A Light in the Attic" """
import logging
import os
import sys

from google import genai
from google.genai import types

from agent import RunResult, run_agent
from config import MODEL_TIMEOUT_MS
from tools import Browser

log = logging.getLogger("main")
COLUMNS = ["site", "title", "price", "url"]


def format_table(rows: list[dict]) -> str:
    """Return the result rows as a plain text table."""
    widths = [max([len(c)] + [len(str(r[c])) for r in rows]) for c in COLUMNS]
    lines = ["  ".join(c.ljust(w) for c, w in zip(COLUMNS, widths))]
    lines += ["  ".join(str(r[c]).ljust(w) for c, w in zip(COLUMNS, widths)) for r in rows]
    return "\n".join(lines)


def exit_code(result: RunResult) -> int:
    """Return 0 if the run ended with a finish result, otherwise 1."""
    return 0 if result.rows is not None else 1


def main(argv: list[str]) -> int:
    """Run the agent for the product name in argv. Return the exit code."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    for noisy in ("httpx", "httpx2", "httpcore", "google_genai"):  # keep HTTP details out of the log
        logging.getLogger(noisy).setLevel(logging.WARNING)
    if len(argv) != 2:
        log.error('usage: python main.py "product name"')
        return 2
    if not os.environ.get("GEMINI_API_KEY"):
        log.error("GEMINI_API_KEY is not set")
        return 2
    # The key is read from the environment. The timeout stops a stuck call from waiting forever.
    client = genai.Client(http_options=types.HttpOptions(timeout=MODEL_TIMEOUT_MS))
    with Browser() as browser:
        result = run_agent(argv[1], browser, client)
    log.info("run ended: %s", result.reason)
    if result.rows:
        print(format_table(result.rows))
    elif result.rows is not None:
        print("No results found.")
    return exit_code(result)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
