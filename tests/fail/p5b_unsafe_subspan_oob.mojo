# expect-error: precondition not satisfied
# unsafe_subspan does not check its bounds in Mojo (observed: reads past the window): undefined behavior.
def main():
    var xs: List[Int] = [1, 2, 3, 4, 5]
    var s = xs[1:4]
    var t = s.unsafe_subspan(offset=2, length=5)
    print(t[0])
