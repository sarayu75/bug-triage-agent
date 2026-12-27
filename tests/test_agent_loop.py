from pathlib import Path
from types import SimpleNamespace as NS

from agent import triage

REPO = Path(__file__).resolve().parent.parent / "sample_app"


class FakeClient:
    """Plays back scripted responses so the loop can be tested without an API key."""

    def __init__(self, scripted):
        self.scripted = list(scripted)
        self.calls = []
        self.messages = self

    def create(self, **kwargs):
        # Snapshot the messages: the loop keeps appending to the same list after each call.
        self.calls.append({**kwargs, "messages": list(kwargs["messages"])})
        return self.scripted.pop(0)


def tool_use(block_id, name, **args):
    return NS(type="tool_use", id=block_id, name=name, input=args)


def response(*blocks):
    return NS(content=list(blocks))


def test_loop_runs_tools_then_returns_diagnosis():
    client = FakeClient([
        response(tool_use("1", "search_code", query="restock")),
        response(tool_use("2", "read_file", path="inventory.py")),
        response(tool_use("3", "submit_diagnosis", file="inventory.py", function="restock",
                          root_cause="assigns instead of adds", suggested_fix="use +=")),
    ])
    diagnosis = triage("restock shows wrong count", REPO, client=client)
    assert diagnosis.file == "inventory.py"
    assert diagnosis.function == "restock"
    assert diagnosis.steps == 3
    assert diagnosis.tool_calls == ["search_code", "read_file"]


def test_tool_results_are_sent_back_with_matching_ids():
    client = FakeClient([
        response(tool_use("abc", "list_files")),
        response(tool_use("def", "submit_diagnosis", file="a.py", function="f",
                          root_cause="x", suggested_fix="y")),
    ])
    triage("anything", REPO, client=client)
    second_request_messages = client.calls[1]["messages"]
    tool_result = second_request_messages[-1]["content"][0]
    assert tool_result["type"] == "tool_result"
    assert tool_result["tool_use_id"] == "abc"


def test_returns_none_when_no_diagnosis_is_submitted():
    text_only = response(NS(type="text", text="I am not sure."))
    client = FakeClient([text_only, text_only])
    assert triage("anything", REPO, max_steps=2, client=client) is None


def test_token_usage_is_summed_across_steps():
    usage = lambda i, o: NS(input_tokens=i, output_tokens=o)  # noqa: E731
    client = FakeClient([
        NS(content=[tool_use("1", "list_files")], usage=usage(100, 20)),
        NS(content=[tool_use("2", "submit_diagnosis", file="a.py", function="f",
                             root_cause="x", suggested_fix="y")], usage=usage(150, 30)),
    ])
    diagnosis = triage("anything", REPO, client=client)
    assert diagnosis.input_tokens == 250
    assert diagnosis.output_tokens == 50
    assert diagnosis.seconds >= 0


def test_tool_names_limits_available_tools_but_keeps_submit():
    client = FakeClient([
        response(tool_use("1", "submit_diagnosis", file="a.py", function="f",
                          root_cause="x", suggested_fix="y")),
    ])
    triage("anything", REPO, client=client, tool_names={"list_files", "read_file"})
    offered = {t["name"] for t in client.calls[0]["tools"]}
    assert offered == {"list_files", "read_file", "submit_diagnosis"}