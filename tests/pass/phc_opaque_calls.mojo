# Phase C: unmodeled stdlib functions the program calls are opaque. Their signatures come from the stdlib source
# (`gcd` has three overloads; Mojo picks the one without a variadic parameter); proofs learn only the result types.
# Prelude functions the translator does not model (`round`) are opaque the same way, without an import.
# The translation has no executable model of them, so the differential run is compared up to the first call.
from std.math import gcd
from std.time import perf_counter_ns


def main():
    print("start")
    var g = gcd(12, 18)
    var t = perf_counter_ns()
    var r = round(2.5)
    print(g, t > 0, r)
