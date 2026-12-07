# index.rs

1 cases: 1 ported (0 verdicts match), 0 not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| index_trait | ported | `Index`/`IndexMut` impls -> `__getitem__`/`__setitem__` with `@requires(index == 0)`; `*a.index_mut(2) = 7` -> `a.__getitem__(2) = 7` (Array `__getitem__` returns a ref); `&mut a[1..3]` -> `Span(a)[1:3]`; gap (missing feature): user-defined `__getitem__` subscripts -> "subscript on One__u32" (also Span, explicit `__getitem__` would follow) | no |
