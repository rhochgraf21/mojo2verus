# Part of mojo2verus (Apache-2.0). Mojo types that mojo2verus maps to vstd's permissioned cells:
# `PCell[T]` / `PointsTo[T]` are vstd's `cell::PCell` / `cell::PointsTo`.
# `PPtr[T]` / `PtrPointsTo[T]` are vstd's `simple_pptr::PPtr` / `simple_pptr::PointsTo`.
#
#     var perm = PointsTo[UInt32]()    # a fresh permission (not yet attached to a cell)
#     var cell = PCell[UInt32](perm)   # a new empty cell; `perm` is now its permission
#     cell.put(perm, 5)
#
# At run time a PCell is an optional slot and a PointsTo carries no data; in the verified program every
# access must present the cell's permission (`perm.id() == cell.id()`), which proves it is initialized.

from std.memory import *
from std.atomic import Atomic


struct PointsTo[T: ImplicitlyCopyable & Deinitable](Movable):
    """The permission to access one PCell (a token: it cannot be copied)."""

    def __init__(out self):
        pass


struct PCell[T: ImplicitlyCopyable & Deinitable](Movable):
    """A cell whose contents are accessed through its PointsTo permission."""

    var slot: Optional[Self.T]

    def __init__(out self, mut perm: PointsTo[Self.T]):
        self.slot = None

    def put(mut self, mut perm: PointsTo[Self.T], v: Self.T):
        self.slot = v

    def take(mut self, mut perm: PointsTo[Self.T]) -> Self.T:
        var v = self.slot.value()
        self.slot = None
        return v

    def replace(mut self, mut perm: PointsTo[Self.T], v: Self.T) -> Self.T:
        var old = self.slot.value()
        self.slot = v
        return old

    def borrow(self, perm: PointsTo[Self.T]) -> Self.T:
        return self.slot.value()

    def into_inner(deinit self, var perm: PointsTo[Self.T]) -> Self.T:
        return self.slot.value()


# ---- Phase 5d: permissioned heap pointers (vstd `simple_pptr::PPtr` / `PointsTo`)
#
#     var perm = PtrPointsTo[Node]()        # a fresh permission (not yet attached)
#     var p = PPtr[Node](perm, Node(...))   # a new allocation holding the value; `perm` is its permission
#     var n = p.read(perm)                  # every access presents the permission
#
# A PPtr is a plain address (copied freely, so nodes can point at each other); the permission is a token
# (moved, never copied). `free(perm^)` consumes the permission.


struct PtrPointsTo[T: Copyable & Deinitable](Movable, Defaultable):
    """The permission to access one PPtr's memory (a token: it cannot be copied)."""

    def __init__(out self):
        pass


struct PPtr[T: Copyable & Deinitable](ImplicitlyCopyable, Movable):
    """A heap address whose memory is reached only through its PtrPointsTo permission."""

    var addr: Pointer[Self.T, MutUntrackedOrigin]

    def __init__(out self, mut perm: PtrPointsTo[Self.T], var v: Self.T):
        self.addr = alloc[Self.T](1)
        self.addr.unsafe_write(v^)

    def __init__(out self, mut perm: PtrPointsTo[Self.T]):
        self.addr = alloc[Self.T](1)  # uninitialized (vstd `PPtr::empty`)

    def read(self, perm: PtrPointsTo[Self.T]) -> Self.T:
        return self.addr[].copy()

    def write(self, mut perm: PtrPointsTo[Self.T], var v: Self.T):
        self.addr[] = v^

    def put(self, mut perm: PtrPointsTo[Self.T], var v: Self.T):
        self.addr.unsafe_write(v^)

    def take(self, mut perm: PtrPointsTo[Self.T]) -> Self.T:
        return self.addr[].copy()

    def replace(self, mut perm: PtrPointsTo[Self.T], var v: Self.T) -> Self.T:
        var old = self.addr[].copy()
        self.addr[] = v^
        return old^

    def free(self, var perm: PtrPointsTo[Self.T]):
        self.addr.free()

    def into_inner(self, var perm: PtrPointsTo[Self.T]) -> Self.T:
        var v = self.addr[].copy()
        self.addr.free()
        return v^


# ---- Phase 5d: a ghost map of tokens (vstd's tracked `Map<K, V>`), a field of a `@ghost` struct
#
#     perms.tracked_insert(k, perm^)       # gives a permission to the map
#     var perm = perms.tracked_remove(k)   # takes it back
#     p.read(perms.tracked_borrow(k))      # lends it (`tracked_borrow_mut` for writes)
#
# At run time the map holds nothing (tokens carry no data): the borrows lend a placeholder token.


struct TrackedMap[K: Copyable, V: Movable & Defaultable & Deinitable](Movable, Defaultable):
    """A ghost map from keys to tokens (permissions)."""

    var placeholder: Self.V

    def __init__(out self):
        self.placeholder = Self.V()

    def tracked_insert(mut self, k: Self.K, var v: Self.V):
        pass

    def tracked_remove(mut self, k: Self.K) -> Self.V:
        return Self.V()

    def tracked_borrow(ref self, k: Self.K) -> ref [self.placeholder] Self.V:
        return self.placeholder

    def tracked_borrow_mut(mut self, k: Self.K) -> ref [self.placeholder] Self.V:
        return self.placeholder



struct AtomicCellId(ImplicitlyCopyable, Movable, Defaultable):
    """The identity of an atomic (vstd `AtomicCellId`; spec-only in verified code)."""

    def __init__(out self):
        pass

# ---- Phase 5e: permission atomics (vstd `atomic::PAtomic*` / `Permission*`)
#
#     var perm = PermissionU64()          # a fresh permission
#     var a = PAtomicU64(perm, 5)         # vstd `let (a, Tracked(perm)) = PAtomicU64::new(5)`
#     a.fetch_add(perm, 1)                # every operation presents the permission
#
# An atomic is a shared heap cell (a copyable handle, so tasks can share it read-only); operations are
# sequentially consistent. Operations Mojo's Atomic lacks (swap, bitwise, max/min) are compare-exchange loops.


struct PermissionU8(Movable, Defaultable):
    """The permission to use one PAtomicU8 (a token)."""

    def __init__(out self):
        pass


struct PAtomicU8(ImplicitlyCopyable, Movable):
    var cell: Pointer[Atomic[UInt8], MutUntrackedOrigin]

    def id(self) -> AtomicCellId:
        return AtomicCellId()

    def __init__(out self, mut perm: PermissionU8, v: UInt8):
        self.cell = alloc[Atomic[UInt8]](1)
        self.cell.unsafe_write(Atomic[UInt8](v))

    def load(self, perm: PermissionU8) -> UInt8:
        return self.cell[].load()

    def store(self, mut perm: PermissionU8, v: UInt8):
        self.cell[].store(v)

    def compare_exchange(self, mut perm: PermissionU8, current: UInt8, new: UInt8) -> Bool:
        var expected = current
        return self.cell[].compare_exchange(expected, new)

    def compare_exchange_weak(self, mut perm: PermissionU8, current: UInt8, new: UInt8) -> Bool:
        var expected = current
        return self.cell[].compare_exchange(expected, new)


    def swap(self, mut perm: PermissionU8, v: UInt8) -> UInt8:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, v):
                return x

    def fetch_add(self, mut perm: PermissionU8, v: UInt8) -> UInt8:
        return self.cell[].fetch_add(v)

    def fetch_sub(self, mut perm: PermissionU8, v: UInt8) -> UInt8:
        return self.cell[].fetch_sub(v)

    def fetch_add_wrapping(self, mut perm: PermissionU8, v: UInt8) -> UInt8:
        return self.cell[].fetch_add(v)

    def fetch_sub_wrapping(self, mut perm: PermissionU8, v: UInt8) -> UInt8:
        return self.cell[].fetch_sub(v)

    def fetch_and(self, mut perm: PermissionU8, v: UInt8) -> UInt8:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x & v):
                return x

    def fetch_or(self, mut perm: PermissionU8, v: UInt8) -> UInt8:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x | v):
                return x

    def fetch_xor(self, mut perm: PermissionU8, v: UInt8) -> UInt8:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x ^ v):
                return x

    def fetch_nand(self, mut perm: PermissionU8, v: UInt8) -> UInt8:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, ~(x & v)):
                return x

    def fetch_max(self, mut perm: PermissionU8, v: UInt8) -> UInt8:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x if x > v else v):
                return x

    def fetch_min(self, mut perm: PermissionU8, v: UInt8) -> UInt8:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x if x < v else v):
                return x

    def into_inner(self, var perm: PermissionU8) -> UInt8:
        var v = self.cell[].load()
        self.cell.free()
        return v


struct PermissionU16(Movable, Defaultable):
    """The permission to use one PAtomicU16 (a token)."""

    def __init__(out self):
        pass


struct PAtomicU16(ImplicitlyCopyable, Movable):
    var cell: Pointer[Atomic[UInt16], MutUntrackedOrigin]

    def id(self) -> AtomicCellId:
        return AtomicCellId()

    def __init__(out self, mut perm: PermissionU16, v: UInt16):
        self.cell = alloc[Atomic[UInt16]](1)
        self.cell.unsafe_write(Atomic[UInt16](v))

    def load(self, perm: PermissionU16) -> UInt16:
        return self.cell[].load()

    def store(self, mut perm: PermissionU16, v: UInt16):
        self.cell[].store(v)

    def compare_exchange(self, mut perm: PermissionU16, current: UInt16, new: UInt16) -> Bool:
        var expected = current
        return self.cell[].compare_exchange(expected, new)

    def compare_exchange_weak(self, mut perm: PermissionU16, current: UInt16, new: UInt16) -> Bool:
        var expected = current
        return self.cell[].compare_exchange(expected, new)


    def swap(self, mut perm: PermissionU16, v: UInt16) -> UInt16:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, v):
                return x

    def fetch_add(self, mut perm: PermissionU16, v: UInt16) -> UInt16:
        return self.cell[].fetch_add(v)

    def fetch_sub(self, mut perm: PermissionU16, v: UInt16) -> UInt16:
        return self.cell[].fetch_sub(v)

    def fetch_add_wrapping(self, mut perm: PermissionU16, v: UInt16) -> UInt16:
        return self.cell[].fetch_add(v)

    def fetch_sub_wrapping(self, mut perm: PermissionU16, v: UInt16) -> UInt16:
        return self.cell[].fetch_sub(v)

    def fetch_and(self, mut perm: PermissionU16, v: UInt16) -> UInt16:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x & v):
                return x

    def fetch_or(self, mut perm: PermissionU16, v: UInt16) -> UInt16:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x | v):
                return x

    def fetch_xor(self, mut perm: PermissionU16, v: UInt16) -> UInt16:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x ^ v):
                return x

    def fetch_nand(self, mut perm: PermissionU16, v: UInt16) -> UInt16:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, ~(x & v)):
                return x

    def fetch_max(self, mut perm: PermissionU16, v: UInt16) -> UInt16:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x if x > v else v):
                return x

    def fetch_min(self, mut perm: PermissionU16, v: UInt16) -> UInt16:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x if x < v else v):
                return x

    def into_inner(self, var perm: PermissionU16) -> UInt16:
        var v = self.cell[].load()
        self.cell.free()
        return v


struct PermissionU32(Movable, Defaultable):
    """The permission to use one PAtomicU32 (a token)."""

    def __init__(out self):
        pass


struct PAtomicU32(ImplicitlyCopyable, Movable):
    var cell: Pointer[Atomic[UInt32], MutUntrackedOrigin]

    def id(self) -> AtomicCellId:
        return AtomicCellId()

    def __init__(out self, mut perm: PermissionU32, v: UInt32):
        self.cell = alloc[Atomic[UInt32]](1)
        self.cell.unsafe_write(Atomic[UInt32](v))

    def load(self, perm: PermissionU32) -> UInt32:
        return self.cell[].load()

    def store(self, mut perm: PermissionU32, v: UInt32):
        self.cell[].store(v)

    def compare_exchange(self, mut perm: PermissionU32, current: UInt32, new: UInt32) -> Bool:
        var expected = current
        return self.cell[].compare_exchange(expected, new)

    def compare_exchange_weak(self, mut perm: PermissionU32, current: UInt32, new: UInt32) -> Bool:
        var expected = current
        return self.cell[].compare_exchange(expected, new)


    def swap(self, mut perm: PermissionU32, v: UInt32) -> UInt32:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, v):
                return x

    def fetch_add(self, mut perm: PermissionU32, v: UInt32) -> UInt32:
        return self.cell[].fetch_add(v)

    def fetch_sub(self, mut perm: PermissionU32, v: UInt32) -> UInt32:
        return self.cell[].fetch_sub(v)

    def fetch_add_wrapping(self, mut perm: PermissionU32, v: UInt32) -> UInt32:
        return self.cell[].fetch_add(v)

    def fetch_sub_wrapping(self, mut perm: PermissionU32, v: UInt32) -> UInt32:
        return self.cell[].fetch_sub(v)

    def fetch_and(self, mut perm: PermissionU32, v: UInt32) -> UInt32:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x & v):
                return x

    def fetch_or(self, mut perm: PermissionU32, v: UInt32) -> UInt32:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x | v):
                return x

    def fetch_xor(self, mut perm: PermissionU32, v: UInt32) -> UInt32:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x ^ v):
                return x

    def fetch_nand(self, mut perm: PermissionU32, v: UInt32) -> UInt32:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, ~(x & v)):
                return x

    def fetch_max(self, mut perm: PermissionU32, v: UInt32) -> UInt32:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x if x > v else v):
                return x

    def fetch_min(self, mut perm: PermissionU32, v: UInt32) -> UInt32:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x if x < v else v):
                return x

    def into_inner(self, var perm: PermissionU32) -> UInt32:
        var v = self.cell[].load()
        self.cell.free()
        return v


struct PermissionU64(Movable, Defaultable):
    """The permission to use one PAtomicU64 (a token)."""

    def __init__(out self):
        pass


struct PAtomicU64(ImplicitlyCopyable, Movable):
    var cell: Pointer[Atomic[UInt64], MutUntrackedOrigin]

    def id(self) -> AtomicCellId:
        return AtomicCellId()

    def __init__(out self, mut perm: PermissionU64, v: UInt64):
        self.cell = alloc[Atomic[UInt64]](1)
        self.cell.unsafe_write(Atomic[UInt64](v))

    def load(self, perm: PermissionU64) -> UInt64:
        return self.cell[].load()

    def store(self, mut perm: PermissionU64, v: UInt64):
        self.cell[].store(v)

    def compare_exchange(self, mut perm: PermissionU64, current: UInt64, new: UInt64) -> Bool:
        var expected = current
        return self.cell[].compare_exchange(expected, new)

    def compare_exchange_weak(self, mut perm: PermissionU64, current: UInt64, new: UInt64) -> Bool:
        var expected = current
        return self.cell[].compare_exchange(expected, new)


    def swap(self, mut perm: PermissionU64, v: UInt64) -> UInt64:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, v):
                return x

    def fetch_add(self, mut perm: PermissionU64, v: UInt64) -> UInt64:
        return self.cell[].fetch_add(v)

    def fetch_sub(self, mut perm: PermissionU64, v: UInt64) -> UInt64:
        return self.cell[].fetch_sub(v)

    def fetch_add_wrapping(self, mut perm: PermissionU64, v: UInt64) -> UInt64:
        return self.cell[].fetch_add(v)

    def fetch_sub_wrapping(self, mut perm: PermissionU64, v: UInt64) -> UInt64:
        return self.cell[].fetch_sub(v)

    def fetch_and(self, mut perm: PermissionU64, v: UInt64) -> UInt64:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x & v):
                return x

    def fetch_or(self, mut perm: PermissionU64, v: UInt64) -> UInt64:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x | v):
                return x

    def fetch_xor(self, mut perm: PermissionU64, v: UInt64) -> UInt64:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x ^ v):
                return x

    def fetch_nand(self, mut perm: PermissionU64, v: UInt64) -> UInt64:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, ~(x & v)):
                return x

    def fetch_max(self, mut perm: PermissionU64, v: UInt64) -> UInt64:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x if x > v else v):
                return x

    def fetch_min(self, mut perm: PermissionU64, v: UInt64) -> UInt64:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x if x < v else v):
                return x

    def into_inner(self, var perm: PermissionU64) -> UInt64:
        var v = self.cell[].load()
        self.cell.free()
        return v


struct PermissionI8(Movable, Defaultable):
    """The permission to use one PAtomicI8 (a token)."""

    def __init__(out self):
        pass


struct PAtomicI8(ImplicitlyCopyable, Movable):
    var cell: Pointer[Atomic[Int8], MutUntrackedOrigin]

    def id(self) -> AtomicCellId:
        return AtomicCellId()

    def __init__(out self, mut perm: PermissionI8, v: Int8):
        self.cell = alloc[Atomic[Int8]](1)
        self.cell.unsafe_write(Atomic[Int8](v))

    def load(self, perm: PermissionI8) -> Int8:
        return self.cell[].load()

    def store(self, mut perm: PermissionI8, v: Int8):
        self.cell[].store(v)

    def compare_exchange(self, mut perm: PermissionI8, current: Int8, new: Int8) -> Bool:
        var expected = current
        return self.cell[].compare_exchange(expected, new)

    def compare_exchange_weak(self, mut perm: PermissionI8, current: Int8, new: Int8) -> Bool:
        var expected = current
        return self.cell[].compare_exchange(expected, new)


    def swap(self, mut perm: PermissionI8, v: Int8) -> Int8:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, v):
                return x

    def fetch_add(self, mut perm: PermissionI8, v: Int8) -> Int8:
        return self.cell[].fetch_add(v)

    def fetch_sub(self, mut perm: PermissionI8, v: Int8) -> Int8:
        return self.cell[].fetch_sub(v)

    def fetch_add_wrapping(self, mut perm: PermissionI8, v: Int8) -> Int8:
        return self.cell[].fetch_add(v)

    def fetch_sub_wrapping(self, mut perm: PermissionI8, v: Int8) -> Int8:
        return self.cell[].fetch_sub(v)

    def fetch_and(self, mut perm: PermissionI8, v: Int8) -> Int8:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x & v):
                return x

    def fetch_or(self, mut perm: PermissionI8, v: Int8) -> Int8:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x | v):
                return x

    def fetch_xor(self, mut perm: PermissionI8, v: Int8) -> Int8:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x ^ v):
                return x

    def fetch_nand(self, mut perm: PermissionI8, v: Int8) -> Int8:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, ~(x & v)):
                return x

    def fetch_max(self, mut perm: PermissionI8, v: Int8) -> Int8:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x if x > v else v):
                return x

    def fetch_min(self, mut perm: PermissionI8, v: Int8) -> Int8:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x if x < v else v):
                return x

    def into_inner(self, var perm: PermissionI8) -> Int8:
        var v = self.cell[].load()
        self.cell.free()
        return v


struct PermissionI16(Movable, Defaultable):
    """The permission to use one PAtomicI16 (a token)."""

    def __init__(out self):
        pass


struct PAtomicI16(ImplicitlyCopyable, Movable):
    var cell: Pointer[Atomic[Int16], MutUntrackedOrigin]

    def id(self) -> AtomicCellId:
        return AtomicCellId()

    def __init__(out self, mut perm: PermissionI16, v: Int16):
        self.cell = alloc[Atomic[Int16]](1)
        self.cell.unsafe_write(Atomic[Int16](v))

    def load(self, perm: PermissionI16) -> Int16:
        return self.cell[].load()

    def store(self, mut perm: PermissionI16, v: Int16):
        self.cell[].store(v)

    def compare_exchange(self, mut perm: PermissionI16, current: Int16, new: Int16) -> Bool:
        var expected = current
        return self.cell[].compare_exchange(expected, new)

    def compare_exchange_weak(self, mut perm: PermissionI16, current: Int16, new: Int16) -> Bool:
        var expected = current
        return self.cell[].compare_exchange(expected, new)


    def swap(self, mut perm: PermissionI16, v: Int16) -> Int16:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, v):
                return x

    def fetch_add(self, mut perm: PermissionI16, v: Int16) -> Int16:
        return self.cell[].fetch_add(v)

    def fetch_sub(self, mut perm: PermissionI16, v: Int16) -> Int16:
        return self.cell[].fetch_sub(v)

    def fetch_add_wrapping(self, mut perm: PermissionI16, v: Int16) -> Int16:
        return self.cell[].fetch_add(v)

    def fetch_sub_wrapping(self, mut perm: PermissionI16, v: Int16) -> Int16:
        return self.cell[].fetch_sub(v)

    def fetch_and(self, mut perm: PermissionI16, v: Int16) -> Int16:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x & v):
                return x

    def fetch_or(self, mut perm: PermissionI16, v: Int16) -> Int16:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x | v):
                return x

    def fetch_xor(self, mut perm: PermissionI16, v: Int16) -> Int16:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x ^ v):
                return x

    def fetch_nand(self, mut perm: PermissionI16, v: Int16) -> Int16:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, ~(x & v)):
                return x

    def fetch_max(self, mut perm: PermissionI16, v: Int16) -> Int16:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x if x > v else v):
                return x

    def fetch_min(self, mut perm: PermissionI16, v: Int16) -> Int16:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x if x < v else v):
                return x

    def into_inner(self, var perm: PermissionI16) -> Int16:
        var v = self.cell[].load()
        self.cell.free()
        return v


struct PermissionI32(Movable, Defaultable):
    """The permission to use one PAtomicI32 (a token)."""

    def __init__(out self):
        pass


struct PAtomicI32(ImplicitlyCopyable, Movable):
    var cell: Pointer[Atomic[Int32], MutUntrackedOrigin]

    def id(self) -> AtomicCellId:
        return AtomicCellId()

    def __init__(out self, mut perm: PermissionI32, v: Int32):
        self.cell = alloc[Atomic[Int32]](1)
        self.cell.unsafe_write(Atomic[Int32](v))

    def load(self, perm: PermissionI32) -> Int32:
        return self.cell[].load()

    def store(self, mut perm: PermissionI32, v: Int32):
        self.cell[].store(v)

    def compare_exchange(self, mut perm: PermissionI32, current: Int32, new: Int32) -> Bool:
        var expected = current
        return self.cell[].compare_exchange(expected, new)

    def compare_exchange_weak(self, mut perm: PermissionI32, current: Int32, new: Int32) -> Bool:
        var expected = current
        return self.cell[].compare_exchange(expected, new)


    def swap(self, mut perm: PermissionI32, v: Int32) -> Int32:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, v):
                return x

    def fetch_add(self, mut perm: PermissionI32, v: Int32) -> Int32:
        return self.cell[].fetch_add(v)

    def fetch_sub(self, mut perm: PermissionI32, v: Int32) -> Int32:
        return self.cell[].fetch_sub(v)

    def fetch_add_wrapping(self, mut perm: PermissionI32, v: Int32) -> Int32:
        return self.cell[].fetch_add(v)

    def fetch_sub_wrapping(self, mut perm: PermissionI32, v: Int32) -> Int32:
        return self.cell[].fetch_sub(v)

    def fetch_and(self, mut perm: PermissionI32, v: Int32) -> Int32:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x & v):
                return x

    def fetch_or(self, mut perm: PermissionI32, v: Int32) -> Int32:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x | v):
                return x

    def fetch_xor(self, mut perm: PermissionI32, v: Int32) -> Int32:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x ^ v):
                return x

    def fetch_nand(self, mut perm: PermissionI32, v: Int32) -> Int32:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, ~(x & v)):
                return x

    def fetch_max(self, mut perm: PermissionI32, v: Int32) -> Int32:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x if x > v else v):
                return x

    def fetch_min(self, mut perm: PermissionI32, v: Int32) -> Int32:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x if x < v else v):
                return x

    def into_inner(self, var perm: PermissionI32) -> Int32:
        var v = self.cell[].load()
        self.cell.free()
        return v


struct PermissionI64(Movable, Defaultable):
    """The permission to use one PAtomicI64 (a token)."""

    def __init__(out self):
        pass


struct PAtomicI64(ImplicitlyCopyable, Movable):
    var cell: Pointer[Atomic[Int64], MutUntrackedOrigin]

    def id(self) -> AtomicCellId:
        return AtomicCellId()

    def __init__(out self, mut perm: PermissionI64, v: Int64):
        self.cell = alloc[Atomic[Int64]](1)
        self.cell.unsafe_write(Atomic[Int64](v))

    def load(self, perm: PermissionI64) -> Int64:
        return self.cell[].load()

    def store(self, mut perm: PermissionI64, v: Int64):
        self.cell[].store(v)

    def compare_exchange(self, mut perm: PermissionI64, current: Int64, new: Int64) -> Bool:
        var expected = current
        return self.cell[].compare_exchange(expected, new)

    def compare_exchange_weak(self, mut perm: PermissionI64, current: Int64, new: Int64) -> Bool:
        var expected = current
        return self.cell[].compare_exchange(expected, new)


    def swap(self, mut perm: PermissionI64, v: Int64) -> Int64:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, v):
                return x

    def fetch_add(self, mut perm: PermissionI64, v: Int64) -> Int64:
        return self.cell[].fetch_add(v)

    def fetch_sub(self, mut perm: PermissionI64, v: Int64) -> Int64:
        return self.cell[].fetch_sub(v)

    def fetch_add_wrapping(self, mut perm: PermissionI64, v: Int64) -> Int64:
        return self.cell[].fetch_add(v)

    def fetch_sub_wrapping(self, mut perm: PermissionI64, v: Int64) -> Int64:
        return self.cell[].fetch_sub(v)

    def fetch_and(self, mut perm: PermissionI64, v: Int64) -> Int64:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x & v):
                return x

    def fetch_or(self, mut perm: PermissionI64, v: Int64) -> Int64:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x | v):
                return x

    def fetch_xor(self, mut perm: PermissionI64, v: Int64) -> Int64:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x ^ v):
                return x

    def fetch_nand(self, mut perm: PermissionI64, v: Int64) -> Int64:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, ~(x & v)):
                return x

    def fetch_max(self, mut perm: PermissionI64, v: Int64) -> Int64:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x if x > v else v):
                return x

    def fetch_min(self, mut perm: PermissionI64, v: Int64) -> Int64:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, x if x < v else v):
                return x

    def into_inner(self, var perm: PermissionI64) -> Int64:
        var v = self.cell[].load()
        self.cell.free()
        return v


struct PermissionBool(Movable, Defaultable):
    """The permission to use one PAtomicBool (a token)."""

    def __init__(out self):
        pass


struct PAtomicBool(ImplicitlyCopyable, Movable):
    var cell: Pointer[Atomic[UInt8], MutUntrackedOrigin]

    def id(self) -> AtomicCellId:
        return AtomicCellId()

    def __init__(out self, mut perm: PermissionBool, v: Bool):
        self.cell = alloc[Atomic[UInt8]](1)
        self.cell.unsafe_write(Atomic[UInt8](UInt8(1) if v else UInt8(0)))

    def load(self, perm: PermissionBool) -> Bool:
        return self.cell[].load() != 0

    def store(self, mut perm: PermissionBool, v: Bool):
        self.cell[].store(UInt8(1) if v else UInt8(0))

    def compare_exchange(self, mut perm: PermissionBool, current: Bool, new: Bool) -> Bool:
        var expected = UInt8(1) if current else UInt8(0)
        return self.cell[].compare_exchange(expected, UInt8(1) if new else UInt8(0))

    def compare_exchange_weak(self, mut perm: PermissionBool, current: Bool, new: Bool) -> Bool:
        return self.compare_exchange(perm, current, new)

    def swap(self, mut perm: PermissionBool, v: Bool) -> Bool:
        while True:
            var old = self.cell[].load()
            var expected = old
            if self.cell[].compare_exchange(expected, UInt8(1) if v else UInt8(0)):
                return old != 0

    def fetch_and(self, mut perm: PermissionBool, v: Bool) -> Bool:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, UInt8(1) if (x != 0) and v else UInt8(0)):
                return x != 0

    def fetch_or(self, mut perm: PermissionBool, v: Bool) -> Bool:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, UInt8(1) if (x != 0) or v else UInt8(0)):
                return x != 0

    def fetch_xor(self, mut perm: PermissionBool, v: Bool) -> Bool:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, UInt8(1) if (x != 0) != v else UInt8(0)):
                return x != 0

    def fetch_nand(self, mut perm: PermissionBool, v: Bool) -> Bool:
        while True:
            var x = self.cell[].load()
            var expected = x
            if self.cell[].compare_exchange(expected, UInt8(1) if not ((x != 0) and v) else UInt8(0)):
                return x != 0

    def into_inner(self, var perm: PermissionBool) -> Bool:
        var v = self.cell[].load() != 0
        self.cell.free()
        return v


# ---- Phase 5e: atomic invariants (vstd `invariant::AtomicInvariant`, `open_atomic_invariant!`)
#
#     @spec
#     def counter_inv(k: AtomicCellId, p: PermissionU64) -> Bool: ...   # the predicate, by name
#     var inv = AtomicInvariant[AtomicCellId, PermissionU64, "counter_inv"](a.id(), perm^)
#     with open_atomic_invariant(inv) as perm:       # the token, for one atomic operation
#         v = a.load(perm)
#
# Several tasks may share `inv` (read-only); each opening holds the token for one atomic step.


struct AtomicInvariant[K: ImplicitlyCopyable, V: Movable & Defaultable & Deinitable, pred: StaticString](Movable):
    """A token kept under the predicate `pred(k, token)` (vstd `AtomicInvariant<K, V, Pred>`)."""

    def __init__(out self, k: Self.K, var v: Self.V):
        pass


struct OpenedInvariant[V: Movable & Defaultable & Deinitable](Movable):
    def __init__(out self):
        pass

    def __enter__(mut self) -> Self.V:
        return Self.V()

    def __exit__(mut self):
        pass


def open_atomic_invariant[K: ImplicitlyCopyable, V: Movable & Defaultable & Deinitable, pred: StaticString](
    inv: AtomicInvariant[K, V, pred]
) -> OpenedInvariant[V]:
    return OpenedInvariant[V]()
