# Found by tests/qa/realworld.py (the Mojo manual's docstrings example): a user `print` that does nothing was
# translated as the builtin print. A module-level `print` now takes precedence over the builtin, as in Mojo.
def print(x: String):
    ...


def main():
    print(String("Hello, world!"))
