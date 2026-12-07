# verus-test: strings.rs::test_strlit_view_id_literal_disequality
# verus-expect: ok
# `map_keys` (a spec `Map<Seq<char>, int>` keyed by literal views): Mojo has no functional Map
# `insert`/`remove`, so it is an executable `Dict[String, Int]` built from the dict literal
# `{"hello": 1, "world": 2}` (specs see the Map); `m.remove(k)[j]` is `m.pop(k)` then `m[j]`; `int` is `Int`.
from std.collections import Dict


@proof
def same_length():
    prove("hello" != "world")


@proof
def prefix():
    prove("hello" != "helloworld")


@proof
def same_literal_stays_equal():
    prove("hello" == "hello")


def map_keys() raises:
    var m: Dict[String, Int] = {"hello": 1, "world": 2}
    prove(m["hello"] == 1)
    _ = m.pop("hello")
    prove(m["world"] == 2)


@proof
def empty_string():
    prove("" != "hello")


@proof
def unicode():
    prove("héllo" != "hello")


@proof
def with_reveal():
    prove("hello".count_codepoints() == 5)
    prove("hello" != "world")
