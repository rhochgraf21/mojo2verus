"""Conformance of the precise stdlib models (Phase D): random-input programs per API family, Mojo against the
translation.

    .venv/bin/python tests/qa/conformance.py [-n 20] [-j 4] [--seed 0] [family ...]

Each family template draws inputs (integers including the bounds of their type, short Lists, string literals from a
small alphabet), calls the modeled APIs and prints every result. Each program goes through `fuzz.check_source`
(translate with --wrapping, compile, compare stdout and exit code with `mojo run`). The outcome must be `match`, or
`not-comparable` for an API whose run stops at an unreproduced message. Any `DIVERGE` is a model bug.
Results: out/qa/conformance.jsonl, work files of failing programs in out/qa/conformance/.
"""
import argparse
import json
import os
import random
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fuzz  # noqa: E402

ROOT = fuzz.ROOT
OUT = os.path.join(ROOT, "out", "qa", "conformance")
RESULTS = os.path.join(ROOT, "out", "qa", "conformance.jsonl")
INT_EDGES = [0, 1, -1, 2, 7, -8, 100, 2**31 - 1, -2**31, 2**63 - 1, -2**63]


def an_int(r: random.Random) -> int:
    return r.choice(INT_EDGES) if r.random() < 0.3 else r.randint(-50, 50)


def int_list(r: random.Random, n: int = 5) -> str:
    return "[" + ", ".join(str(an_int(r)) for _ in range(r.randint(0, n))) + "]"


def bool_list(r: random.Random, n: int = 5) -> str:
    return "[" + ", ".join(r.choice(["True", "False"]) for _ in range(r.randint(0, n))) + "]"


def testing(r: random.Random) -> str:
    """assert_* raise exactly when the check fails; assert_raises swallows exactly a raise."""
    lines = ["from std.testing import assert_equal, assert_not_equal, assert_true, assert_false, assert_raises",
             "", "", "def main() raises:"]
    for k in range(r.randint(3, 8)):
        a, b = an_int(r), r.choice([an_int(r), None])
        b = a if b is None else b
        call = r.choice([f"assert_equal({a}, {b})", f"assert_not_equal({a}, {b})", f"assert_true({a} < {b})",
                         f"assert_false({a} < {b})", f'assert_equal(String("{a}"), "{b}")'])
        if r.random() < 0.5:
            lines += [f"    with assert_raises():", f"        {call}", f'    print("raised {k}")']
        else:
            lines += ["    try:", f"        {call}", f'        print("passed {k}")', "    except:",
                      f'        print("failed {k}")']
    return "\n".join(lines) + "\n"


def any_all_swap(r: random.Random) -> str:
    """any/all of a List[Bool]; swap of two variables."""
    lines = ["def main():"]
    for k in range(r.randint(2, 5)):
        lines += [f"    var b{k}: List[Bool] = {bool_list(r)}", f"    print(any(b{k}), all(b{k}))"]
    a, b = an_int(r), an_int(r)
    lines += [f"    var x = {a}", f"    var y = {b}", "    swap(x, y)", "    print(x, y)"]
    return "\n".join(lines) + "\n"


def enumerate_zip(r: random.Random) -> str:
    """for i, x in enumerate(xs) / for a, b in zip(xs, ys): order, indices, the shorter length."""
    return "\n".join([
        "def main():",
        f"    var xs: List[Int] = {int_list(r)}",
        f"    var ys: List[Int] = {int_list(r)}",
        "    for i, x in enumerate(xs):",
        "        print(i, x)",
        "    for a, b in zip(xs, ys):",
        "        print(a, b)",
    ]) + "\n"


def mojo_str(b: str) -> str:
    """A Mojo string literal for an ASCII string."""
    return '"' + "".join({"\\": "\\\\", '"': '\\"', "\n": "\\n", "\t": "\\t"}.get(c, c) for c in b) + '"'


def atol_input(r: random.Random) -> str:
    """Strings near atol's edges: signs, underscores, POSIX whitespace, letters, values at the Int bounds."""
    k = r.random()
    if k < 0.3:
        v = r.choice([2**63 - 1, 2**63, -2**63, -2**63 - 1, 10**19, 0, r.randint(-10**6, 10**6)])
        body = str(abs(v))
        if r.random() < 0.3 and len(body) > 1:
            i = r.randint(1, len(body) - 1)
            body = body[:i] + "_" + body[i:]
        sign = "-" if v < 0 else r.choice(["", "", "+"])
        return r.choice(["", " ", "\t"]) + sign + body + r.choice(["", " ", "\n"])
    return "".join(r.choice(" \t_+-0123456789a") for _ in range(r.randint(0, 6)))


def strings(r: random.Random) -> str:
    """atol / Int(String) (accepting exactly when Mojo does, Mojo's message otherwise), removeprefix/removesuffix,
    `*`, ascii_ljust/rjust/center, is_ascii_digit, ordering."""
    lines = ["def parse(s: String):", "    try:", '        print(atol(s))', "    except e:", '        print("raises", e)',
             "", "", "def main():"]
    word = lambda: "".join(r.choice("ab1") for _ in range(r.randint(0, 3)))
    for _ in range(r.randint(3, 6)):
        lines.append(f"    parse({mojo_str(atol_input(r))})")
    for k in range(r.randint(2, 4)):
        a, b = mojo_str(word()), mojo_str(word())
        w, n = r.randint(-2, 7), r.randint(-2, 3)
        f = mojo_str(r.choice("*- 0"))
        lines += [f"    var s{k} = String({a})",
                  f'    print("[" + s{k}.removeprefix({b}) + "]", "[" + s{k}.removesuffix({b}) + "]", '
                  f'"[" + s{k} * {n} + "]")',
                  f'    print("[" + s{k}.ascii_ljust({w}, {f}) + "]", "[" + s{k}.ascii_rjust({w}) + "]", '
                  f'"[" + s{k}.ascii_center({w}, {f}) + "]")',
                  f"    print(s{k}.is_ascii_digit(), s{k} < String({b}), s{k} >= String({b}))"]
    return "\n".join(lines) + "\n"


BIT_FNS = ["count_leading_zeros", "count_trailing_zeros", "pop_count", "bit_not", "bit_width", "log2_floor", "log2_ceil",
           "next_power_of_two", "prev_power_of_two"]
BIT_TYPES = {"Int": (-2**63, 2**63 - 1), "UInt8": (0, 255), "Int8": (-128, 127), "UInt16": (0, 2**16 - 1),
             "Int32": (-2**31, 2**31 - 1), "UInt64": (0, 2**64 - 1)}


def bits(r: random.Random) -> str:
    """std.bit on integer scalars of several widths (with --wrapping, Mojo's wrap-around included)."""
    lines = ["from std.bit import " + ", ".join(BIT_FNS), "", ""]
    for t in BIT_TYPES:
        lines += [f"def show_{t}(x: {t}):", "    print(x, " + ", ".join(f"{f}(x)" for f in BIT_FNS) + ")", "", ""]
    lines.append("def main():")
    for _ in range(r.randint(4, 8)):
        t = r.choice(list(BIT_TYPES))
        lo, hi = BIT_TYPES[t]
        if lo == 0:
            hi = (hi + 1) // 2  # next_power_of_two above 2^(bits-1) shifts by the full width: unspecified in Mojo
        v = r.choice([lo, hi, 0, 1, -1 if lo < 0 else 2, lo + 1, hi - 1, r.randint(lo, hi),
                      r.randint(max(lo, -300), min(hi, 300)), 1 << r.randint(0, 6)])
        lines.append(f"    show_{t}({v})")
    return "\n".join(lines) + "\n"


def any_str(r: random.Random, alphabet: str, n: int = 6) -> str:
    """A Mojo string literal over `alphabet` (any characters; control characters escaped)."""
    body = "".join(r.choice(alphabet) for _ in range(r.randint(0, n)))
    esc = {"\\": "\\\\", '"': '\\"', "\n": "\\n", "\t": "\\t", "\r": "\\r"}
    return '"' + "".join(esc.get(c, c if ord(c) >= 32 else f"\\x{ord(c):02x}") for c in body) + '"'


def text(r: random.Random) -> str:
    """splitlines (both keepends), codepoints, codepoint_slices and `for c in s` over text with every line
    boundary kind, multibyte characters and empty lines."""
    alpha = "ab \n\r\t\x0b\x0c\x1c\x1d\x1e\u0085\u2028\u2029é€😀"
    lines = ["def show(t: String):",
             "    var ls = t.splitlines()",
             "    var ks = t.splitlines(keepends=True)",
             "    print(len(ls), len(ks), t.count_codepoints())",
             "    for l in ls:",
             '        print("[" + l + "]", l.byte_length())',
             "    for k in ks:",
             "        print(k.byte_length())",
             "    for c in t.codepoints():",
             "        print(c.to_u32(), c.utf8_byte_length())",
             "    for p in t.codepoint_slices():",
             "        print(p.byte_length())",
             "    var n = 0",
             "    for c in t:",
             "        n += c.byte_length()",
             "    print(n)", "", "", "def main():"]
    for _ in range(r.randint(2, 5)):
        lines.append(f"    show(String({any_str(r, alpha, 8)}))")
    return "\n".join(lines) + "\n"


RADIX_TYPES = {"Int": (-2**63, 2**63 - 1), "Int8": (-128, 127), "UInt8": (0, 255), "Int16": (-2**15, 2**15 - 1),
               "UInt64": (0, 2**64 - 1)}


def radix(r: random.Random) -> str:
    """bin/oct/hex with and without prefix=, Bool arguments, chr of valid codepoints."""
    lines = ["def main():"]
    for _ in range(r.randint(3, 7)):
        t = r.choice(list(RADIX_TYPES))
        lo, hi = RADIX_TYPES[t]
        v = r.choice([lo, hi, 0, 1, r.randint(lo, hi), r.randint(max(lo, -300), min(hi, 300))])
        pre = r.choice(["", ', prefix=""', ', prefix="#"', ', prefix="0X"'])
        lines.append(f"    print(bin({t}({v}){pre}), oct({t}({v}){pre}), hex({t}({v}){pre}))")
    lines.append(f"    print(bin({r.choice(['True', 'False'])}), hex(False))")
    for _ in range(r.randint(1, 4)):
        c = r.choice([r.randint(0, 0xD7FF), r.randint(0xE000, 0x10FFFF), r.randint(32, 126), 0x10FFFF])
        lines.append(f"    print(chr({c}).byte_length(), chr({c}).count_codepoints())")
    return "\n".join(lines) + "\n"


def bitops(r: random.Random) -> str:
    """bit_reverse, byte_swap, rotate_bits_left/right[shift] (negative and over-width shifts) on scalars."""
    lines = ["from std.bit import bit_reverse, byte_swap, rotate_bits_left, rotate_bits_right", "", "", "def main():"]
    for _ in range(r.randint(3, 7)):
        t = r.choice(list(BIT_TYPES))
        lo, hi = BIT_TYPES[t]
        v = r.choice([lo, hi, 0, 1, r.randint(lo, hi)])
        sh = r.choice([0, 1, 3, -1, -5, 7, 8, 13, 31, 63, 64, 65, -64, r.randint(-70, 70)])
        swap = "" if t in ("UInt8", "Int8") else f", byte_swap({t}({v}))"
        lines.append(f"    print(bit_reverse({t}({v})){swap}, rotate_bits_left[{sh}]({t}({v})), "
                     f"rotate_bits_right[{sh}]({t}({v})))")
    return "\n".join(lines) + "\n"


def lists(r: random.Random) -> str:
    """sort (Ints and Strings), index/try_index with start/stop (negative, clipped, missing values), reversed
    loops, tuple ordering and membership."""
    lines = ["def find(xs: List[Int], v: Int, a: Int, b: Int):", "    try:",
             "        print(xs.index(v, a, b))", "    except e:", '        print("raises", e)', "", "", "def main():"]
    words = lambda: "[" + ", ".join(mojo_str("".join(r.choice("ab") for _ in range(r.randint(0, 3))))
                                    for _ in range(r.randint(0, 5))) + "]"
    lines += [f"    var xs: List[Int] = {int_list(r, 7)}", "    var ys = xs.copy()", "    sort(ys)", "    print(ys)",
              f"    var ws: List[String] = {words()}", "    sort(ws)", "    for w in ws:", '        print("[" + w + "]")',
              "    for x in reversed(xs):", "        print(x)"]
    for _ in range(r.randint(2, 5)):
        v = r.choice([an_int(r), 0, 1, -1])
        a, b = r.randint(-8, 8), r.randint(-8, 8)
        lines += [f"    print(xs.try_index({v}).or_else(-99), xs.try_index({v}, start={a}).or_else(-99), "
                  f"xs.try_index({v}, {a}, {b}).or_else(-99))", f"    find(xs, {v}, {a}, {b})"]
    for i in range(r.randint(1, 3)):
        t = "(" + ", ".join(str(r.randint(-2, 2)) for _ in range(3)) + ")"
        u = "(" + ", ".join(str(r.randint(-2, 2)) for _ in range(3)) + ")"
        lines += [f"    var t{i} = {t}", f"    var u{i} = {u}", f"    var k{i} = {r.randint(-2, 2)}",
                  f"    print(t{i} < u{i}, t{i} <= u{i}, t{i} > u{i}, t{i} >= u{i}, t{i} == u{i}, k{i} in t{i}, "
                  f"k{i} not in u{i})"]
    return "\n".join(lines) + "\n"


FAMILIES = {"testing": testing, "any_all_swap": any_all_swap, "enumerate_zip": enumerate_zip, "strings": strings,
            "bits": bits, "text": text, "radix": radix, "bitops": bitops, "lists": lists}


def one(job: tuple[str, int]) -> dict:
    fam, seed = job
    src = FAMILIES[fam](random.Random(f"{fam}:{seed}"))
    d = os.path.join(OUT, f"{fam}_{seed}")
    if os.path.exists(d):
        shutil.rmtree(d)
    os.makedirs(d)
    path = os.path.join(d, f"{fam}_{seed}.mojo")
    open(path, "w").write(src)
    res = {"family": fam, "seed": seed, **fuzz.check_source(src, path, aborts=True)}
    if res["outcome"] in ("match", "not-comparable", "rejected"):
        shutil.rmtree(d)
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("-n", type=int, default=20, help="programs per family")
    ap.add_argument("-j", type=int, default=4)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("families", nargs="*")
    a = ap.parse_args()
    fams = a.families or sorted(FAMILIES)
    jobs = [(f, a.seed + i) for f in fams for i in range(a.n)]
    os.makedirs(OUT, exist_ok=True)
    with ThreadPoolExecutor(a.j) as ex, open(RESULTS, "w") as out:
        results = []
        for res in ex.map(one, jobs):
            results.append(res)
            out.write(json.dumps(res) + "\n")
            if res["outcome"] not in ("match", "not-comparable"):
                print(f"{res['outcome']:15} {res['family']} seed {res['seed']}: "
                      f"{res.get('message', '').strip().splitlines()[-1:] if res.get('message') else ''}")
    counts: dict[str, dict[str, int]] = {}
    for res in results:
        counts.setdefault(res["family"], {}).setdefault(res["outcome"], 0)
        counts[res["family"]][res["outcome"]] += 1
    for fam, c in sorted(counts.items()):
        print(f"{fam:15} {c}")
    sys.exit(1 if any(res["outcome"] not in ("match", "not-comparable") for res in results) else 0)


if __name__ == "__main__":
    main()
