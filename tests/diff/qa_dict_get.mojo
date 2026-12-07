# Dict.get(k) is an Optional copy of the value; Dict.get(k, default) is the value or the default.


def main():
    var d: Dict[String, Int] = {"a": 1, "b": 2}
    var x = d.get("a")
    print(x.value(), d.get("z") is None, d.get("b", 0), d.get("q", default=-1))
    var s: Dict[Int, String] = {1: "one"}
    print(s.get(1, default=""), s.get(2, default="none"), s.get(1).value())
