# expect-stage: translate
# expect-error: while it is borrowed
def f(mut xs: List[Int]):
    for x in xs:
        xs.append(x)
