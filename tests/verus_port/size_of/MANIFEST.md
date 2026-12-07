# size_of.rs

3 cases: 0 ported, 3 not portable.

The cases test `vstd::layout` (`size_of::<T>()`, `align_of::<T>()`, `layout_of_primitives`, the `Sized`-trait
broadcast lemmas and `ptr::metadata`/`Pointee` for unsized types) over references, slices, `Box`, `Rc`, `Arc`,
tuples and `?Sized` generics. mojo2verus models no type layout (Mojo's `sys.size_of` is not supported in specs),
and references, `Box`/`Rc`/`Arc`, unsized types and pointee metadata have no counterpart.

| case | status | reason | verdict match |
|---|---|---|---|
| sizeof_test | not portable | `vstd::layout::size_of`/`align_of` over `&V`, `&[u8]`, `Box`, `Rc`, `Arc`, tuples | n/a |
| sized_trait_broadcast | not portable | `Sized`-bound broadcast layout lemmas | n/a |
| pointee_metadata | not portable | `core::ptr::metadata` / `Pointee` metadata of unsized pointees | n/a |
