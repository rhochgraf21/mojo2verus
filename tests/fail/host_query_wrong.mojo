# expect-stage: verus
# expect-error: postcondition not satisfied
# The host is x86-64 or Arm, never both: on either one, one of these two functions breaks its postcondition. (Fixed
# values for the target queries would let both verify on some machine.)
from std.sys.info import CompilationTarget


@ensures(result == 1)
def not_arm() -> Int:
    if CompilationTarget.is_arm():
        return 2
    return 1


@ensures(result == 1)
def not_x86() -> Int:
    if CompilationTarget.is_x86():
        return 2
    return 1


def main():
    print(not_arm(), not_x86())
