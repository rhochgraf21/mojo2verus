# verus-test: examples/guide/strings.rs
# verus-expect: ok
# Partial port: only literal_eq and str_view. get_char (char indexing), subrange (Seq<char>
# subranges) and substring_ascii have no counterpart in mojo2verus's String model (and Mojo strings
# are byte sequences, not char sequences).
def literal_eq():
    var x = "hello world"
    var y = "hello world"
    prove(x == y)


def str_view():
    var x = "hello world"
    var y = ghost(x)
