# Decisions

## Milestone 1
- **API style:** use `client.models.generate_content` (owner's choice). The docs label it "Legacy" and promote a newer Interactions API. We can revisit this later.
- **Model name:** `MODEL_NAME = "gemini-3.8-flash"` in `config.py`. Confirmed: it appears in the key's model list and `generate_content` returned a reply. Other Flash options on the key: 3.5, 3.6, 3.7 and Flash-Lite variants.
- **Allowed sites by milestone:** M1 example.com, M2-3 books.toscrape.com, M4 owner-approved real shops. Never Amazon.in or Flipkart.
- **Search box:** typing in a search box and pressing Enter is allowed. No other forms, no login, no checkout, no personal data.
- **print:** allowed only in the two M1 check scripts and for the final table in `main.py`.
## Milestone 2
- **pytest approved** by the owner. Config in `pytest.ini`; tests in `tests/`.
- **URL rules:** `goto` accepts only http and https. `file:`, `data:` and `javascript:` are refused. Hosts are compared exactly: the host itself or a true subdomain, never a substring.
- **Two layers for the allowlist:** a Playwright route aborts top-level navigations to other hosts (this also catches redirects), and a check after every tool restores the last good page if we ended up elsewhere.
- **Popups and new tabs** are closed at once.
- **No submit buttons:** `click` refuses submit buttons inside forms. Searching is done with `type`, which fills a text or search field and always presses Enter. Password, email and other field types are refused.
- **`TOOL_TIMEOUT_MS`** (10000) is in `config.py` and is used for every Playwright call.
- **`read_page`** wraps output in `[PAGE DATA START]` and `[PAGE DATA END]`. If the page text contains `[PAGE DATA`, it is changed so the page cannot fake the end marker. Text and links share one `MAX_PAGE_CHARS` budget, so a very long page can lose its links.
- **Tests use a local server** on a free port (port 0), stopped after the tests. The allowlist override (`Browser(allowed_sites=...)`) is for tests only.
- **`finish`** only checks the row fields and returns JSON. Ranking comes in Milestone 4.

## Milestone 3
- **Tool calls:** `mode="ANY"` forces a tool call every turn. The SDK's automatic function calling is disabled (`AutomaticFunctionCallingConfig(disable=True)`), so we run the tools ourselves. Tools are declared with `FunctionDeclaration(parameters_json_schema=...)`.
- **History is the model's only memory.** Each step sends the full conversation. The model's reply is appended unchanged, because Gemini 3 replies carry a hidden `thought_signature`. No trimming yet. The size is logged at every step (`history: N messages, ~M chars`).
- **Several calls in one reply:** run in order, send all responses back in one message, stop at the first valid `finish`. A `finish` with bad rows is sent back as an error and the loop goes on.
- **No tool call:** send "pick a tool" and count it as a step.
- **Limits in the loop now:** `MAX_STEPS` cap, `CALL_DELAY_S` between model calls (not before the first one), retries on 429 and 5xx with waits that double (`RETRY_WAIT_S`, `MAX_RETRIES`). Other API errors stop the run with a clear reason.
- **`sleep` is an argument of `run_agent`**, so tests do not wait.
- **Logging:** never the key, full page text or headers. Tool results are cut to 200 characters. The `httpx`, `httpcore` and `google_genai` loggers are set to WARNING.
- **`main.py`** prints the final table and returns exit code 0 if the run ended with `finish`, 1 if not, 2 for a usage or missing-key error.
- **Tool-result role: `role="user"` is correct.** Confirmed on the live run: function responses sent with `role="user"` were accepted and the model answered with the next tool call. `role="tool"` was not needed.
- **Model name changed to `gemini-3.6-flash`.** On 2026-12-15 `gemini-3.8-flash` and `gemini-3.7-flash` returned 503 "high demand", and calls on 3.8 took 40-60 s or ended in 504 DEADLINE_EXCEEDED. A one-call test showed `gemini-3.6-flash` (3.7 s), `gemini-3.5-flash` (2.7 s) and `gemini-3.5-flash-lite` (6.4 s) working. `gemini-2.5-flash` is in the model list but returns 404. Lesson: being in `models.list()` does not mean a model can be called, and demand changes, so the name stays in `config.py`.
- **Model call timeout:** the SDK's default is no timeout, which made the first live run hang. `MODEL_TIMEOUT_MS = 60000` is passed through `HttpOptions(timeout=...)`. The SDK also sends it to the server as a deadline, which is where the 504 errors came from.
- **Retry also covers timeouts and network errors**, matched by class name because the SDK may use `httpx` or `httpx2`. Unexpected errors (bugs) are not retried; the run stops with a reason.
- **Log noise:** the SDK logs through `httpx2`, so that logger is set to WARNING with the others.
- **First successful live run:** `python main.py "A Light in the Attic"` finished in 5 steps (goto, read_page, goto, read_page, finish) and returned £51.77, which matches the site.
- **Tests:** a fake model plays scripted replies (`tests/test_agent.py`).

## Setup notes
- **Python:** 3.14.11 in `.venv`. Packages: playwright 1.66.0, google-genai 3.9.0.
