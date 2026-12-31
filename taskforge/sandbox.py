"""Run pytest on AI-written code. Docker by default, with no network access."""
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

IMAGE = "taskforge-sandbox"


@dataclass
class Result:
    total: int
    passed: int
    failed: int
    output: str

    @property
    def green(self):
        return self.failed == 0 and self.passed > 0


def run_tests(workdir, targets):
    workdir = Path(workdir).resolve()
    report = workdir / "report.xml"
    report.unlink(missing_ok=True)
    pytest = ["-m", "pytest", "-q", "-p", "no:cacheprovider", *targets]

    if os.environ.get("TASKFORGE_SANDBOX") == "local":
        # Development only: AI-written code runs directly on your machine.
        cmd = [os.environ.get("TASKFORGE_PYTHON", sys.executable), *pytest,
               f"--junitxml={report}"]
        env = {"PATH": os.environ["PATH"], "PYTHONPATH": str(workdir / "src")}
    else:
        cmd = ["docker", "run", "--rm", "--network", "none", "--memory", "512m",
               "--cpus", "1", "--pids-limit", "256",
               "--user", f"{os.getuid()}:{os.getgid()}",
               "-v", f"{workdir}:/work", "-w", "/work", "-e", "PYTHONPATH=/work/src",
               IMAGE, "timeout", "120", "python", *pytest,
               "--junitxml=/work/report.xml"]
        env = None

    try:
        proc = subprocess.run(cmd, cwd=workdir, env=env, capture_output=True,
                              text=True, timeout=180)
        output = (proc.stdout + proc.stderr)[-4000:]
        code = proc.returncode
    except subprocess.TimeoutExpired:
        return Result(0, 0, 1, "Tests timed out.")

    if code in (125, 126, 127):
        raise RuntimeError("The sandbox could not start:\n" + output)
    if not report.is_file():
        return Result(0, 0, 1, output)

    cases = list(ET.parse(report).getroot().iter("testcase"))
    failed = sum(1 for c in cases if c.find("failure") is not None or c.find("error") is not None)
    skipped = sum(1 for c in cases if c.find("skipped") is not None)
    if code != 0 and failed == 0:
        failed = 1
    return Result(len(cases), max(len(cases) - failed - skipped, 0), failed, output)
