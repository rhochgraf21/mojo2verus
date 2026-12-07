#!/usr/bin/env python3
"""Translate a corpus (without Mojo or Verus) so `coverage` can record which translator code it exercises.

    python3 tests/qa/cov_translate.py tests|ports|fuzz [count]

`tests`: tests/{pass,diff,fail}; `ports`: tests/verus_port; `fuzz`: `count` programs from tests/qa/gen.py (seeds
from 100000). Files with `# check-flags: --wrapping` are translated in wrapping mode. Rejections are expected
(fail tests, unsupported constructs) and also count: they exercise the translator's checks. Run through
tests/qa/coverage.sh.
"""

from __future__ import annotations

import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from mojo2verus.build import Unsupported  # noqa: E402
from mojo2verus import prelude  # noqa: E402
from mojo2verus.cli import erased_buildable, translate  # noqa: E402


def run(src: str, path: str) -> str:
    wrapping = bool(re.search(r"^#\s*check-flags:.*--wrapping", src, re.M))
    try:
        erased_buildable(src, path)  # what `check` gives to Mojo
    except Exception:  # noqa: BLE001
        pass
    try:
        translate(src, path, wrapping)
        return "ok"
    except Unsupported:
        return "rejected"
    except Exception:  # noqa: BLE001 - translation errors of fail tests (TranslateError) and the like
        return "error"


def main() -> int:
    group = sys.argv[1]
    counts: dict[str, int] = {}
    if group == "fuzz":
        from gen import generate
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 500
        items = [(f"gen{s}.mojo", generate(s, None)) for s in range(100000, 100000 + n)]
        wrap = True
    else:
        pats = ["tests/pass/*.mojo", "tests/diff/*.mojo", "tests/fail/*.mojo"] if group == "tests" \
            else ["tests/verus_port/**/*.mojo"]
        files = sorted(f for p in pats for f in glob.glob(os.path.join(ROOT, p), recursive=True))
        items = [(os.path.relpath(f, ROOT), open(f).read()) for f in files]
        wrap = False
    prelude.generate()
    for path, src in items:
        if wrap:
            try:
                erased_buildable(src, path)
            except Exception:  # noqa: BLE001
                pass
            try:
                translate(src, path, True)
                r = "ok"
            except Unsupported:
                r = "rejected"
            except Exception:  # noqa: BLE001
                r = "error"
        else:
            r = run(src, path)
        counts[r] = counts.get(r, 0) + 1
    print(f"{group}: {len(items)} programs {counts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
