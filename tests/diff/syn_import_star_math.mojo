# `from std.math import *` binds `e` (a Float64 constant): it must read as that constant and nothing else. (Was a
# rejection test before the opaque layer modeled std.math's constants.)
from std.math import *


def main():
    print(e)
