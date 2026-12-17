"""Check the documentation: local links resolve, the files it names exist, and its Mojo examples translate.

  uv run tests/check_docs.py            # needs only the stdlib source (scripts/setup.sh)
  uv run tests/check_docs.py --verify   # also runs `check --diff` on README.md's example (Mojo and Verus)

An example may use definitions from earlier examples of its file. One marked `<!-- excerpt -->` on the line before is
part of a program, and must only parse.
"""

import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from mojo2verus.build import Unsupported  # noqa: E402
from mojo2verus.cli import translate  # noqa: E402
from mojo2verus.parse import MojoSyntaxError, parse_source  # noqa: E402

DOCS = ["README.md", "CONTRIBUTING.md", "TOOLCHAIN.md", "docs/COVERAGE.md", "docs/PROOFS.md", "docs/VALIDATION.md",
        "docs/semantics-facts.md", "tests/qa/README.md", "tests/verus_port/README.md"]
GENERATED = {"docs/STDLIB-COVERAGE.md", "docs/SYNTAX-COVERAGE.md"}  # by tools/, not checked in
BLOCK = re.compile(r"^(<!-- excerpt -->\n)?```(\w*)\n(.*?)^```", re.M | re.S)


def check_paths(doc: str, text: str) -> list[str]:
    problems = []
    for target in re.findall(r"\]\(([^)#\s]+)[^)]*\)", BLOCK.sub("", text)):
        if "://" not in target and re.search(r"\.\w+$", target) \
                and not os.path.exists(os.path.join(ROOT, os.path.dirname(doc), target)):
            problems.append(f"{doc}: broken link {target}")
    for path in sorted(set(re.findall(r"(?<![\w/.])(?:docs|scripts|src|tests|tools)/[\w/.-]+\.(?:py|sh|md|mojo)\b", text))):
        if path not in GENERATED and not os.path.exists(os.path.join(ROOT, path)):
            problems.append(f"{doc}: {path} does not exist")
    return problems


def check_examples(doc: str, text: str) -> tuple[int, list[str]]:
    count, problems = 0, []
    defined: dict[str, str] = {}  # name -> the latest earlier example defining it
    for m in BLOCK.finditer(text):
        excerpt, lang, code = m.groups()
        if lang != "mojo":
            continue
        count += 1
        where = f"{doc}:{text[:m.start()].count(chr(10)) + 1}"
        program = code
        try:
            if excerpt:
                parse_source(code, where)
                continue
            while True:
                try:
                    translate(program, where)
                    break
                except Unsupported as ex:
                    missing = re.search(r"unknown function `(\w+)`", str(ex))
                    earlier = defined.get(missing.group(1)) if missing else None
                    if earlier is None or earlier in program:
                        raise
                    program = earlier + "\n\n" + program
        except (MojoSyntaxError, Unsupported) as ex:
            problems.append(f"{where}: {ex}")
        for name in re.findall(r"^(?:def|struct) (\w+)", code, re.M):
            defined[name] = program
    return count, problems


def verify_readme() -> list[str]:
    text = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
    code = next(m.group(3) for m in BLOCK.finditer(text) if m.group(2) == "mojo")
    out = os.path.join(ROOT, "out", "docs")
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "readme.mojo")
    with open(path, "w", encoding="utf-8") as f:
        f.write(code + "\n\ndef main():\n    print(sum_to(10))\n")
    p = subprocess.run([sys.executable, "-m", "mojo2verus", "check", path, "--diff", "--out", out],
                       capture_output=True, text=True, cwd=ROOT,
                       env={**os.environ, "PYTHONPATH": os.path.join(ROOT, "src")})
    return [] if p.returncode == 0 else [f"README.md: its example does not verify:\n{p.stdout}{p.stderr}"]


def main() -> int:
    args = sys.argv[1:]
    if args not in ([], ["--verify"]):
        print(__doc__, file=sys.stderr)
        return 2
    count, problems = 0, []
    for doc in DOCS:
        text = open(os.path.join(ROOT, doc), encoding="utf-8").read()
        problems += check_paths(doc, text)
        if doc in ("README.md", "docs/PROOFS.md"):
            n, bad = check_examples(doc, text)
            count += n
            problems += bad
    if args:
        problems += verify_readme()
    for p in problems:
        print(f"FAIL {p}")
    print(f"{len(DOCS)} documents, {count} Mojo examples, {len(problems)} problems")
    return int(bool(problems) or not count)


if __name__ == "__main__":
    sys.exit(main())
