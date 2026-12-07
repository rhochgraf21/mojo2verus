"""Produce the spec-erased copy of a Mojo file that `mojo build` sees (plan §2, pitfall P33).

Spec decorators and whole `@spec`/`@proof` functions are replaced by spaces; spec statements are
replaced by `pass` padded with spaces. Line and column positions of all remaining code are unchanged,
so `mojo build` diagnostics on the erased copy point at the right place in the original file.
"""

from __future__ import annotations

from .build import BODY_SPEC_CALLS, LOOP_SPEC_CALLS, SPEC_DECORATORS
from .parse import Leaf, NL, parse_source, type_name

STMT_SPEC_CALLS = BODY_SPEC_CALLS | LOOP_SPEC_CALLS


def _real_leaves(n: NL) -> list[Leaf]:
    return [l for l in n.leaves() if l.value and type_name(l) not in ("INDENT", "DEDENT", "NEWLINE", "ENDMARKER")]


def _extent(n: NL) -> tuple[tuple[int, int], tuple[int, int]]:
    leaves = _real_leaves(n)
    first, last = leaves[0], leaves[-1]
    lines = last.value.split("\n")
    if len(lines) == 1:
        end = (last.lineno, last.column + len(last.value))
    else:
        end = (last.lineno + len(lines) - 1, len(lines[-1]))
    return (first.lineno, first.column), end


def _call_name(n: NL) -> str | None:
    if type_name(n) == "power" and isinstance(n.children[0], Leaf) and len(n.children) == 2 \
            and type_name(n.children[1]) == "trailer" and n.children[1].children[0].value == "(":
        return n.children[0].value
    return None


def _deco_name(d: NL) -> str:
    body = d.children[1]
    if isinstance(body, Leaf):
        return body.value
    name = _call_name(body)
    if name:
        return name
    return "".join(l.value for l in body.leaves())


def _is_ghost_assign(n: NL) -> bool:
    if type_name(n) != "expr_stmt" or len(n.children) != 3 or n.children[1].value != "=":
        return False
    return _call_name(n.children[2]) == "ghost"


class _Eraser:
    def __init__(self, src: str):
        self.lines = src.split("\n")

    def blank(self, n: NL, replacement: str = "") -> None:
        (l0, c0), (l1, c1) = _extent(n)
        for ln in range(l0, l1 + 1):
            line = self.lines[ln - 1]
            start = c0 if ln == l0 else 0
            end = c1 if ln == l1 else len(line)
            seg = " " * (end - start)
            if ln == l0 and replacement:
                seg = (replacement + seg[len(replacement):]) if len(seg) >= len(replacement) else replacement
            self.lines[ln - 1] = line[:start] + seg + line[end:]

    def visit(self, n: NL) -> None:
        t = type_name(n)
        if t == "decorated":
            d, target = n.children[0], n.children[1]
            decos = [d] if type_name(d) == "decorator" else [c for c in d.children if type_name(c) == "decorator"]
            names = [_deco_name(x) for x in decos]
            if "spec" in names or "proof" in names:
                self.blank(n, "pass")  # keeps a struct/trait body non-empty when all its methods are specs
                return
            for x, name in zip(decos, names):
                if name in SPEC_DECORATORS:
                    self.blank(x)
            self.visit(target)
            return
        if t == "simple_stmt":
            for c in n.children:
                if _call_name(c) in STMT_SPEC_CALLS or _is_ghost_assign(c):
                    self.blank(c, "pass")
            return
        if isinstance(n, Leaf):
            return
        for c in n.children:
            self.visit(c)


def erase_source(src: str, filename: str = "<input>") -> str:
    tree = parse_source(src, filename)
    e = _Eraser(src)
    e.visit(tree)
    return "\n".join(e.lines)
