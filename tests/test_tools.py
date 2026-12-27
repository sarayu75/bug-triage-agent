from pathlib import Path

from tools import run_tool

REPO = Path(__file__).resolve().parent.parent / "sample_app"


def test_list_files_includes_modules():
    text, is_error = run_tool(REPO, "list_files", {})
    assert not is_error
    assert "auth.py" in text and "utils.py" in text


def test_search_finds_definition():
    text, is_error = run_tool(REPO, "search_code", {"query": "def restock"})
    assert not is_error
    assert text.startswith("inventory.py:")


def test_search_no_matches():
    text, is_error = run_tool(REPO, "search_code", {"query": "zzzz-not-here"})
    assert not is_error and text == "no matches"


def test_read_file_numbers_lines():
    text, is_error = run_tool(REPO, "read_file", {"path": "pricing.py"})
    assert not is_error
    assert text.splitlines()[0].startswith("1: ")


def test_read_file_blocks_path_escape():
    text, is_error = run_tool(REPO, "read_file", {"path": "../agent.py"})
    assert is_error and "escapes" in text


def test_unknown_tool_and_missing_args_return_errors():
    assert run_tool(REPO, "delete_everything", {})[1] is True
    assert run_tool(REPO, "read_file", {})[1] is True
