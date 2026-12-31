"""End-to-end run with a scripted model: the first task is wrong, the agent repairs it."""
import json
from pathlib import Path

from taskforge import pipeline

ROOT = Path(__file__).resolve().parent.parent

FIND = "def get_current_context("
EDITS = [{"path": "src/click/globals.py", "find": "import typing as t\n",
          "replace": "import typing as t\n\n\ndef taskforge_demo():\n    return 42\n"}]
TESTS = """from click.globals import taskforge_demo

def test_value():
    assert taskforge_demo() == 42
"""


def scripted(replies):
    queue = [json.dumps(r) for r in replies]
    return lambda prompt, model=None: queue.pop(0)


def test_repairs_then_scores(tmp_path):
    plan = {"title": "demo", "symbols": ["globals.py:get_current_context"]}
    good = {"instruction": "Add taskforge_demo() returning 42.", "edits": EDITS, "tests": TESTS}
    bad = dict(good, tests=TESTS.replace("== 42", "== 41"))
    pick = {"symbols": ["globals.py:get_current_context"]}
    ask = scripted([plan, bad, good, pick, {"edits": EDITS}])

    state = pipeline.run(ROOT / "click", tmp_path, "demo", ask=ask)

    steps = [h["step"] for h in state["history"]]
    assert any("Attempt 1 failed" in s for s in steps), state
    assert state["status"] == "done", state
    assert state["result"]["score"] == 1.0
    assert "taskforge_demo" in (tmp_path / "solution.patch").read_text()


def test_rejects_after_retry_limit(tmp_path):
    plan = {"title": "demo", "symbols": []}
    useless = {"instruction": "x", "edits": EDITS, "tests": "def test_x():\n    assert True\n"}
    state = pipeline.run(ROOT / "click", tmp_path, "demo",
                         ask=scripted([plan] + [useless] * pipeline.MAX_ATTEMPTS))
    assert state["status"] == "rejected", state
