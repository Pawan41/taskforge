"""Read the repository and apply edits safely."""
import ast
import difflib
from pathlib import Path

SOURCE_DIR = "src/click"
TEST_FILE = "tests/test_taskforge_feature.py"


def _symbols(tree):
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            yield node.name, node
            if isinstance(node, ast.ClassDef):
                for sub in node.body:
                    if isinstance(sub, ast.FunctionDef):
                        yield f"{node.name}.{sub.name}", sub


def outline(root):
    lines = []
    for path in sorted(Path(root, SOURCE_DIR).glob("*.py")):
        names = [name for name, _ in _symbols(ast.parse(path.read_text()))]
        lines.append(f"{path.name}: {', '.join(names)}")
    return "\n".join(lines)


def excerpts(root, wanted, limit=60000):
    """wanted: ['core.py:Option.__init__', ...]"""
    out, size = [], 0
    for item in wanted:
        file, _, name = item.partition(":")
        path = Path(root, SOURCE_DIR, Path(file).name)
        if not path.is_file():
            continue
        text = path.read_text()
        for symbol, node in _symbols(ast.parse(text)):
            if symbol == name:
                first = min([node.lineno] + [d.lineno for d in node.decorator_list])
                block = "".join(text.splitlines(True)[first - 1 : node.end_lineno])
                if size + len(block) <= limit:
                    out.append(f"### {SOURCE_DIR}/{path.name} : {name}\n{block}")
                    size += len(block)
    return "\n".join(out)


def apply_edits(root, edits):
    """Each edit replaces one exact piece of text inside src/click."""
    allowed = Path(root, SOURCE_DIR).resolve()
    if not edits:
        raise ValueError("No edits were given.")
    for edit in edits:
        path = Path(root, edit["path"]).resolve()
        if path.parent != allowed or path.suffix != ".py" or not path.is_file():
            raise ValueError(f"Edits are only allowed in {SOURCE_DIR}: {edit['path']}")
        text = path.read_text()
        count = text.count(edit["find"]) if edit["find"] else 0
        if count != 1:
            raise ValueError(
                f"'find' text must appear exactly once in {edit['path']}, "
                f"but appears {count} times:\n{edit['find'][:300]}"
            )
        path.write_text(text.replace(edit["find"], edit["replace"]))


def diff(before, after):
    out = []
    for new in sorted(Path(after, SOURCE_DIR).glob("*.py")):
        old = Path(before, SOURCE_DIR, new.name)
        out += difflib.unified_diff(
            old.read_text().splitlines(True),
            new.read_text().splitlines(True),
            f"a/{SOURCE_DIR}/{new.name}",
            f"b/{SOURCE_DIR}/{new.name}",
        )
    return "".join(out)
