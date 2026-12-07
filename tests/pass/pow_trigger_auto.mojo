# exists k: x == 2 ** k: the power is the trigger when nothing else can be.
@requires(x == 8)
@ensures(exists(Int, lambda k: k >= 0 and x == 2 ** k))
def f(x: Int):
    prove(x == 2 ** 3, by=compute)
