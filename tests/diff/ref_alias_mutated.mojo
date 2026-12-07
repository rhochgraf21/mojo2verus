# `ref x = v[0]` is an alias of the element: after `v[0] = 5` it reads 5, as in Mojo (the alias re-reads its place;
# docs/semantics-facts.md). This was rejected ("while it is borrowed") before aliases re-read their places.
def main():
    var v: List[Int] = [1, 2]
    ref x = v[0]
    v[0] = 5
    print(x)
