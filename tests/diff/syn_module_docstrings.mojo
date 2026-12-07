"""Module docstrings, and docstrings under module-level declarations, have no effect."""

comptime N = 3
"""The docstring of N."""


def main():
    print(N)
