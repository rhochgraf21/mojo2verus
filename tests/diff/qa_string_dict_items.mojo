# Found by tests/qa/fuzz.py: iterating `items()` of a Dict with String keys produced Rust that moved the key
# before looking up its value (the translation did not compile).
def main():
    var d: Dict[String, Int] = {"b": 2, "a": 1}
    d["zz"] = 3
    d["b"] = 4
    for e in d.items():
        print(e.key, e.value)
    for v in d.values():
        print(v)
