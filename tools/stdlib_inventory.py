"""Inventory of the Mojo standard library's public API, and how much of it the translator models.

    .venv/bin/python tools/stdlib_inventory.py [--json out.json]     # writes docs/STDLIB-COVERAGE.md

Reads the vendored stdlib (third_party/modular-stdlib/Mojo/stdlib/std, tag mojo/v1.2.0; see docs/COVERAGE.md
for how to fetch it). An API is a public module-level struct, trait, function or `comptime` alias, or a public method
of a public struct or trait. Overloads of one name count as one API. "Public" means that neither the name nor any
module on its path starts with `_` (dunder methods such as `__add__` are public). The status of each API comes from
`mojo2verus.stdlib_model.MODEL`.
"""
import argparse
import functools
import json
import os
import re
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STD = os.path.join(ROOT, "third_party", "modular-stdlib", "Mojo", "stdlib", "std")
sys.path.insert(0, os.path.join(ROOT, "src"))
from mojo2verus.ast import FuncDef  # noqa: E402
from mojo2verus.build import Unsupported, build_module  # noqa: E402
from mojo2verus.parse import MojoSyntaxError  # noqa: E402
from mojo2verus.stdlib_model import MODEL, OPAQUE_PACKAGES, status_of  # noqa: E402
from mojo2verus.emit import Emitter  # noqa: E402
from mojo2verus.stdlib_names import signatures, struct_source  # noqa: E402

VARIADIC_SIG = Emitter.VARIADIC_SIG

STATUSES = ("precise", "run-only", "opaque", "probed", "opaque-sig", "untested", "missing")

TOP = re.compile(r"^(struct|trait|def|fn|comptime)\s+([A-Za-z_][A-Za-z_0-9]*)")


def public(name: str) -> bool:
    return not name.startswith("_") or (name.startswith("__") and name.endswith("__"))


def modules() -> list[tuple[str, str]]:
    out = []
    for d, dirs, files in os.walk(STD):
        dirs[:] = sorted(x for x in dirs if not x.startswith("_"))
        for f in sorted(files):
            if not f.endswith(".mojo") or (f.startswith("_") and f != "__init__.mojo"):
                continue
            rel = os.path.relpath(os.path.join(d, f), STD)[:-5].replace(os.sep, ".")
            out.append((rel.removesuffix(".__init__"), os.path.join(d, f)))
    return out


def scan(path: str) -> list[tuple[str, str, str]]:
    """(kind, owner, name) for every public declaration of one file; owner is "" at module level."""
    found = []
    owner, owner_public = "", False
    in_doc = False
    for line in open(path, encoding="utf-8").read().split("\n"):
        if line.count('"""') % 2 == 1:
            in_doc = not in_doc
            continue
        if in_doc:
            continue
        m = TOP.match(line)
        if m:
            kind, name = m.groups()
            kind = "function" if kind in ("def", "fn") else kind
            if kind in ("struct", "trait"):
                owner, owner_public = name, not name.startswith("_")
            else:
                owner = ""
            if not name.startswith("_"):
                found.append((kind, "", name))
            continue
        if line and not line[0].isspace() and not line.startswith(("@", "#", ")", "]")):
            owner = ""  # any other module-level statement ends the struct
        m = re.match(r"^    (def|fn|comptime)\s+([A-Za-z_][A-Za-z_0-9]*)", line)
        if m and owner and owner_public and public(m.group(2)):
            found.append(("method" if m.group(1) != "comptime" else "member alias", owner, m.group(2)))
    return found


def inventory() -> list[dict]:
    apis: dict[tuple[str, str, str], dict] = {}
    for mod, path in modules():
        for kind, owner, name in scan(path):
            key = (mod, owner, name)
            if key not in apis:
                qual = ".".join(x for x in (mod, owner, name) if x)
                apis[key] = {"module": mod, "owner": owner, "name": name, "kind": kind, "qual": qual,
                             "overloads": 0, "status": status_of(mod, owner, name)}
            apis[key]["overloads"] += 1
    for a in apis.values():
        if a["status"] != "missing":
            continue
        if a["kind"] == "function" and not a["owner"] and opaque_ok(a["module"], a["name"]):
            a["status"] = "opaque"
        elif a["kind"] == "method" and status_of(a["module"], "", a["owner"]) != "precise" \
                and a["name"] in opaque_methods(a["module"], a["owner"]):
            # a type the translator models precisely (List, String, ...) is never opaque: its unmodeled methods
            # are rejected
            a["status"] = "opaque"
    # methods of List/Dict/Set/Optional/String without a model: the opaque fallback accepts the ones whose
    # signature takes and returns plain values (Emitter.opaque_method); approximated here from the signature text
    fallback = {"collections.list": "List", "collections.dict": "Dict", "collections.set": "Set",
                "collections.optional": "Optional", "collections.string.string": "String"}
    for a in apis.values():
        if a["status"] == "missing" and a["kind"] == "method" and fallback.get(a["module"]) == a["owner"]:
            srcs = struct_source("std." + a["module"], a["owner"])
            if srcs is None:
                continue
            sigs = [m for m in srcs[1] if re.match(rf"\s*(?:def|fn)\s+{re.escape(a['name'])}\b", m)]
            def plain(sig: str) -> bool:
                head = sig.split(")", 1)[0]
                return not re.search(r"\b(ref|out|deinit)\s+self\b|\bref\b|Span|Pointer|origin|Origin|\*\w", sig) \
                    and "staticmethod" not in sig and "self" in head
            if sigs and any(plain(x) for x in sigs):
                a["status"] = "opaque"
    # measured status (tools/api_evidence.py): what programs checked by a gate actually use
    ev_path = os.path.join(ROOT, "docs", "api_evidence.json")
    ev = json.load(open(ev_path))["apis"] if os.path.exists(ev_path) else {}
    for a in apis.values():
        e = ev.get(a["qual"])
        a["evidence"] = e["programs"] if e else []
        if e:
            a["status"] = e["tier"]
        elif a["status"] == "precise":
            a["status"] = "untested"  # listed as modeled in stdlib_model.MODEL, but no checked program uses it
        elif a["status"] == "opaque":
            a["status"] = "opaque-sig"  # the opaque layer accepts its signature; no checked program uses it
    # per-API probes (tools/api_probe.py): a small program using the API that `mojo build` accepts, translated.
    # A measured result replaces the estimate from the signature (an estimate the probe refutes becomes missing).
    pr_path = os.path.join(ROOT, "docs", "api_probes.json")
    probes = json.load(open(pr_path)) if os.path.exists(pr_path) else {}
    for a in apis.values():
        r = probes.get(a["qual"])
        if r is None or a["status"] in ("precise", "run-only", "opaque"):
            continue
        if r["status"] in ("translates", "translates-unlogged"):
            a["status"], a["probe"] = "probed", r.get("tier") or "accepted"
        elif r["status"] == "rejected":
            a["status"], a["probe"] = "missing", "rejected: " + re.sub(r"^.*?\d+:\d+: ", "", r.get("message", ""))[:120]
    return sorted(apis.values(), key=lambda a: (a["module"], a["owner"], a["name"]))


@functools.lru_cache(maxsize=None)
def opaque_methods(module: str, owner: str) -> frozenset:
    """The methods the opaque layer gives an opaque type (Phase C, step 2, `Emitter.opaque_struct`): public ones
    whose every overload parses (an unreadable variadic overload is left out), with no `ref`/`deinit` receiver
    and no `ref`/`out`/`deinit` parameter."""
    if module.startswith(("memory", "atomic")):
        return frozenset()  # pointer types are never opaque values
    src = struct_source(f"std.{module}", owner)
    if src is None:
        return frozenset()
    header, methods, comptimes = src
    try:
        build_module(header + "\n" + "\n".join(comptimes or ["    pass"]) + "\n", "<std>")
    except Exception:  # noqa: BLE001
        return frozenset()
    ok: dict[str, bool] = {}
    for ms in methods:
        m = re.match(r"\s*(?:def|fn)\s+(\w+)", ms)
        if m is None:
            continue
        try:
            fd = build_module("struct M2vSkeleton:\n" + ms + "\n        ...\n", "<std>").decls[0].methods[0]
        except Exception:  # noqa: BLE001 - any text the front end cannot read
            if not VARIADIC_SIG.search(ms):
                ok[m.group(1)] = False
            continue
        good = fd.self_convention not in ("ref", "deinit") and not fd.captures and not fd.is_async \
            and not any(p.convention in ("ref", "out", "deinit") for p in fd.params)
        ok[m.group(1)] = ok.get(m.group(1), True) and good
    return frozenset(n for n, v in ok.items() if v)


def opaque_ok(module: str, name: str) -> bool:
    """A module-level function the opaque layer accepts (Phase C, `Emitter.opaque_function`): some overload's
    signature parses, with no `ref`/`out`/`deinit` parameter. Whether a given call instantiates also depends on
    its argument types (pointers and spans are rejected there)."""
    for src in signatures(f"std.{module}", name):
        try:
            m = build_module(src, "<std>")
        except Exception:  # noqa: BLE001
            continue
        d = m.decls[0] if len(m.decls) == 1 else None
        if isinstance(d, FuncDef) and not d.captures and not d.is_async \
                and not any(p.convention in ("ref", "out", "deinit") for p in d.params):
            return True
    return False


def report(apis: list[dict]) -> str:
    by_pkg: dict[str, list[dict]] = defaultdict(list)
    for a in apis:
        by_pkg[a["module"].split(".")[0]].append(a)
    total = defaultdict(int)
    for a in apis:
        total[a["status"]] += 1
    lines = [
        "# Standard library coverage",
        "",
        "Generated by `tools/stdlib_inventory.py` from the Mojo 1.2.0 stdlib source (tag `mojo/v1.2.0`). Do not edit by",
        "hand: run `tools/api_evidence.py`, then this tool.",
        "",
        "To fetch the source (Apache 2.0 with LLVM exceptions; only `Mojo/stdlib`, no MAX code):",
        "```",
        "git clone --depth 1 --branch mojo/v1.2.0 --filter=blob:none --sparse https://github.com/modular/modular \\",
        "    third_party/modular-stdlib && git -C third_party/modular-stdlib sparse-checkout set Mojo/stdlib",
        "```",
        "",
        "**How the status is measured.** `tools/api_evidence.py` translates every regression test in `tests/pass` and",
        "`tests/diff` and every manual example that `tests/qa/realworld_expect.json` expects to match or be not",
        "comparable; the translator logs each stdlib API it translates and at which level (`src/mojo2verus/apilog.py`).",
        "Those programs are checked by gates (`tests/run_tests.py`: they verify, or fail only where they must, and match",
        "`mojo run`; `realworld.py --check`), so a status below comes from a program whose behavior is tested. The",
        "programs are listed per API in `docs/api_evidence.json`.",
        "",
        "**Status:**",
        "- **precise:** used by a checked program, modeled with a specification; proofs reason about it",
        "- **run-only:** used by a checked program; runs like Mojo, but a program using it never verifies",
        "- **opaque:** used by a checked program; proofs assume nothing about its result (and `mut` arguments)",
        "- **opaque-sig:** no checked program uses it, but the opaque layer accepts its signature (Phase C), so it",
        "  translates as opaque",
        "- **probed:** no checked program uses it, but a small program using it (`tools/api_probe.py`, written from",
        "  its signature; `mojo build` accepts it) translates; the level it translated at is in the table",
        "- **untested:** listed as modeled in `src/mojo2verus/stdlib_model.py`, but no checked program uses it",
        "- **missing:** rejected by the translator today (as far as these programs show: an API no test uses is",
        "  counted missing unless the opaque layer accepts its signature)",
        "",
        f"**{len(apis)} public APIs:** " + ", ".join(f"{total[s]} {s}" for s in STATUSES),
        "",
        "| Package | APIs | " + " | ".join(STATUSES) + " | target tier |",
        "|---|---|" + "---|" * len(STATUSES) + "---|",
    ]
    for pkg in sorted(by_pkg):
        c = defaultdict(int)
        for a in by_pkg[pkg]:
            c[a["status"]] += 1
        tier = "opaque" if pkg in OPAQUE_PACKAGES else "precise (integer parts); opaque (float parts)" \
            if pkg in ("math", "simd", "builtin", "complex") else "precise"
        lines.append(f"| `{pkg}` | {len(by_pkg[pkg])} | " + " | ".join(str(c[s]) for s in STATUSES) + f" | {tier} |")
    lines += ["", "## Every API", ""]
    for pkg in sorted(by_pkg):
        lines += [f"### `{pkg}`", "", "| API | kind | overloads | status | used by (first) |", "|---|---|---|---|---|"]
        for a in by_pkg[pkg]:
            used = f"`{a['evidence'][0]}`" + (f" (+{len(a['evidence']) - 1})" if len(a["evidence"]) > 1 else "") \
                if a["evidence"] else ""
            st = a["status"] + (f" ({a['probe']})" if a.get("probe") else "")
            lines.append(f"| `{a['qual']}` | {a['kind']} | {a['overloads']} | {st} | {used} |")
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    a = ap.parse_args()
    if not os.path.isdir(STD):
        sys.exit(f"stdlib source not found at {STD}: see the fetch command in docs/COVERAGE.md")
    apis = inventory()
    open(os.path.join(ROOT, "docs", "STDLIB-COVERAGE.md"), "w").write(report(apis))
    if a.json:
        json.dump(apis, open(a.json, "w"), indent=1)
    c = defaultdict(int)
    for x in apis:
        c[x["status"]] += 1
    print(f"{len(apis)} APIs: {dict(c)}; unmatched MODEL entries: "
          f"{sorted(set(MODEL) - {x['qual'] for x in apis})[:20]}")


if __name__ == "__main__":
    main()
