# expect-error: precondition not satisfied
# Mojo's lower() uses Unicode case tables; only ASCII strings are modeled, so this must be proved ASCII.
def main():
    var s = String("ÄBC")
    print(s.lower())
