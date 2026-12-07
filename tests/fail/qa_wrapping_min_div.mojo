# expect-error: precondition not satisfied
# Found by tests/qa/fuzz.py: Mojo 1.2's `MIN // -1` and `MIN % -1` give context-dependent results (MIN, 0, or a
# hardware trap), so even wrapping division must rule them out.
@wrapping
def div(a: Int16, b: Int16) -> Int16:
    return a // b


def main():
    print(div(Int16(-32768), Int16(-1)))
