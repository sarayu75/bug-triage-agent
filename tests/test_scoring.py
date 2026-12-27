import json
from pathlib import Path

from agent import Diagnosis
from run_evals import norm_file, norm_function, score

ROOT = Path(__file__).resolve().parent.parent


def diag(file, function):
    return Diagnosis(file=file, function=function, root_cause="", suggested_fix="", steps=1)


def test_normalization():
    assert norm_function("inventory.restock()") == "restock"
    assert norm_file("sample_app/auth.py") == "auth.py"


def test_score_success_and_partial():
    case = {"expected_file": "auth.py", "expected_function": "can_edit"}
    assert score(case, diag("sample_app/auth.py", "can_edit()"))["success"]
    partial = score(case, diag("auth.py", "has_role"))
    assert partial["file_ok"] and not partial["function_ok"] and not partial["success"]
    assert not score(case, None)["success"]


def test_every_case_points_at_a_real_function():
    cases = json.loads((ROOT / "evals" / "cases.json").read_text())
    for case in cases:
        source = (ROOT / "sample_app" / case["expected_file"]).read_text()
        assert f"def {case['expected_function']}(" in source, case["id"]
