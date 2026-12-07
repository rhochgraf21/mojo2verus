"""Which standard library APIs the translator models, and how.

The single source of truth for the generated `docs/STDLIB-COVERAGE.md` (tools/stdlib_inventory.py; see docs/COVERAGE.md). Keys are qualified names as
the inventory prints them: `module.Owner.name`, with the module path inside `std` (`collections.list.List.append`).
Values are the tier:
- "precise": modeled with a checked specification (a prelude item, or a direct translation)
- "opaque": accepted; proofs assume nothing about the result

An API that is not listed is "missing": the translator rejects it.
"""

# Packages whose APIs are opaque by design: their results depend on the outside world, or
# on code proofs cannot see.
OPAQUE_PACKAGES = {"os", "sys", "time", "random", "pathlib", "io", "subprocess", "tempfile", "pwd", "stat", "net",
                   "logger", "benchmark", "compile", "python", "ffi", "runtime", "documentation"}


def _methods(owner: str, names: str) -> dict[str, str]:
    return {f"{owner}.{n}": "precise" for n in names.split()}


MODEL: dict[str, str] = {
    # integers, Bool, SIMD (integer and Bool lanes; float lanes are opaque values)
    "simd.SIMD": "precise", "simd.Scalar": "precise", "simd.Int": "precise", "simd.UInt": "precise",
    **{f"simd.{t}": "precise" for t in ("Int8 Int16 Int32 Int64 Int128 Int256 UInt8 UInt16 UInt32 UInt64 UInt128 "
                                        "UInt256 Byte").split()},
    **_methods("simd.SIMD", "__init__ __add__ __sub__ __mul__ __floordiv__ __mod__ __and__ __or__ __xor__ "
                            "__lshift__ __rshift__ __neg__ __invert__ __eq__ __ne__ __lt__ __le__ __gt__ __ge__ "
                            "__getitem__ __setitem__ __len__ __bool__ __abs__ __iadd__ __isub__ __imul__ "
                            "__ifloordiv__ __imod__ __iand__ __ior__ __ixor__ __ilshift__ __irshift__ cast "
                            "eq ne lt le gt ge select reduce_add reduce_mul reduce_min reduce_max reduce_and "
                            "reduce_or reversed rotate_left rotate_right shift_left shift_right"),
    "builtin.bool.Bool": "precise",
    **_methods("builtin.bool.Bool", "__init__ __and__ __or__ __xor__ __invert__ __eq__ __ne__ __bool__"),
    "builtin.dtype.DType": "precise",
    "builtin.tuple.Tuple": "precise",
    **_methods("builtin.tuple.Tuple", "__init__ __len__"),
    "builtin.error.Error": "precise",
    **_methods("builtin.error.Error", "__init__"),
    "builtin.len.len": "precise",
    "builtin.range.range": "precise",
    "builtin.reversed.reversed": "precise",
    # Phase D: `for i, x in enumerate(xs)` / zip over Lists; swap of two places; any/all of a List[Bool];
    # debug_assert as a proof obligation
    "iter.enumerate": "precise", "iter.zip": "precise", "builtin.swap.swap": "precise",
    "builtin.bool.any": "precise", "builtin.bool.all": "precise", "builtin.debug_assert.debug_assert": "precise",
    # std.bit on integer scalars (Phase D)
    **{f"bit.bit.{n}": "precise" for n in ("count_leading_zeros", "count_trailing_zeros", "pop_count", "bit_not",
                                           "bit_width", "log2_floor", "log2_ceil", "next_power_of_two",
                                           "prev_power_of_two")},
    "math.math.abs": "precise", "math.math.min": "precise", "math.math.max": "precise",
    "iter.StopIteration": "precise",
    # collections
    "collections.list.List": "precise",
    **_methods("collections.list.List", "__init__ __len__ __getitem__ __contains__ __iter__ __bool__ "
                                        "append clear extend insert pop"),
    "collections.dict.Dict": "precise",
    **_methods("collections.dict.Dict", "__init__ __len__ __getitem__ __setitem__ __contains__ __iter__ get pop "
                                        "clear keys values items"),
    "collections.set.Set": "precise",
    **_methods("collections.set.Set", "__init__ __len__ __contains__ __iter__ add discard remove pop clear"),
    "collections.optional.Optional": "precise",
    **_methods("collections.optional.Optional", "__init__ __bool__ value or_else"),
    "collections.span.Span": "precise",
    **_methods("collections.span.Span", "__init__ __len__ __getitem__ __eq__ __ne__ copy_from fill unsafe_get"),
    "collections.array.Array": "precise",
    **_methods("collections.array.Array", "__init__ __len__ __getitem__"),
    "collections.string.string.String": "precise",
    **_methods("collections.string.string.String",
               "__init__ __len__ __eq__ __ne__ __add__ __iadd__ __getitem__ __contains__ as_bytes byte_length "
               "count count_codepoints endswith find islower isupper join lower lstrip replace rfind rstrip split "
               "startswith strip upper "
               # Phase D
               "__lt__ __bool__ __int__ __mul__ removeprefix removesuffix ascii_ljust "
               "ascii_rjust ascii_center is_ascii_digit"),
    "collections.string.string.atol": "precise",
    "collections.string.string.ord": "precise",
    "collections.string.codepoint.Codepoint": "precise",
    **_methods("collections.string.codepoint.Codepoint", "ord to_u32"),
    "utils.variant.Variant": "precise",
    **_methods("utils.variant.Variant", "__init__ isa"),
    # memory and concurrency
    "memory.alloc.alloc": "precise",
    "memory.unsafe_pointer.UnsafePointer": "precise",
    "memory.pointer.Pointer": "precise",
    "algorithm.backend.vectorize.vectorize": "precise",
    "io.io.print": "precise",
    # std.testing (Phase D): each assertion raises exactly when its check fails; messages are not modeled
    **{f"testing.testing.{n}": "precise" for n in "assert_true assert_false assert_equal assert_not_equal "
                                                  "assert_raises".split()},
    **_methods("testing.testing.assert_raises", "__init__ __enter__ __exit__"),
    "testing.suite.TestSuite": "precise", **_methods("testing.suite.TestSuite", "discover_tests run"),
    "os.os.abort": "precise",
}


def status_of(module: str, owner: str, name: str) -> str:
    qual = ".".join(x for x in (module, owner, name) if x)
    return MODEL.get(qual, "missing")
