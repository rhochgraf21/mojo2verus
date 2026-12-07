# btree.rs

16 cases: 0 ported (0 verdicts match), 16 not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_btree_map | not portable | `BTreeMap`/`BTreeSet` (sorted maps: ordered iteration, cursors, `lower_bound_mut`, `get_mut`, `Ord` keys) have no Mojo stdlib counterpart; the order-independent operations are covered by the hash.rs Dict/Set ports | n/a |
| test_btree_map_get_mut | not portable | `BTreeMap`/`BTreeSet` (sorted maps: ordered iteration, cursors, `lower_bound_mut`, `get_mut`, `Ord` keys) have no Mojo stdlib counterpart; the order-independent operations are covered by the hash.rs Dict/Set ports | n/a |
| test_btree_map_lower_bound_mut | not portable | `BTreeMap`/`BTreeSet` (sorted maps: ordered iteration, cursors, `lower_bound_mut`, `get_mut`, `Ord` keys) have no Mojo stdlib counterpart; the order-independent operations are covered by the hash.rs Dict/Set ports | n/a |
| test_btree_map_cursor_boundaries | not portable | `BTreeMap`/`BTreeSet` (sorted maps: ordered iteration, cursors, `lower_bound_mut`, `get_mut`, `Ord` keys) have no Mojo stdlib counterpart; the order-independent operations are covered by the hash.rs Dict/Set ports | n/a |
| test_btree_map_cursor_operations | not portable | `BTreeMap`/`BTreeSet` (sorted maps: ordered iteration, cursors, `lower_bound_mut`, `get_mut`, `Ord` keys) have no Mojo stdlib counterpart; the order-independent operations are covered by the hash.rs Dict/Set ports | n/a |
| test_btree_set | not portable | `BTreeMap`/`BTreeSet` (sorted maps: ordered iteration, cursors, `lower_bound_mut`, `get_mut`, `Ord` keys) have no Mojo stdlib counterpart; the order-independent operations are covered by the hash.rs Dict/Set ports | n/a |
| test_btree_map_struct | not portable | `BTreeMap`/`BTreeSet` (sorted maps: ordered iteration, cursors, `lower_bound_mut`, `get_mut`, `Ord` keys) have no Mojo stdlib counterpart; the order-independent operations are covered by the hash.rs Dict/Set ports | n/a |
| test_btree_set_struct | not portable | `BTreeMap`/`BTreeSet` (sorted maps: ordered iteration, cursors, `lower_bound_mut`, `get_mut`, `Ord` keys) have no Mojo stdlib counterpart; the order-independent operations are covered by the hash.rs Dict/Set ports | n/a |
| test_btree_map_struct_fails | not portable | `BTreeMap`/`BTreeSet` (sorted maps: ordered iteration, cursors, `lower_bound_mut`, `get_mut`, `Ord` keys) have no Mojo stdlib counterpart; the order-independent operations are covered by the hash.rs Dict/Set ports | n/a |
| test_btree_set_struct_fails | not portable | `BTreeMap`/`BTreeSet` (sorted maps: ordered iteration, cursors, `lower_bound_mut`, `get_mut`, `Ord` keys) have no Mojo stdlib counterpart; the order-independent operations are covered by the hash.rs Dict/Set ports | n/a |
| test_btree_map_deep_view | not portable | `BTreeMap`/`BTreeSet` (sorted maps: ordered iteration, cursors, `lower_bound_mut`, `get_mut`, `Ord` keys) have no Mojo stdlib counterpart; the order-independent operations are covered by the hash.rs Dict/Set ports | n/a |
| test_btree_map_keys | not portable | `BTreeMap`/`BTreeSet` (sorted maps: ordered iteration, cursors, `lower_bound_mut`, `get_mut`, `Ord` keys) have no Mojo stdlib counterpart; the order-independent operations are covered by the hash.rs Dict/Set ports | n/a |
| test_btree_map_values | not portable | `BTreeMap`/`BTreeSet` (sorted maps: ordered iteration, cursors, `lower_bound_mut`, `get_mut`, `Ord` keys) have no Mojo stdlib counterpart; the order-independent operations are covered by the hash.rs Dict/Set ports | n/a |
| test_btree_map_iter | not portable | `BTreeMap`/`BTreeSet` (sorted maps: ordered iteration, cursors, `lower_bound_mut`, `get_mut`, `Ord` keys) have no Mojo stdlib counterpart; the order-independent operations are covered by the hash.rs Dict/Set ports | n/a |
| test_btree_set_iter | not portable | `BTreeMap`/`BTreeSet` (sorted maps: ordered iteration, cursors, `lower_bound_mut`, `get_mut`, `Ord` keys) have no Mojo stdlib counterpart; the order-independent operations are covered by the hash.rs Dict/Set ports | n/a |
| test_btree_map_decreases | not portable | `BTreeMap`/`BTreeSet` (sorted maps: ordered iteration, cursors, `lower_bound_mut`, `get_mut`, `Ord` keys) have no Mojo stdlib counterpart; the order-independent operations are covered by the hash.rs Dict/Set ports | n/a |
