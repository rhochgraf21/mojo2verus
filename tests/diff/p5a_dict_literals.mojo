# Dict literals: source order, a repeated key keeps one entry with the last value (observed).
def main() raises:
    var d = {1: 10, 3: 30, 2: 20}
    prove(len(d) == 3 and d[3] == 30)
    for k in d.keys():
        print(k, end=" ")
    print()
    var e = {5: 1, 5: 2}
    prove(len(e) == 1 and e[5] == 2)
    print(len(e), e[5])
    var names: Dict[String, Int] = {"x": 1, "y": 2}
    prove(len(names) == 2)
    print(names["y"], "x" in names)
