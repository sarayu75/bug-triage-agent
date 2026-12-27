"""Tools the agent can call. Every path is sandboxed to the target repository."""
from pathlib import Path

MAX_READ_CHARS = 8000
MAX_SEARCH_RESULTS = 30
SOURCE_SUFFIXES = {".py"}

TOOL_SCHEMAS = [
    {
        "name": "list_files",
        "description": "List every source file in the repository as relative paths.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "search_code",
        "description": (
            "Case-insensitive substring search across the repository. "
            "Returns matching lines formatted as 'path:line: text'."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "Text to search for."}},
            "required": ["query"],
        },
    },
    {
        "name": "read_file",
        "description": "Read one file by relative path. Lines are numbered.",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Relative path, e.g. 'auth.py'."}},
            "required": ["path"],
        },
    },
    {
        "name": "submit_diagnosis",
        "description": (
            "Submit your final diagnosis. Call this exactly once, after you have read "
            "the code that causes the bug."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "file": {"type": "string", "description": "Relative path of the file containing the bug."},
                "function": {"type": "string", "description": "Name of the function containing the bug."},
                "root_cause": {"type": "string", "description": "One or two sentences on why the bug happens."},
                "suggested_fix": {"type": "string", "description": "The change that would fix it."},
            },
            "required": ["file", "function", "root_cause", "suggested_fix"],
        },
    },
]


def _resolve(root, rel):
    """Resolve rel inside root; refuse anything that escapes the repository."""
    root = Path(root).resolve()
    path = (root / rel).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"path escapes repository: {rel}")
    return path


def _source_files(root):
    root = Path(root).resolve()
    return sorted(
        p for p in root.rglob("*")
        if p.is_file() and p.suffix in SOURCE_SUFFIXES and "__pycache__" not in p.parts
    )


def list_files(root):
    root = Path(root).resolve()
    names = [str(p.relative_to(root)) for p in _source_files(root)]
    return "\n".join(names) or "(no files)"


def search_code(root, query):
    if not query.strip():
        raise ValueError("query is empty")
    root = Path(root).resolve()
    needle = query.lower()
    hits = []
    for path in _source_files(root):
        for number, line in enumerate(path.read_text().splitlines(), start=1):
            if needle in line.lower():
                hits.append(f"{path.relative_to(root)}:{number}: {line.strip()}")
                if len(hits) >= MAX_SEARCH_RESULTS:
                    return "\n".join(hits) + "\n(truncated)"
    return "\n".join(hits) or "no matches"


def read_file(root, path):
    target = _resolve(root, path)
    if not target.is_file():
        raise ValueError(f"not a file: {path}")
    numbered = "\n".join(f"{i}: {line}" for i, line in enumerate(target.read_text().splitlines(), start=1))
    if len(numbered) > MAX_READ_CHARS:
        numbered = numbered[:MAX_READ_CHARS] + "\n(truncated)"
    return numbered


def run_tool(root, name, args):
    """Run one tool. Returns (text, is_error) so errors go back to the model instead of crashing."""
    try:
        if name == "list_files":
            return list_files(root), False
        if name == "search_code":
            return search_code(root, args["query"]), False
        if name == "read_file":
            return read_file(root, args["path"]), False
        return f"unknown tool: {name}", True
    except (KeyError, ValueError, OSError) as err:
        return f"error: {err}", True
