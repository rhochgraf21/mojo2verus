# broadcast_forall.rs

25 cases: 0 ported, 25 not portable.

Every case exercises `broadcast proof fn`, `broadcast use` (statement and module level), `broadcast group`s,
their cycle / visibility / pruning checks, or broadcast lemmas in state-machine (`tokenized_state_machine!`)
code, mostly across inline modules. mojo2verus has no broadcast lemmas (lemmas are only used explicitly via
`use_lemma` / `prove(.., by=lemma(..))`) and Mojo has no inline modules. The verdicts of the few
broadcast-free functions inside cases (e.g. `t1`/`t4` of the ring-algebra cases) depend on the
`closed spec` ring module and on which broadcasts are in scope, so no partial port is meaningful.

Cases: test1, test2, test3, test_cycle_disallowed_1, test_cycle_disallowed_2, test_cycle_ordering_3, test_sm,
test_ring_algebra_basic, test_ring_algebra_member, test_ring_algebra_mod_level_1, test_ring_algebra_mod_level_2,
test_ring_algebra_mod_level_3, test_ring_algebra_broadcast_use_stmt_1, test_ring_algebra_reveal_broadcast,
test_ring_algebra_mod_level_not_allowed_1, test_circular_module_reveal, test_ring_algebra_member_generic,
test_ring_algebra_exec, regression_pruning_module_level_reveal, pruning_for_krate_regression_1209,
pruning_for_krate_regression_1209_2, broadcast_group_should_check_member_is_broadcast_regression_1355,
broadcast_old_syntax_warning, broadcast_mut_params, broadcast_prune_inline — all not portable (n/a).
