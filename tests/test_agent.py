"""Tests for the agent loop. A fake model gives scripted replies, so no API calls are made."""
import logging
from types import SimpleNamespace

import pytest
from google.genai import errors, types

from agent import PICK_A_TOOL, RunResult, run_agent, run_tool
from config import CALL_DELAY_S, MAX_RETRIES, RETRY_WAIT_S
from main import exit_code
from tools import Browser

ROW = {"site": "s", "title": "t", "price": "£1", "url": "http://x"}


def call(name: str, **args: object) -> types.Part:
    """A function-call part, as the model would return it."""
    return types.Part(function_call=types.FunctionCall(name=name, args=args, id=f"id-{name}"))


def reply(*parts: types.Part) -> SimpleNamespace:
    """A fake model response holding the given parts."""
    return SimpleNamespace(candidates=[SimpleNamespace(content=types.Content(role="model", parts=list(parts)))])


class FakeClient:
    """Plays a script of replies or exceptions, and remembers what the model was sent."""

    def __init__(self, *script: object) -> None:
        self.script = list(script)
        self.seen: list[list[types.Content]] = []
        self.models = self

    def generate_content(self, model: str, contents: list, config: object) -> object:
        self.seen.append(list(contents))
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


class StubBrowser(Browser):
    """A Browser with no real browser. It records the tool calls."""

    def __init__(self, page_text: str = "page") -> None:
        super().__init__(allowed_sites=[])
        self.calls: list[str] = []
        self.page_text = page_text

    def goto(self, url: str) -> str:
        self.calls.append("goto")
        return f"OK. Now at: Stub ({url})"

    def read_page(self) -> str:
        self.calls.append("read_page")
        return self.page_text

    def scroll(self, direction: str) -> str:
        self.calls.append("scroll")
        return "scrolled"


def api_error(code: int) -> errors.APIError:
    return errors.ClientError(code, {"error": {"code": code, "message": "x", "status": "TEST"}})


def run(client: FakeClient, browser: StubBrowser | None = None, **kw: object) -> tuple[RunResult, list[float]]:
    sleeps: list[float] = []
    result = run_agent("book", browser or StubBrowser(), client, sleep=sleeps.append, **kw)
    return result, sleeps


def test_finish_returns_rows() -> None:
    client = FakeClient(reply(call("goto", url="http://x")), reply(call("finish", results=[ROW])))
    result, _ = run(client)
    assert result.rows == [ROW] and result.reason == "finished"
    assert exit_code(result) == 0


def test_several_calls_in_one_reply_run_in_order_and_come_back_in_one_message() -> None:
    browser = StubBrowser()
    client = FakeClient(
        reply(call("goto", url="http://x"), call("read_page")),
        reply(call("finish", results=[ROW])),
    )
    run(client, browser)
    assert browser.calls == ["goto", "read_page"]
    last = client.seen[1][-1]  # what the model saw on step 2
    assert last.role == "user" and [p.function_response.name for p in last.parts] == ["goto", "read_page"]


def test_stops_at_first_finish() -> None:
    browser = StubBrowser()
    client = FakeClient(reply(call("finish", results=[ROW]), call("goto", url="http://x")))
    result, _ = run(client, browser)
    assert result.rows == [ROW] and browser.calls == []


def test_bad_finish_is_sent_back_and_loop_goes_on() -> None:
    client = FakeClient(reply(call("finish", results=[{"site": "only"}])), reply(call("finish", results=[ROW])))
    result, _ = run(client)
    assert result.rows == [ROW]
    assert "ERROR" in str(client.seen[1][-1].parts[0].function_response.response)


def test_no_finish_stops_at_max_steps_with_reason() -> None:
    client = FakeClient(*[reply(call("scroll", direction="down")) for _ in range(3)])
    result, _ = run(client, max_steps=3)
    assert result.rows is None and "MAX_STEPS (3)" in result.reason
    assert len(client.seen) == 3 and exit_code(result) == 1


def test_no_tool_call_sends_pick_a_tool_and_counts_a_step() -> None:
    client = FakeClient(reply(types.Part(text="hello")), reply(call("finish", results=[ROW])))
    result, _ = run(client)
    assert result.rows == [ROW]
    assert client.seen[1][-1].parts[0].text == PICK_A_TOOL
    only_one_step, _ = run(FakeClient(reply(types.Part(text="hello"))), max_steps=1)
    assert only_one_step.rows is None and "MAX_STEPS" in only_one_step.reason


def test_429_twice_then_success() -> None:
    client = FakeClient(api_error(429), api_error(429), reply(call("finish", results=[ROW])))
    result, sleeps = run(client)
    assert result.rows == [ROW]
    assert sleeps == [RETRY_WAIT_S, RETRY_WAIT_S * 2]


def test_429_forever_stops_after_max_retries() -> None:
    client = FakeClient(*[api_error(429) for _ in range(MAX_RETRIES + 1)])
    result, _ = run(client)
    assert result.rows is None and "429" in result.reason and len(client.seen) == MAX_RETRIES + 1


def test_other_api_error_stops_with_clear_message_and_no_retry() -> None:
    client = FakeClient(api_error(400))
    result, sleeps = run(client)
    assert result.rows is None and "model API error 400" in result.reason
    assert len(client.seen) == 1 and sleeps == []


class TimeoutException(Exception):
    """Stands in for the HTTP library's timeout error (matched by class name)."""


def test_timeout_is_retried_then_succeeds() -> None:
    client = FakeClient(TimeoutException("slow"), reply(call("finish", results=[ROW])))
    result, sleeps = run(client)
    assert result.rows == [ROW] and sleeps == [RETRY_WAIT_S]


def test_timeout_forever_stops_with_clear_message() -> None:
    client = FakeClient(*[TimeoutException("slow") for _ in range(MAX_RETRIES + 1)])
    result, _ = run(client)
    assert result.rows is None and "TimeoutException" in result.reason


def test_unexpected_error_is_not_retried_and_does_not_crash() -> None:
    client = FakeClient(ValueError("bug"))
    result, sleeps = run(client)
    assert result.rows is None and "ValueError" in result.reason and sleeps == []


def test_delay_between_model_calls() -> None:
    client = FakeClient(reply(call("scroll", direction="down")), reply(call("finish", results=[ROW])))
    _, sleeps = run(client)
    assert sleeps == [CALL_DELAY_S]


def test_unknown_tool_and_bad_arguments_return_error_text() -> None:
    assert run_tool(StubBrowser(), "delete_everything", {}).startswith("ERROR")
    assert run_tool(StubBrowser(), "goto", {"wrong": 1}).startswith("ERROR")


def test_log_has_history_size_but_not_full_page_text(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    client = FakeClient(reply(call("read_page")), reply(call("finish", results=[ROW])))
    run(client, StubBrowser(page_text="X" * 5000))
    assert caplog.text.count("history:") == 2
    assert "X" * 1000 not in caplog.text
