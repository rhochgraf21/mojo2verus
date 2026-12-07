# Writing Proofs in mojo2verus

## Background

`mojo2verus` works by having you annotate your mojo code with proofs. 

It translates your annotated Mojo into Verus and checks one function at a time. `mojo2verus` are removed during `mojo build`, so they don't impact your binary or code speed. 

```sh
mojo2verus check file.mojo          # Verify a file
mojo2verus check --diff file.mojo   # Verify, then check output against `mojo run`
mojo2verus translate file.mojo      # Print the generated Verus (Rust) code
```

---

## starting from zero annotations

You do not need to write specs to get value from `mojo2verus`. On plain Mojo code, the verifier automatically checks for integer overflow, division by zero, out-of-bounds indexing, and infinite loops.

Consider the classic scenario of finding the midpoint between two array indices:

```mojo
def midpoint(lo: Int, hi: Int) -> Int:
    return (lo + hi) // 2

```

Run `mojo2verus check` and this fails immediately. If `lo` and `hi` are large, `lo + hi` overflows `Int`. This is useful to know since it lets use rewrite the math to avoid the overflow. 

The natural progression would be to write:

```mojo
def midpoint(lo: Int, hi: Int) -> Int:
    return lo + (hi - lo) // 2

```

But this will error as well! Why? There's two hidden assumptions we might make about this code. First, we'd expect lo to be less than hi. Secondly, we might anticipate both lo and hi to be nonnegative.

There's also one more problem. Even if the prover had made those assumptions, our implementation still wouldn't have been proven *correct*, only free of the bugs mentioned in the previous sections. Ideally, we'd like to check other properties, like that the midpoint is between lo and hi.

Fortunately, `mojo2verus` provides two utilities for proving these:

* `@requires(...)` states what callers must guarantee before calling the function.
* `@ensures(...)` states what the function guarantees when it returns, with `result` naming the return value.

In this case, we use a requires statement to state that we'll assume every caller of this function follows that all lo and hi values are nonnegative and lo <= hi. We use an ensures statement to have the prover confirm all results are between lo and hi. 

```
@requires(0 <= lo and lo <= hi)
@ensures(lo <= result and result <= hi)
def midpoint(lo: Int, hi: Int) -> Int:
     return lo + (hi - lo) // 2
```

We now have a function with many desirable proven properties (given its contract is followed)! 

### Why `@ensures` matters

`@ensures` is especially useful since it allows other proofs to rely on the properties it guarantees. 

In `mojo2verus`, verification is strictly **modular**: when function `A` calls function `B`, the verifier never reads `B`'s body. Instead, it reads `B`'s contract.

```mojo
@requires(0 <= lo and lo <= hi and hi < len(xs))
def peek_middle(xs: List[Int], lo: Int, hi: Int) -> Int:
    var mid = midpoint(lo, hi)
    return xs[mid]

```

In this function, the List access `xs[mid]` could be an out of bounds access if `mid` is outside of the range. How would the prover know if this is the case? Here, `midpoint`'s `@ensures` promises that `lo <= result and result <= hi`, so we know the list cannot be accessed out of bounds. Without `@ensures`, the verifier would know nothing about `mid` and would reject `xs[mid]` as a potential out-of-bounds read.

### Functions that raise

Sometimes a function can't just assume its inputs are valid, it has to check them at runtime and raise an error if something goes wrong.

Suppose we write a function to withdraw money from an account:

```mojo
@requires(balance >= 0 and amount >= 0)
@ensures(result == balance - amount)
def withdraw(balance: Int, amount: Int) raises -> Int:
    if amount > balance:
        raise "insufficient funds"
    return balance - amount

```

Now imagine a caller who *already* checked that `amount` is at most `balance` before calling `withdraw`. We know it won't raise—so ideally, we shouldn't have to wrap the call in a `try` block.

How would the verifier know it's safe to skip `try`? Remember, it never reads `withdraw`'s body, so it has no idea *when* `withdraw` raises. It would need some kind of annotation to tell it.

Fortunately, `mojo2verus` gives us two annotations for error paths:

* `@raises_if(c)` tells the verifier the function raises **if and only if** `c` is true.
* `@ensures_err(e)` lets you state properties about the raised `error` itself.

```mojo
@requires(balance >= 0 and amount >= 0)
@raises_if(amount > balance)
@ensures(result == balance - amount)
def withdraw(balance: Int, amount: Int) raises -> Int:
    if amount > balance:
        raise "insufficient funds"
    return balance - amount

```

With `@raises_if(amount > balance)` in place, any caller that rules out `amount` being greater than `balance` can call `withdraw` directly with no `try` boilerplate.

---

## Keeping structs valid with `@wf`

Imagine we're building a rate-limiting `TokenBucket` struct. A bucket always has a positive `capacity`, and its current `tokens` should always stay between `0` and `capacity`.

You *could* copy-paste that rule into `@requires` and `@ensures` on every single method of the struct. Of course, that gets repetitive fast... and would be pretty easy to miss one... If only there were a better way where you could annotate the structure itself.

As it turns out, you can! `mojo2verus` lets you put struct-wide rules in `@wf(...)` (short for *well-formed*). Here's how it works:

* Constructors (`__init__`) and `mut` methods have to prove the `@wf` rule holds when they finish.
* Every other method gets to assume it holds on entry.

```mojo
@wf(self.capacity > 0 and 0 <= self.tokens and self.tokens <= self.capacity)
struct TokenBucket:
    var tokens: Int
    var capacity: Int

    @requires(capacity > 0)
    def __init__(out self, capacity: Int):
        self.tokens = capacity
        self.capacity = capacity

    @ensures(0 <= result and result <= self.capacity)
    def remaining(self) -> Int:
        return self.tokens

    @requires(n >= 0)
    def take(mut self, n: Int) -> Bool:
        if n > self.tokens:
            return False
        self.tokens -= n
        return True

```

Notice how clean `remaining` and `take` become. Because `TokenBucket` enforces its invariant across every mutation, `remaining` proves its bounds with no preconditions at all, and `take` can never underflow `self.tokens`.

---

## Verifying loops

So far we've only looked at non-iterative code. What happens when we add a loop?

Consider a simple function that counts how many numbers in a list are positive:

```mojo
@requires(len(xs) < 1000000)
@ensures(0 <= result and result <= len(xs))
def count_positive(xs: List[Int]) -> Int:
    var i = 0
    var count = 0
    while i < len(xs):
        if xs[i] > 0:
            count += 1
        i += 1
    return count

```

Run `mojo2verus check` and this will fail! Why?

In truth, **the verifier never actually runs loops**. Instead of stepping through `i = 0, 1, 2...`, it drops into an arbitrary iteration. From its point of view, `i` and `count` could be *anything* at the start of an iteration, so it can't tell whether `xs[i]` is in bounds, whether `count += 1` might overflow, or even whether the loop will ever stop. How can we provide the verifier enough information to prove facts about the loop? 

To help it out, every `while` loop needs two annotations:

* `invariant(...)` states facts that stay true before and after every iteration (including basic bounds on your loop counters).
* `decreases(...)` gives a nonnegative expression that gets smaller every iteration, proving the loop eventually terminates.

In `count_positive`, two facts stay true on every pass: `i` stays between `0` and `len(xs)`, and `count` can never exceed how many elements we've looked at so far (`i`). Meanwhile, `len(xs) - i` shrinks by 1 every iteration:

```mojo
@requires(len(xs) < 1000000)
@ensures(0 <= result and result <= len(xs))
def count_positive(xs: List[Int]) -> Int:
    var i = 0
    var count = 0
    while i < len(xs):
        invariant(0 <= i and i <= len(xs))
        invariant(0 <= count and count <= i)
        decreases(len(xs) - i)
        if xs[i] > 0:
            count += 1
        i += 1
    return count

```

Now the verifier has everything it needs: `i` is always in bounds for `xs[i]`, `count` stays below `1000000` so `count += 1` can't overflow, and when the loop finishes with `i == len(xs)`, `count` is guaranteed to be at most `len(xs)`.

### Mutating collections: `old`, `ghost`, and `trigger`

Now let's try a slightly harder loop: mutating a list in place by adding `delta` to every element in `samples`.

Right away, we run into two new questions:

1. **How do we talk about the list's starting values?** Once the loop starts changing `samples`, its original values are gone. In `@ensures`, we can write `old(samples)` to refer to the value on entry. Inside the function body, we can save a proof-only snapshot with `var orig = ghost(samples)` (which gets stripped before `mojo build`).
2. **How do we talk about *every* element of the list?** We use `forall(Int, lambda j: implies(condition, fact))` to say "for every index `j`, if `condition` holds, then `fact` holds."

So the natural progression is to write two invariants: everything before `i` has already been updated, and everything from `i` onward still matches `orig`:

```mojo
invariant(forall(Int, lambda j: implies(0 <= j and j < i, samples[j] == orig[j] + delta)))
invariant(forall(Int, lambda j: implies(i <= j and j < len(samples), samples[j] == orig[j])))

```

But if you run this, the overflow check on `samples[i] += delta` *still* fails! 

There's an important quirk to know about how the underlying solver handles `forall`. Checking every `forall` rule against every possible integer would grind verification to a halt. Instead, the solver waits until it sees a specific pattern in your code, a **"trigger"**, before applying the rule.

If a `forall` is clearly true but the solver seems to ignore it, wrap the key lookup in `trigger(...)`. Here, wrapping `samples[j]` tells the solver: *"whenever you see an element access like `samples[i]`, apply this invariant."*

```mojo
@requires(0 <= delta and delta <= 100)
@requires(forall(Int, lambda i: implies(0 <= i and i < len(samples), samples[i] <= 1000)))
@ensures(len(samples) == len(old(samples)))
@ensures(forall(Int, lambda i: implies(0 <= i and i < len(samples), samples[i] == old(samples)[i] + delta)))
def apply_offset(mut samples: List[Int], delta: Int):
    var orig = ghost(samples)
    for i in range(len(samples)):
        invariant(len(samples) == len(orig))
        invariant(forall(Int, lambda j: implies(0 <= j and j < i, samples[j] == orig[j] + delta)))
        invariant(forall(Int, lambda j: implies(i <= j and j < len(samples), trigger(samples[j]) == orig[j])))
        samples[i] += delta

```

Once the solver triggers on `samples[i]`, it immediately sees `samples[i] == orig[i]`, knows `orig[i]` is at most `1000`, and proves `samples[i] += delta` won't overflow.

---

## When the solver gets stuck

You *will* run into proofs that fail even when your code is completely right. Usually it means the solver either lost track of a fact partway through your function, or hit a kind of math it doesn't solve automatically.

### Debugging a failed proof

When a function refuses to verify, it's helpful to narrow it down:

1. **Drop `prove(e)` lines through the function.** Think of `prove(...)` like print debugging for proofs. Place checks for facts you *expect* to be true until one fails; the first failure shows the exact line where the solver lost track.
2. **Test a hunch with `assume(e)`.** If you think one missing fact is blocking everything else, temporarily `assume` it to see if the rest of the function passes. `assume` is trusted, so always delete it once you find the real proof.
3. **Split the function up.** Large functions are much harder for the solver to reason about. Factoring part of the work into a smaller helper with its own contract often fixes things immediately.
4. **Read the generated Verus.** Run `mojo2verus translate file.mojo` to see the exact Rust/Verus code the verifier is checking.

### Nonlinear math and bitvectors

The default solver is great at linear arithmetic (`+` and `-`). However, multiplying or dividing two variables or doing bitwise math (`&`, `|`, `^`) can make general solvers painfully slow, so `mojo2verus` doesn't attempt them automatically.

For example, even if you know `width` and `height` are both at most `4096`, the solver won't automatically conclude that `width * height` is at most `16777216`. Similarly, it won't automatically know that masking with `addr & 4095` gives the same result as `addr % 4096`.

To solve these, give the verifier a `prove(...)` hint that switches to a specialized solver:

```mojo
@requires(0 <= width and width <= 4096 and 0 <= height and height <= 4096)
@ensures(result <= 16777216)
def pixel_count(width: Int, height: Int) -> Int:
    prove(
        width * height <= 4096 * 4096,
        by=nonlinear,
        requires=(0 <= width, width <= 4096, 0 <= height, height <= 4096),
    )
    return width * height

@ensures(result == addr % 4096)
def page_offset(addr: UInt32) -> UInt32:
    prove(addr & 4095 == addr % 4096, by=bit_vector)
    return addr & 4095

```

Look at what `page_offset` gets us: at runtime, your compiled Mojo runs the fast bitwise mask `addr & 4095`, while the proof guarantees it always matches `addr % 4096`.

---

## Spec functions and induction lemmas

Eventually, you'll want to write a contract about a mathematical concept that doesn't fit into a single expression, like powers of two, list sums, or sortedness.

That's what `@spec` functions are for. A `@spec` function is pure math: it never runs at runtime, uses unbounded integers (so you don't have to worry about overflow), and can recurse as long as you provide `@decreases`.

Let's define `pow2(n)` as a `@spec` function:

```mojo
@spec
@decreases(n)
def pow2(n: Int) -> Int:
    if n <= 0:
        return 1
    return 2 * pow2(n - 1)

```

Obviously, `pow2(n)` is always at least `1` for any nonnegative `n`. Yet if you try to write `@ensures(pow2(n) >= 1)` on a function, the verifier will fail! Why?

To stay fast, the solver only unfolds a recursive `@spec` function **one step**. It can easily verify `pow2(0) == 1` or `pow2(1) == 2`, but it won't unroll `pow2(n)` across arbitrarily many steps on its own.

To prove a property for *all* `n`, we teach the solver using induction: write a `@proof` lemma that calls itself recursively via `use_lemma(...)`.

```mojo
@proof
@requires(n >= 0)
@ensures(pow2(n) >= 1)
@decreases(n)
def lemma_pow2_pos(n: Int):
    if n > 0:
        use_lemma(lemma_pow2_pos(n - 1))

@requires(n >= 0)
@ensures(pow2(n) >= 1)
def bucket_count(n: Int):
    use_lemma(lemma_pow2_pos(n))

```

In `lemma_pow2_pos`, if `n == 0` the solver unfolds one step and sees `pow2(0) == 1`. If `n` is greater than `0`, calling `use_lemma(lemma_pow2_pos(n - 1))` hands the solver `pow2(n - 1) >= 1`, and unfolding one step of `pow2(n)` immediately proves `2 * pow2(n - 1) >= 1`.

If you ever need to lift a lemma about a single value `x` into a `forall`, pass it to `prove`:

```mojo
prove(forall(Int, lambda n: implies(n >= 0, pow2(n) >= 1)), by=lemma_pow2_pos(n))

```

---

## Enforcing protocols with linear ghost types

Earlier, we used `ghost(e)` to take a proof-only snapshot of a list. Plain ghost values are just math. You can copy them, ignore them, or let them go out of scope.

Now consider a different problem. Suppose you're writing a `transfer(src, dst, amount)` function, and you want the compiler to guarantee that every dollar debited from `src` is credited to `dst` before the function returns (so nobody can accidentally add an early `return` halfway through and lose money.)

Plain `@requires` and `@ensures` only check the start and end of a function. What if we want a proof object that tracks *steps along the way*, and physically stops the function from returning until the protocol is complete?

That's what a `@ghost` struct (a Verus *tracked* struct) is for. Its fields are spec-only and its methods are proof code, so it disappears at compile time. Yet because it stays visible to Mojo's ownership system, two checkers work together:

* Mojo's ownership checker stops you from dropping or reusing a moved token.
* Verus stops you from copying it or leaking ghost data into real runtime code.

Add `@explicit_destroy` and `not Deinitable`, and the token becomes **linear**—meaning the function *cannot return* until it explicitly consumes the token through a `deinit self` method.

Let's use this to build a `BalanceTicket` that enforces double-entry accounting at compile time:

```mojo
@ghost
@explicit_destroy("transfer must be balanced before returning")
struct BalanceTicket(Movable, not Deinitable):
    var net: Int

    @ensures(self.net == 0)
    def __init__(out self):
        self.net = 0

    @ensures(self.net == old(self).net - amount)
    def debit(mut self, amount: Int):
        self.net -= amount

    @ensures(self.net == old(self).net + amount)
    def credit(mut self, amount: Int):
        self.net += amount

    @requires(self.net == 0)
    def close(deinit self):
        pass

@requires(0 <= amount and amount <= src and dst <= 1000000 - amount)
def transfer(mut src: Int, mut dst: Int, amount: Int):
    var ticket = BalanceTicket()
    src -= amount
    ticket.debit(amount)
    dst += amount
    ticket.credit(amount)
    ticket^.close()

```

Look at what happens if someone breaks this function:

* If they return early right after `src -= amount`, Mojo refuses to compile because `ticket` was never destroyed.
* If they credit the wrong amount, Verus rejects `ticket^.close()` because `self.net` is not `0`.

And at runtime? `BalanceTicket` vanishes completely. Zero bytes allocated, zero instructions executed. Pretty nice.

---

## Pointers and permissions

Raw pointers are notoriously hard to verify. Why? Because a pointer is just an address. Anyone can copy that address, write through one copy, and silently invalidate what another function thought was stored there.

Fortunately, we just saw the exact tool we need to fix this: linear ghost tokens.

`m2v` splits a pointer (`PPtr`) or mutable cell (`PCell`) into two separate pieces:

* The **pointer** itself is a plain, copyable runtime address.
* Its **permission** (`PtrPointsTo`) is a linear ghost token that proves you own that memory and tracks the exact value currently stored there.

You can pass the pointer around freely, but to read, write, or free it, you have to present its permission. Because two `mut` permissions can never alias, verifying an in-place swap becomes straightforward:

```mojo
from m2v import PPtr, PtrPointsTo

@requires(pa.pptr() == a and pa.is_init())
@requires(pb.pptr() == b and pb.is_init())
@ensures(pa.pptr() == a and pa.is_init() and pa.value() == old(pb).value())
@ensures(pb.pptr() == b and pb.is_init() and pb.value() == old(pa).value())
def swap_ptrs(
    a: PPtr[Int], mut pa: PtrPointsTo[Int],
    b: PPtr[Int], mut pb: PtrPointsTo[Int],
):
    var tmp = a.read(pa)
    a.write(pa, b.read(pb))
    b.write(pb, tmp)

def main():
    var pa = PtrPointsTo[Int]()
    var a = PPtr[Int](pa, 10)
    var pb = PtrPointsTo[Int]()
    var b = PPtr[Int](pb, 20)
    swap_ptrs(a, pa, b, pb)
    prove(pa.value() == 20 and pb.value() == 10)
    print(a.into_inner(pa^), b.into_inner(pb^))

```

Notice the last line: `into_inner(pa^)` consumes the permission token and frees the allocation. Once `pa` is gone, it's impossible to read or write `a` again—use-after-free is ruled out at compile time.

### Tracking dynamic allocations

Passing around one or two permissions as arguments works great for `swap_ptrs`, but what if you're building an arena, pool, or linked list that allocates an arbitrary number of nodes? You can't give every node its own local variable.

Instead, store the permissions inside a `TrackedMap[K, V]` on a `@ghost` struct. You update regular ghost fields with `state.f = ghost(e)`, insert/remove linear tokens with the map's `tracked_*` methods, and tie the ghost state to your live pointers in `@wf`:

```mojo
@ghost
struct ArenaState(Movable):
    var slots: List[PPtr[Int]]
    var perms: TrackedMap[Int, PtrPointsTo[Int]]

def alloc(mut self, initial: Int) -> PPtr[Int]:
    var perm = PtrPointsTo[Int]()
    var p = PPtr[Int](perm, initial)
    self.gs.perms.tracked_insert(len(self.gs.slots), perm^)
    self.gs.slots = ghost(self.gs.slots + [p])
    return p

```

---

## Sharing state with atomics

Linear permissions work because only one owner holds a permission at a time. That's great for single-threaded code, but what happens when multiple concurrent tasks need to update the same atomic variable?

We can't just copy the permission for each task—that would bring data races right back.

Instead, `m2v` lets you lock the permission inside an `AtomicInvariant`, guarded by a named `@spec` rule that must *always* stay true. Whenever a task needs to touch the atomic, it temporarily borrows the permission using `with open_atomic_invariant(...)`. Inside that block, you get **one** atomic operation, and you have to prove the rule still holds before the block exits.

Here, `within_cap` guarantees an active-connection counter never exceeds `100`, no matter how many tasks contend on it:

```mojo
from m2v import PAtomicU64, PermissionU64, AtomicCellId, AtomicInvariant, open_atomic_invariant

@spec
def within_cap(k: AtomicCellId, p: PermissionU64) -> Bool:
    return p.patomic() == k and p.value() <= 100

def main():
    var perm = PermissionU64()
    var active = PAtomicU64(perm, 0)
    var inv = AtomicInvariant[AtomicCellId, PermissionU64, "within_cap"](active.id(), perm^)
    var cur: UInt64 = 0
    if cur < 100:
        with open_atomic_invariant(inv) as perm:
            var ok = active.compare_exchange(perm, cur, cur + 1)

```

Because we check `cur` is less than `100` before entering the block, `cur + 1` is at most `100`. Whether `compare_exchange` succeeds or fails, `within_cap` still holds when we put the permission back.

---

## Reference

### Token argument conventions

| Mojo | Verus | Meaning |
| --- | --- | --- |
| `t: T` | `Tracked<&T>` | read token |
| `mut t: T` | `Tracked<&mut T>` | update token |
| `var t: T`, called with `t^` | `Tracked<T>` | consume token |
| `var x = ghost(e)` | ghost local | copyable spec value |

### Permissioned memory & atomics

* **`PtrPointsTo` / `PCell` specs:** `pptr()` (or `id() == cell.id()` for `PCell`), `is_init()`, `is_uninit()`, `value()`.
* **Operations:** `read` (`borrow` for `PCell`), `write`, `put`, `take`, `replace`, `free(perm^)`, `into_inner(perm^)`.
* **Stored types:** integers, `Bool`, and `ImplicitlyCopyable` structs (including `Optional[PPtr[Node]]`).
* **`TrackedMap[K, V]`:** `tracked_insert(k, tok^)`, `tracked_remove(k)`, `tracked_borrow(k)`, `tracked_borrow_mut(k)`.
* **Atomics:** use `m2v.PAtomic*` with sequentially consistent ordering (`std.atomic` and weaker orderings are rejected). After a join, only the invariant is known.

### Prelude lemmas (`use_lemma` only)

* **Modular math & casts:** `lemma_floormod_range(m)`, `lemma_mod_unique(n, q, r, m)`, `lemma_mod_add_mod`, `lemma_mod_below_twice`, `lemma_wrap_i64_id(x)`, `lemma_list_len_fits(xs)`.
* **Bits:** `pop_count`, `count_leading_zeros`, and `count_trailing_zeros` on typed integers or casts are modeled in specs, alongside `m2v_bitcount64(w, n)`. Lemmas: `lemma_popc_bits64(w)`, `lemma_ctz64(x)`, `lemma_ctz64_neg(x)`.
* **Pigeonhole:** `lemma_pigeonhole(a, b)` over two `List[Int]` values using `m2v_distinct(xs)` and `m2v_mem(xs, y)`.

### Solver notes & current limits

* **Triggers:** quantifiers whose bound variable appears only in an exponent (`2 ** k`) use the power expression as their trigger unless you supply `trigger()`.
* **Bitvectors:** `by=bit_vector` binds struct fields (`self.cap`) to locals automatically, and arithmetic operands to `&`, `|`, `^` inherit the other operand's bit width.
* **Not yet supported:** VerusSync tokenized state machines, local invariants, ghost fields directly on ordinary structs, `Ghost<T>`/`Tracked<T>` wrappers, reassigning token variables, multiple `__init__` overloads on `@ghost` structs, and passing tokens to `@spec` functions.

### All spec forms

| Mojo | Meaning |
|---|---|
| `@requires(e)`, `@ensures(e)` (`result`, `old(x)`), `@decreases(e)` | function contracts |
| `@spec`, `@proof` | spec function / lemma (erased before `mojo build`) |
| `invariant(e)`, `decreases(e)`, `loop_ensures(e)` | leading statements of a loop body |
| `prove(e)`, `prove(e, by=nonlinear, requires=(...))`, `prove(e, by=lemma(x))`, `assert e` | proof obligations |
| `by=bit_vector`, `by=compute` | bit-vector reasoning; proof by evaluation |
| `assume(e)`, `use_lemma(f(x))`, `var g = ghost(e)`, `reveal(f)` | proof steps (`assume` is reported as trusted) |
| `forall(Int, lambda i: ...)`, `exists(...)`, `implies(a, b)`, `iff(a, b)` | spec logic |
| `@ensures_err(e)` (`error`), `@raises_if(c)` | contracts on the error path of a `raises` function |
| `loop_index()`, `loop_iter()` | inside a `for` loop's invariants: the index of the next element; the iterator |
| `@wf(e)` on a struct | type invariant: required of every argument of that type, re-established by `mut` arguments and `__init__` |
| `f.requires(x)`, `f(x)` in specs | for a function-valued parameter `f`: its precondition, and its result |
| `filter(xs, lambda x: p)`, `map(xs, lambda x: f)` | sequence filter/map in specs (exact specs of comprehensions) |
| `@measure(e)` on an iterator struct | termination measure: every successful `__next__` must decrease it |
| `@wrapping` on a function, `check --wrapping` | Mojo's wrapping integer semantics instead of proving no overflow |
| `@invariant(e)` on a `vectorize` body | the vectorize loops' invariant; the body's index argument is the next index to process |
| `valid(p, n)`, `initialized(p, n)`, `unchanged_except(p, n)`, `p[unsafe_offset=k]` | pointer specs: bounds, initialization, modifies clause, contents |
| `live(p)`, `start(p)`, `cells(p)`, `init(p, k)`, `@modifies(p)` | ghost-heap specs for untracked pointers |
| `@trusted` | the body is not verified; reported as trusted |

More examples of every form are in `tests/pass`.
