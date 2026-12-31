"""The agent: generate a task, check it, repair it, then score a model."""
import json
import shutil
import tempfile
from pathlib import Path

from . import llm, repo
from .sandbox import run_tests

MAX_ATTEMPTS = 3

PLAN = """You are designing a NEW feature for the Python library click.
It must not already exist. It must be a feature, not a bug fix or a security exploit.
Idea to use: {idea}

Modules and symbols:
{outline}

Reply with JSON only:
{{"title": "...", "symbols": ["core.py:Option.__init__", "..."]}}
"symbols" lists the code you need to read."""

BUILD = """Create a coding task for the click feature "{title}".

Relevant code:
{code}

Reply with JSON only:
{{"instruction": "complete requirement in markdown, naming every public parameter and the exact error behaviour",
 "edits": [{{"path": "src/click/core.py", "find": "exact existing text, unique in the file", "replace": "new text"}}],
 "tests": "full pytest file"}}
Rules: every test must FAIL without your edits and PASS with them. Test only behaviour
stated in the instruction. Do not use the network."""

REPAIR = """Your task failed a check: {problem}

Test output:
{output}

Your previous answer:
{previous}

Relevant code (original, before any edits):
{code}

Fix the cause. Reply with the complete corrected JSON in the same format."""

PICK = """Implement this requirement in the click library.

{instruction}

Modules and symbols:
{outline}

Reply with JSON only: {{"symbols": ["core.py:Option.__init__"]}} listing the code you need to read."""

SOLVE = """Implement this requirement in the click library.

{instruction}

Relevant code:
{code}

Reply with JSON only:
{{"edits": [{{"path": "src/click/core.py", "find": "exact existing text, unique in the file", "replace": "new text"}}]}}"""


def _copy(base, dest):
    shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(base, dest, ignore=shutil.ignore_patterns(".git", "__pycache__"))


def check(base, tmp, task):
    """Return (problem, output). problem is None when the task is valid."""
    without = Path(tmp, "without")
    _copy(base, without)
    Path(without, repo.TEST_FILE).write_text(task["tests"])
    result = run_tests(without, [repo.TEST_FILE])
    if result.passed or not result.failed:
        return "New tests must all fail without the solution.", result.output

    solved = Path(tmp, "solved")
    _copy(base, solved)
    repo.apply_edits(solved, task["edits"])
    Path(solved, repo.TEST_FILE).write_text(task["tests"])
    result = run_tests(solved, [repo.TEST_FILE])
    if not result.green:
        return "New tests must pass with the solution.", result.output
    result = run_tests(solved, ["tests", f"--ignore={repo.TEST_FILE}"])
    if not result.green:
        return "The solution broke existing tests.", result.output
    return None, ""


def score(base, tmp, task, ask, model=None):
    wanted = llm.parse_json(ask(PICK.format(
        instruction=task["instruction"], outline=repo.outline(base)), model))["symbols"]
    answer = llm.parse_json(ask(SOLVE.format(
        instruction=task["instruction"], code=repo.excerpts(base, wanted)), model))
    work = Path(tmp, "model")
    _copy(base, work)
    try:
        repo.apply_edits(work, answer["edits"])
    except (ValueError, KeyError) as error:
        return {"score": 0.0, "note": f"Edits could not be applied: {error}"}
    Path(work, repo.TEST_FILE).write_text(task["tests"])
    existing = run_tests(work, ["tests", f"--ignore={repo.TEST_FILE}"])
    feature = run_tests(work, [repo.TEST_FILE])
    if not existing.green:
        return {"score": 0.0, "note": "The model broke existing tests."}
    value = feature.passed / feature.total if feature.total else 0.0
    return {"score": round(value, 2), "note": f"{feature.passed} of {feature.total} new tests passed."}


def run(base, out, idea, ask=llm.ask, log=None, model=None):
    base, out = Path(base).resolve(), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    state = {"status": "running", "history": []}

    def note(message, detail=""):
        state["history"].append({"step": message, "detail": detail[-1500:]})
        (out / "run.json").write_text(json.dumps(state, indent=2))
        if log:
            log(message)

    try:
        with tempfile.TemporaryDirectory() as tmp:
            note("Checking that the repository's own tests pass")
            clean = Path(tmp, "clean")
            _copy(base, clean)
            result = run_tests(clean, ["tests"])
            if not result.green:
                raise RuntimeError("Existing tests fail before any change:\n" + result.output)

            note("Reading the repository and planning a feature")
            plan = llm.parse_json(ask(PLAN.format(idea=idea, outline=repo.outline(base))))
            code = repo.excerpts(base, plan["symbols"])
            prompt = BUILD.format(title=plan["title"], code=code)

            for attempt in range(1, MAX_ATTEMPTS + 1):
                note(f"Attempt {attempt}: writing the task")
                reply = ask(prompt)
                try:
                    task = llm.parse_json(reply)
                    note(f"Attempt {attempt}: running tests")
                    problem, output = check(base, tmp, task)
                except (ValueError, KeyError, TypeError) as error:
                    problem, output = "The answer could not be used.", str(error)
                if problem is None:
                    break
                note(f"Attempt {attempt} failed: {problem}", output)
                prompt = REPAIR.format(problem=problem, output=output, previous=reply, code=code)
            else:
                state["status"] = "rejected"
                note("Task rejected: retry limit reached")
                return state

            note("Task accepted")
            (out / "instruction.md").write_text(task["instruction"])
            (out / "solution.patch").write_text(repo.diff(base, Path(tmp, "solved")))
            (out / "test_feature.py").write_text(task["tests"])
            state["instruction"] = task["instruction"]
            note("Asking the model to solve the task")
            state["result"] = score(base, tmp, task, ask, model)
            state["status"] = "done"
            note("Finished")
    except Exception as error:  # show the reason on the web page
        state["status"] = "error"
        note("Stopped with an error", str(error))
    return state
