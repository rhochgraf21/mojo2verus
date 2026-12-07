# expect-error: `for ... in range(...)` with `else`
# Found by tests/qa/fuzz.py: Mojo 1.2's optimizer skips this `else` block (tests/facts/qa_for_range_else.mojo).
def main():
    for i in range(2):
        print(i)
    else:
        print("done")
