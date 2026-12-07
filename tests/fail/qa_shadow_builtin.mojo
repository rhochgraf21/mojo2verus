# expect-error: shadows the builtin the translator models
# Names the translator still resolves as builtins before user definitions (`abort`, the std types, the spec
# keywords) cannot be redefined at module level: the program would be translated as the builtin.


def abort(msg: String):
    print("not aborting:", msg)


def main():
    abort("x")
