"""Inventory of Mojo syntax: which constructs of the language reference and the manual the translator accepts.

    .venv/bin/python tools/syntax_inventory.py [-j 4]      # writes docs/SYNTAX-COVERAGE.md

Every ```mojo block of the Mojo language reference and manual (third_party/modular-stdlib/Mojo/docs/site/{reference,
manual}) is one sample, labeled with its page and section heading. A block without `main` is completed: module-level
statements move into a `def main()`, and an empty `main` is added otherwise. A sample counts only when `mojo build`
accepts it, because many blocks are fragments or show errors on purpose. Each counted sample is then translated
(translation only, without compiling or verifying). A section is "supported" when all of its counted samples
translate, "partial" when some do, and "missing" when none do. The first rejection message of each sample is listed,
grouped. Results: out/qa/syntax.jsonl.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "third_party", "modular-stdlib", "Mojo", "docs", "site")
sys.path.insert(0, os.path.join(ROOT, "src"))
from mojo2verus.build import Unsupported  # noqa: E402
from mojo2verus.cli import translate  # noqa: E402
from mojo2verus.parse import MojoSyntaxError  # noqa: E402

MOJO = os.environ.get("MOJO") or os.path.join(ROOT, ".venv", "bin", "mojo")
DECL = re.compile(r"^(@|def |fn |struct |trait |comptime |from |import |alias |#)")


def blocks() -> list[dict]:
    out = []
    for sub in ("reference", "manual"):
        for d, _, files in os.walk(os.path.join(DOCS, sub)):
            for f in sorted(files):
                if not f.endswith((".md", ".mdx")):
                    continue
                path = os.path.join(d, f)
                page = os.path.relpath(path, DOCS).rsplit(".", 1)[0]
                heading, code, inside = page, [], False
                for line in open(path, encoding="utf-8").read().split("\n"):
                    if not inside and re.match(r"^```mojo\b", line):
                        inside, code = True, []
                    elif inside and line.startswith("```"):
                        inside = False
                        out.append({"page": page, "section": heading, "code": "\n".join(code)})
                    elif inside:
                        code.append(line)
                    else:
                        m = re.match(r"^#{2,4}\s+(.*)", line)
                        if m:
                            heading = re.sub(r"[`*]", "", m.group(1)).strip()
    for i, b in enumerate(out):
        b["id"] = i
    return out


def program(code: str) -> str:
    if re.search(r"^(def|fn) main\(", code, re.M):
        return code
    top, body, cont = [], [], False
    for line in code.split("\n"):
        if cont or (line[:1].isspace() and top) or DECL.match(line) or not line.strip():
            top.append(line)
            cont = line.rstrip().endswith(("(", ",", "\\"))
        else:
            body.append("    " + line)
            cont = False
    return "\n".join(top) + "\n\n\ndef main():\n" + ("\n".join(body) if body else "    pass") + "\n"


def one(b: dict) -> dict:
    src = program(b["code"])
    res = {k: b[k] for k in ("id", "page", "section")}
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, f"s{b['id']}.mojo")
        open(path, "w").write(src)
        try:
            p = subprocess.run([MOJO, "build", path, "-o", os.path.join(d, "a.out")], capture_output=True, text=True,
                               timeout=300)
        except subprocess.TimeoutExpired:
            return {**res, "outcome": "mojo-timeout"}
        if p.returncode != 0:
            return {**res, "outcome": "not-a-program"}
        try:
            translate(src, f"syntax/s{b['id']}.mojo", wrapping=True)
            return {**res, "outcome": "accepted"}
        except Unsupported as e:
            return {**res, "outcome": "rejected", "message": str(e).strip().splitlines()[-1]}
        except MojoSyntaxError as e:
            return {**res, "outcome": "rejected", "message": f"parse: {str(e).strip().splitlines()[-1]}"}
        except Exception as e:  # noqa: BLE001 - a crash is a finding
            return {**res, "outcome": "CRASH", "message": f"{type(e).__name__}: {e}"[:300]}


def norm(msg: str) -> str:
    m = re.sub(r"^.*?\.mojo:\d+:\d+: ", "", msg)
    return re.sub(r"\d+", "N", m)[:120]


def report(rs: list[dict]) -> str:
    counted = [r for r in rs if r["outcome"] in ("accepted", "rejected", "CRASH")]
    sections: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in counted:
        sections[(r["page"], r["section"])].append(r)
    status = {}
    for k, v in sections.items():
        ok = sum(r["outcome"] == "accepted" for r in v)
        status[k] = "supported" if ok == len(v) else "missing" if ok == 0 else "partial"
    tot = defaultdict(int)
    for s in status.values():
        tot[s] += 1
    acc = sum(r["outcome"] == "accepted" for r in counted)
    reasons = defaultdict(list)
    for r in counted:
        if r["outcome"] != "accepted":
            reasons[norm(r.get("message", ""))].append(f"{r['page']} § {r['section']}")
    lines = [
        "# Syntax coverage",
        "",
        "Generated by `tools/syntax_inventory.py`: every ```mojo block of the Mojo language reference and manual that",
        "`mojo build` accepts (completed with a `main` when it has none), translated without verification.",
        "",
        f"**{len(counted)} samples** in {len(sections)} sections (of {len(rs)} blocks; the rest are fragments or show",
        f"errors on purpose): **{acc} accepted** ({100 * acc // max(len(counted), 1)}%).",
        f"Sections: {tot['supported']} supported, {tot['partial']} partial, {tot['missing']} missing.",
        "",
        "## Rejection reasons",
        "",
        "| Samples | Reason | Where (first 3) |",
        "|---|---|---|",
    ]
    for msg, where in sorted(reasons.items(), key=lambda x: -len(x[1])):
        lines.append(f"| {len(where)} | {msg.replace('|', '/')} | {'; '.join(where[:3])} |")
    lines += ["", "## Sections", "", "| Page | Section | Samples | Status |", "|---|---|---|---|"]
    for (page, sec), v in sorted(sections.items()):
        ok = sum(r["outcome"] == "accepted" for r in v)
        lines.append(f"| {page} | {sec.replace('|', '/')} | {ok}/{len(v)} | {status[(page, sec)]} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("-j", type=int, default=4)
    a = ap.parse_args()
    bs = blocks()
    out_dir = os.path.join(ROOT, "out", "qa")
    os.makedirs(out_dir, exist_ok=True)
    with ThreadPoolExecutor(a.j) as ex:
        rs = list(ex.map(one, bs))
    with open(os.path.join(out_dir, "syntax.jsonl"), "w") as f:
        for r in rs:
            f.write(json.dumps(r) + "\n")
    open(os.path.join(ROOT, "docs", "SYNTAX-COVERAGE.md"), "w").write(report(rs))
    c = defaultdict(int)
    for r in rs:
        c[r["outcome"]] += 1
    print(f"{len(rs)} blocks: {dict(c)}")


if __name__ == "__main__":
    main()
