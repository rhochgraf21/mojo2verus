# Writing Proofs in mojo2verus

`mojo2verus` is a tool for verifying the correctness of Mojo code. It builds on Verus, a program verifier for Rust, by first converting Mojo code into Rust. Verus then uses theorem proving to verify the specifications you wrote in your Mojo code on the equivalent Rust version.

In this guide, we will discuss the concepts necessary to write proofs with `mojo2verus`. You should know Mojo, but you don't need to know Rust or Verus. If you haven't installed the tools yet, start with the [README](../README.md#install).

We also encourage you to read the [Verus documentation](https://verus-lang.github.io/verus/guide/overview.html) and [star Verus on GitHub](https://github.com/verus-lang/verus). 

If you build on mojo2verus, please cite the original Verus work.

```
Andrea Lattuada, Travis Hance, Jay Bosamiya, Matthias Brun, Chanhee Cho, Hayley LeBlanc, Pranav Srinivasan, Reto Achermann, Tej Chajed, Chris Hawblitzel, Jon Howell, Jacob R. Lorch, Oded Padon, and Bryan Parno. 2024. Verus: A Practical Foundation for Systems Verification. In Proceedings of the ACM SIGOPS 30th Symposium on Operating Systems Principles (SOSP '24). Association for Computing Machinery, New York, NY, USA, 438–454. https://doi.org/10.1145/3694715.3695952

Andrea Lattuada, Travis Hance, Chanhee Cho, Matthias Brun, Isitha Subasinghe, Yi Zhou, Jon Howell, Bryan Parno, and Chris Hawblitzel. 2023. Verus: Verifying Rust Programs using Linear Ghost Types. Proc. ACM Program. Lang. 7, OOPSLA1, Article 85 (April 2023), 30 pages. https://doi.org/10.1145/3586037
```

## Contents

- [Overview](#overview)

**Fundamentals**

- [Getting started](#getting-started)
- [Preconditions and postconditions](#preconditions-and-postconditions)
- [Executable code and ghost code](#executable-code-and-ghost-code)
- [prove and assume](#prove-and-assume)
- [Functions that raise](#functions-that-raise)
- [Struct invariants](#struct-invariants)
- [Loops and invariants](#loops-and-invariants)
- [forall and triggers](#forall-and-triggers)
- [Loops that modify a list](#loops-that-modify-a-list)

**Proof development**

- [Using prove and assume to develop proofs](#using-prove-and-assume-to-develop-proofs)
- [Nonlinear arithmetic and bitwise operations](#nonlinear-arithmetic-and-bitwise-operations)
- [Recursive spec functions and proofs by induction](#recursive-spec-functions-and-proofs-by-induction)
- [Checklist: what to do when proofs go wrong](#checklist-what-to-do-when-proofs-go-wrong)

**Ownership and concurrency**

- [Linear ghost types](#linear-ghost-types)
- [Pointers and permissions](#pointers-and-permissions)
- [Atomics](#atomics)

**[Reference](#reference)**

## Overview

Using `mojo2verus` requires writing code with concepts borrowed from Verus. For example, there are syntactical extensions for writing specifications and proofs, such as `@requires` (a formal specification of the function's preconditions) and `@ensures` (a formal specification of the function's postconditions). These are written as ordinary Mojo expressions alongside your code. 

`mojo2verus` tries to give you as much for free as possible. Even without writing a single annotation, you get checks for integer overflow, division by zero, and out-of-bounds indexing. All annotations are removed before your program is built, so there is no runtime cost.

The proofs themselves are done by an automated theorem prover called Z3, also known as an *SMT solver*. The solver can prove many simple facts, such as facts about integer addition, with no help from you. More complex proofs take effort from both of you. For example, the solver can't work out on its own why a loop is correct, but it can check your explanation. A lot of this guide is about knowing which parts the solver can do, and how to fill in the parts it can't.

## Getting started

Let's run `mojo2verus` on a small function. Consider the classic scenario of finding the midpoint between two array indices. Save the following as `midpoint.mojo`:

```mojo
def midpoint(lo: Int, hi: Int) -> Int:
    return (lo + hi) // 2
```

Then ask `mojo2verus` to check it:

```sh
mojo2verus check midpoint.mojo
```

This fails immediately:

```
FAILED at verus: midpoint.mojo
error: possible arithmetic underflow/overflow
  --> out/crate/main.rs:40:30    [mojo: midpoint.mojo:2:5]
   |
40 |     return mojo_floordiv_i64((lo + hi), 2i64);
   |                              ^^^^^^^^^
```

The code in the error is the Rust that `mojo2verus` generated from our function. The location in our own file is on the right: `midpoint.mojo`, line 2. The `^^^` marks the problem, which is the addition `lo + hi`.

Why is that a problem? An `Int` has 64 bits, so it can't be larger than `2 ** 63 - 1`. If `lo` and `hi` are both `2 ** 62`, then `lo + hi` is `2 ** 63`, which is one too large. The midpoint itself would fit, but we never get that far.

This is useful to know, since it lets us rewrite the math to avoid the overflow. The natural progression would be to write:

```mojo
def midpoint(lo: Int, hi: Int) -> Int:
    return lo + (hi - lo) // 2
```

But this will error as well!

```
error: possible arithmetic underflow/overflow
   |
   |     return lo + (hi - lo) // 2
   |                  ^^^^^^^
```

(From here on we'll shorten the errors, and show the Mojo code instead of the generated Rust.)

Why? You could imagine inputs where `lo` is the smallest `Int` and `hi` is the largest, and then `hi - lo` overflows. Of course, nobody would call `midpoint` with those values, since they aren't array indices. But that's an assumption in our heads, and it isn't written down anywhere that Verus can see. The next section shows how to write it down.

## Preconditions and postconditions

A function's specification says what the function needs from its caller, and what the caller gets in return. These are called preconditions and postconditions.

### Preconditions

Let's continue with a function that finds the midpoint between two array indices:

```mojo
def midpoint(lo: Int, hi: Int) -> Int:
    return lo + (hi - lo) // 2
```

Verus rejects this, because `hi - lo` overflows if `lo` is a very large negative number and `hi` is a very large positive one. There are two hidden assumptions in this code: `lo` and `hi` are nonnegative, and `lo` is at most `hi`. We can state them as a *precondition*, using `@requires`:

```mojo
@requires(0 <= lo and lo <= hi)
def midpoint(lo: Int, hi: Int) -> Int:
    return lo + (hi - lo) // 2
```

This time, verification succeeds. With `0 <= lo <= hi`, the difference `hi - lo` is always between `0` and `hi`, so it fits in an `Int`.

A precondition isn't free, though. Now every caller has to satisfy it. Suppose we get the arguments the wrong way around:

```mojo
def main():
    print(midpoint(10, 2))
```

Verus reports an error at the call:

```
error: precondition not satisfied
   |
   | @requires(0 <= lo and lo <= hi)
   |           -------------------- failed precondition
...
   |     print(midpoint(10, 2))
   |           ^^^^^^^^^^^^^^^
```

If we call `midpoint(2, 10)` instead, verification succeeds.

### Postconditions

So far, Verus has only proved that `midpoint` doesn't overflow. It hasn't proved that the result is the midpoint. In fact, this version verifies too:

```mojo
@requires(0 <= lo and lo <= hi)
def midpoint(lo: Int, hi: Int) -> Int:
    return lo
```

This is clearly wrong, but we never told Verus what `midpoint` is supposed to compute. We can do that with a *postcondition*, using `@ensures`. In a postcondition, `result` is the return value.

```mojo
@requires(0 <= lo and lo <= hi)
@ensures(result == (lo + hi) // 2)
def midpoint(lo: Int, hi: Int) -> Int:
    return lo
```

Now Verus catches the mistake:

```
error: postcondition not satisfied
   |
   | @ensures(result == (lo + hi) // 2)
   |          ------------------------ failed this postcondition
...
   |     return lo
   |     ^^^^^^^^^ at this exit
```

With the correct body, verification succeeds:

```mojo
@requires(0 <= lo and lo <= hi)
@ensures(result == (lo + hi) // 2)
def midpoint(lo: Int, hi: Int) -> Int:
    return lo + (hi - lo) // 2
```

### Modular verification

Postconditions are also how functions rely on each other. Suppose we use the midpoint as a list index:

```mojo
@requires(0 <= lo and lo <= hi and hi < len(xs))
def peek_middle(xs: List[Int], lo: Int, hi: Int) -> Int:
    var mid = midpoint(lo, hi)
    return xs[mid]
```

This verifies, which means that `xs[mid]` is always in bounds. How does Verus know? It doesn't look at the body of `midpoint`. Instead, it uses the specification:

1. When `peek_middle` calls `midpoint`, Verus checks that the arguments satisfy the precondition of `midpoint`.
2. After the call, Verus assumes the postcondition, so `mid == (lo + hi) // 2`. Since `lo` and `hi` are valid indices, `mid` is one too.

This is called *modular verification*. Each function is verified on its own, and we can change the body of `midpoint` without having to check `peek_middle` again, as long as `midpoint` still satisfies its specification.

The flip side is that if a postcondition leaves something out, callers can't use it. (`mojo2verus` helps with simple functions like `midpoint`, by adding a postcondition that describes the body for you. It can't do this for functions with loops, so there you have to write the postcondition yourself.)

## Executable code and ghost code

A verified file contains two kinds of code. *Executable code* is the ordinary Mojo code that gets compiled and run. *Ghost code* is there only for verification, and includes preconditions, postconditions and proofs.

One important difference between them is how integers work. Take a look at this function:

```mojo
@requires(0 <= lo and lo <= hi)
@ensures(result == (lo + hi) // 2)
def midpoint(lo: Int, hi: Int) -> Int:
    return lo + (hi - lo) // 2
```

The body is written as `lo + (hi - lo) // 2`, because `lo + hi` could overflow. But the postcondition uses `lo + hi`! Why doesn't Verus complain about that one?

The answer is that integers in specifications are mathematical integers, which can be arbitrarily large. We can see this in the generated Rust. Save the function as `midpoint.mojo` and run `mojo2verus translate midpoint.mojo`. The postcondition looks like this:

```rust
((ret as int) == floordiv(((lo as int) + (hi as int)), 2int)),
```

Here `ret` is the result. The executable type is `i64`, a signed 64-bit integer, and `int` is Verus's type for mathematical integers. Everything is converted to `int` first, so the addition can't overflow.

This is what makes the specification worth having. We can write it as the obvious formula, and leave it to Verus to prove that our less obvious code computes the same thing.

### Building your program

Ghost code isn't part of the Mojo language, so `mojo build` will reject a file that contains it. Use `mojo2verus build` instead. It verifies the file, removes the ghost code, and builds what's left.

A program needs a `main` function, so let's add one to `midpoint.mojo`:

```mojo
def main():
    print(midpoint(2, 10))
```

Now we can build and run it:

```sh
mojo2verus build midpoint.mojo
./midpoint
```

This prints `6`. If the file doesn't verify, `mojo2verus build` reports the errors and doesn't write a program.

## prove and assume

While `@requires` and `@ensures` connect functions together, `prove` states a fact in the middle of a function, and asks Verus to prove it.

We can use it to see what Verus knows at each point in the code. All of these succeed:

```mojo
@requires(0 <= lo and lo <= hi)
@ensures(result == (lo + hi) // 2)
def midpoint(lo: Int, hi: Int) -> Int:
    prove(0 <= lo and lo <= hi)
    var half = (hi - lo) // 2
    prove(0 <= half and half <= hi - lo)
    var mid = lo + half
    prove(lo <= mid and mid <= hi)
    return mid
```

This is a good way to picture what Verus does. It goes through the function from top to bottom, and at each point it has a collection of facts. At the start, the only facts are the precondition and the types of the arguments. Each statement adds more facts, and each check has to be proved from the facts collected so far.

If a fact can't be proved, Verus reports an error. For example, if we add `prove(half >= 1)` after `half` is computed:

```
error: assertion failed
   |
   |     prove(half >= 1)
   |           ^^^^^^^^^ assertion failed
```

That's because `half` is zero when `lo` and `hi` are equal. The solver searches for values like these, which fit all the known facts but break the check. When it proves something, it means that no such values exist.

`prove` has a counterpart called `assume`, which tells Verus to accept a fact without proving it. This is dangerous, because the fact might not be true. By assuming something false, you can prove anything you want:

```mojo
def f():
    assume(False)
    prove(2 + 2 == 5)  # succeeds
```

`assume` is still useful while you're developing a proof, and we'll see how in [Using prove and assume to develop proofs](#using-prove-and-assume-to-develop-proofs). A finished proof shouldn't contain any. To remind you, `mojo2verus check` lists each `assume` as `TRUSTED`, and reports the file as `verified except trusted parts`.

## Functions that raise

Sometimes a function can't just assume that its inputs are valid. It has to check them, and raise an error if something goes wrong.

Suppose we write a function to withdraw money from an account:

```mojo
@requires(balance >= 0 and amount >= 0)
@raises_if(amount > balance)
@ensures(result == balance - amount)
def withdraw(balance: Int, amount: Int) raises -> Int:
    if amount > balance:
        raise "insufficient funds"
    return balance - amount
```

If we had written `@requires(amount <= balance)`, the caller would have to rule out the error, and `withdraw` would never raise. Here we want `withdraw` to handle it, so we use `@raises_if` to say when it raises.

`@raises_if(amount > balance)` means that the function raises **if and only if** `amount > balance`. Verus checks both directions. Suppose we make an off-by-one mistake, and write `if amount >= balance` in the body. Now `withdraw` also raises when `amount == balance`, and Verus rejects it.

`@ensures` only applies when the function returns normally. To say something about the error, use `@ensures_err(e)`, where `error` is the error that was raised.

Mojo doesn't know about `@raises_if`, so callers still have to handle or propagate the error, even when Verus can prove that it won't happen.

## Struct invariants

Often, the methods of a struct only work if its fields satisfy some property. For example, imagine we're building a rate limiter that hands out tokens from a bucket. The number of tokens should always stay between `0` and the bucket's capacity.

Let's start with a constructor and a method that returns the number of tokens:

```mojo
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
```

Verus can't prove the postcondition of `remaining`:

```
error: postcondition not satisfied
   |
   |     @ensures(0 <= result and result <= self.capacity)
   |              --------------------------------------- failed this postcondition
...
   |         return self.tokens
   |         ^^^^^^^^^^^^^^^^^^ at this exit
```

The constructor does create a full bucket, but `remaining` is verified on its own. As far as Verus knows, `self` could be any `TokenBucket`, including one with -5 tokens.

We *could* add a precondition to `remaining`, and to every other method. Of course, that gets repetitive fast. Instead, `mojo2verus` lets us write the property once, on the struct, using `@wf` (short for *well-formed*). This is called a *struct invariant*. While we're at it, let's add a method that takes tokens out of the bucket:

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

Now everything verifies. Every method can assume the invariant when it's called, which is what `remaining` was missing. In return, the constructor and every method with `mut self` must prove that the invariant holds when they return.

That's why `take` has a precondition. Without `n >= 0`, Verus reports that `take` doesn't preserve the invariant. Can you see why? On a full bucket of capacity 10, `take(-1)` would leave 11 tokens.

## Loops and invariants

Loops are where Verus needs the most help from you. Consider a simple function that counts how many numbers in a list are positive. We'd like to prove that the count is at most the length of the list.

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

(Let's use a million as a convenient limit for the list length.)

The first thing Verus asks for is a reason why the loop ends:

```
error: loop must have a decreases clause
```

A `decreases` clause is an expression that gets smaller on every iteration and never goes below zero. Here, we can use the number of elements that are left, so we add `decreases(len(xs) - i)` as the first line of the loop. Now Verus gets further, but reports three more errors:

```
error: postcondition not satisfied
   |     return count
error: assertion failed
   |         if xs[i] > 0:
error: possible arithmetic underflow/overflow
   |             count += 1
```

This may seem strange. `i` starts at zero and only goes up, so how could `xs[i]` be out of bounds?

The problem is that Verus doesn't know how many times the loop will run, so it can't follow `i` through `0, 1, 2...` one step at a time. Instead, it checks the loop body once, for an arbitrary iteration. It makes no assumptions about the variables that the loop changes. As far as Verus knows, `i` could be -7 and `count` could be the largest `Int`.

To fix this, we have to tell Verus what is true on *every* iteration. This is called a *loop invariant*. Let's start with `i`:

<!-- excerpt -->
```mojo
while i < len(xs):
    invariant(0 <= i and i <= len(xs))
    decreases(len(xs) - i)
```

This takes care of `xs[i]`. The other two errors are about `count`, so we need an invariant for `count` too.

### Devising an invariant

What do we know about `count`? The postcondition says that it's at most `len(xs)`, so let's try that first:

<!-- excerpt -->
```mojo
invariant(0 <= count and count <= len(xs))
```

This doesn't work:

```
error: invariant not satisfied at end of loop body
   |
   |         invariant(0 <= count and count <= len(xs))
   |                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
```

But `count` really is at most `len(xs)` on every iteration! So why does this fail?

Verus checks an invariant in two steps. It must be true before the loop starts. Then, assuming that it's true at the start of some iteration, it must still be true at the end. The second step is the one that fails. Suppose the list has ten elements, with `i = 4` and `count = 10`. Our invariants allow this. If `xs[4]` is positive, `count` becomes 11, and the invariant is broken.

Of course, we could never have counted ten positive numbers after looking at four. That's the fact that Verus is missing: after looking at `i` elements, `count` is at most `i`.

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

It works! `count` and `i` both start at zero, and each iteration adds one to `i` and at most one to `count`, so `count <= i` stays true. When the loop ends, Verus knows that the invariants are true and that `i < len(xs)` is false. This means that `i == len(xs)`, so `count <= i` gives us `count <= len(xs)`, which is the postcondition.

This is a common pattern. To find a loop invariant, take the postcondition and ask what it says about the part of the work that's done so far.

## forall and triggers

To describe a list, we usually need to say something about all of its elements. We can do this with `forall`.

In this example, we add one to an element of a list. Without a precondition, the element could be the largest `Int`, and adding one would overflow. So we require that every element is at most 1000:

```mojo
@requires(len(xs) > 3)
@requires(forall(Int, lambda i: implies(0 <= i and i < len(xs), xs[i] <= 1000)))
def next_reading(xs: List[Int]) -> Int:
    return xs[3] + 1
```

You can read the `forall` as "for every integer `i`, if `i` is a valid index, then `xs[i]` is at most 1000." This verifies.

A `forall` stands for infinitely many facts, one for each integer:

```
...
if 2 is a valid index, then xs[2] <= 1000
if 3 is a valid index, then xs[3] <= 1000
if 4 is a valid index, then xs[4] <= 1000
...
```

The solver can't go through all of them, and we only need the one for `i = 3`. How does it find that one? It uses a *trigger*, which is a pattern taken from the `forall`. Here the trigger is `xs[i]`. The code contains `xs[3]`, which matches the pattern for `i = 3`, so the solver uses the fact for 3.

Usually Verus chooses the trigger for you. You can also choose it yourself, by wrapping an expression in `trigger(...)`. To see why the choice matters, suppose that each element now has its own limit, and we choose `limits[i]` as the trigger:

```mojo
@requires(len(xs) == len(limits) and len(xs) > 3)
@requires(forall(Int, lambda i: implies(0 <= i and i < len(xs), xs[i] <= trigger(limits[i]) and limits[i] <= 1000)))
def next_reading(xs: List[Int], limits: List[Int]) -> Int:
    return xs[3] + 1
```

This fails, even though the precondition says everything we need:

```
error: possible arithmetic underflow/overflow
   |
   |     return xs[3] + 1
   |            ^^^^^^^^^
```

The solver is looking for something of the form `limits[...]`, but the body only mentions `xs[3]`. Nothing matches, so the `forall` is never used.

There are two ways to fix this. The first is to choose a trigger that matches the code, which is `trigger(xs[i])`. The second is to mention an expression that matches the trigger we have. We can do that with `prove`:

```mojo
@requires(len(xs) == len(limits) and len(xs) > 3)
@requires(forall(Int, lambda i: implies(0 <= i and i < len(xs), xs[i] <= trigger(limits[i]) and limits[i] <= 1000)))
def next_reading(xs: List[Int], limits: List[Int]) -> Int:
    prove(limits[3] <= 1000)
    return xs[3] + 1
```

Both versions verify. If a proof fails and you have a `forall` that should have been enough, check that something in the code matches its trigger.

## Loops that modify a list

Now let's try a slightly harder loop: adding `delta` to every element of a list in place. We want to prove that every element ends up as its original value plus `delta`.

Right away, we run into two new questions:

1. **How do we talk about the original values?** Once the loop starts changing `samples`, they are gone. In a postcondition, we can write `old(samples)` for the list as it was when the function was called. Inside the body, we can save a copy with `var orig = ghost(samples)`. The copy is ghost code, so it's not in the program you build.
2. **How do we talk about all of the elements?** We use `forall(Int, lambda j: implies(P, Q))`, which says that for every integer `j`, if `P` is true then `Q` is true.

As with any loop, we need invariants that describe the work done so far. Before iteration `i`, all the elements before `i` have been changed:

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
        samples[i] += delta
```

This isn't enough. Among the errors is a possible overflow:

```
error: possible arithmetic underflow/overflow
   |
   |         samples[i] += delta
   |         ^^^^^^^^^^^^^^^^^^^
```

The precondition says that the original elements are at most 1000. But the loop changes `samples`, so Verus only knows what the invariants say about it, and they only cover the elements *before* `i`. They don't say anything about `samples[i]` itself. The missing fact is that the rest of the list hasn't changed yet:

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

This verifies. At the start of iteration `i`, the last invariant tells Verus that `samples[i]` still has its original value, so it's at most 1000. When the loop ends, `i` has reached the end of the list, so the second invariant covers every element, which gives us the postcondition.

The last invariant uses `trigger(samples[j])`, so that the `samples[i]` in the loop body makes the solver use it. Without it, Verus chooses `orig[j]` as the trigger. The loop body never mentions `orig`, so we would be back to the same overflow error. The section on [forall and triggers](#forall-and-triggers) explains this in more detail.

## Using prove and assume to develop proofs

You *will* run into proofs that fail even when your code is completely right. This section walks through how to track down the problem, by using `prove` and `assume` to ask Verus questions.

Here's a function that computes the percentage of positive numbers in a list, with the help of another function that counts them:

```mojo
@requires(len(xs) < 1000000)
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

@requires(0 < len(xs) and len(xs) < 1000000)
def percent_positive(xs: List[Int]) -> Int:
    var count = count_positive(xs)
    return count * 100 // len(xs)
```

Verus reports an error in `percent_positive`:

```
error: possible arithmetic underflow/overflow
   |
   |     return count * 100 // len(xs)
   |            ^^^^^^^^^^^
```

The first question to ask is: can this really happen? If it can, the code is wrong, and no proof will help. Here, `count` is at most the length of the list, which is less than a million. So `count * 100` is less than a hundred million, which easily fits in an `Int`. The code is fine, so there must be something Verus doesn't know.

Our argument was that `count` is between zero and `len(xs)`. If Verus knew that, would the function verify? We can find out by assuming it:

<!-- excerpt -->
```mojo
var count = count_positive(xs)
assume(0 <= count and count <= len(xs))
return count * 100 // len(xs)
```

Now verification succeeds, so this is the only thing missing. Next, let's change the `assume` to a `prove`, to see if Verus can prove it:

```
error: assertion failed
   |
   |     prove(0 <= count and count <= len(xs))
   |           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ assertion failed
```

It can't, and now we know where to look. `count` comes from calling `count_positive`, and all that Verus knows about the result of a call is the postcondition of the function. But `count_positive` doesn't have one! Let's add it:

<!-- excerpt -->
```mojo
@requires(len(xs) < 1000000)
@ensures(0 <= result and result <= len(xs))
def count_positive(xs: List[Int]) -> Int:
    ...
```

With this, the `prove` succeeds, and so does everything else. We don't need the `prove` anymore, so we can remove it.

In a longer function, you can repeat these steps. Move the `assume` up a line at a time and turn it into a `prove`, until you find the first fact that Verus can't prove by itself.

## Nonlinear arithmetic and bitwise operations

The solver is excellent at *linear* arithmetic: addition, subtraction, comparisons, and multiplication by constants, as in `4 * n + 1`. It's much weaker at *nonlinear* arithmetic, where two variables are multiplied together, and at bitwise operations such as `&`, `|` and `^`.

For example, this function multiplies two numbers that are both at most 4096:

```mojo
@requires(0 <= width and width <= 4096 and 0 <= height and height <= 4096)
@ensures(result <= 16777216)
def pixel_count(width: Int, height: Int) -> Int:
    return width * height
```

The result is at most `4096 * 4096`, which is 16777216. Yet Verus reports both a possible overflow and a failed postcondition. Reasoning about products can be very slow, so by default the solver doesn't try.

We can ask for it with `prove(..., by=nonlinear)`. For bitwise operations, there is `by=bit_vector`. Here is an example of each:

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

Both functions verify. In `pixel_count`, we had to write the bounds on `width` and `height` twice. This is because the `by=nonlinear` proof is checked separately from the rest of the function, and only knows the facts listed in its own `requires`. This keeps the proof small, which is what makes it fast enough.

In `page_offset`, we want the remainder of dividing by 4096. Since 4096 is a power of two, we can get it from the lowest 12 bits with `addr & 4095`. The `prove` shows that the two are equal, so the specification can use `%` while the program runs the faster `&`.

## Recursive spec functions and proofs by induction

Some specifications need more than a single expression. For example, there is no operator for the sum of a list, and you may want to define your own version of a function like a power of two. For this, we can write a *spec function*, which is ghost code that can be used in specifications:

```mojo
@spec
@decreases(n)
def pow2(n: Int) -> Int:
    if n <= 0:
        return 1
    return 2 * pow2(n - 1)
```

Like the rest of ghost code, `pow2` uses mathematical integers, so we don't need to worry about overflow. Since it calls itself, it needs a `@decreases` clause to show that the calls end eventually. Here, `n` gets smaller with every call.

Let's try to prove a few facts about it:

```mojo
@proof
def check_pow2():
    prove(pow2(0) == 1)
    prove(pow2(3) == 8)
```

The first one succeeds, but the second one fails, even though `pow2(3)` really is 8. We've run into a limitation of the solver. To prove a fact about `pow2(3)`, it replaces the call with the definition, which gives `2 * pow2(2)`. This contains another call to `pow2`. If the solver kept replacing calls like this, it might never stop, so it only does it once.

We can still get there one step at a time:

```mojo
@proof
def check_pow2():
    prove(pow2(0) == 1)
    prove(pow2(1) == 2)
    prove(pow2(2) == 4)
    prove(pow2(3) == 8)
```

This works, because each step only needs the definition once, together with the result of the step before it.

### Proofs by induction

What if we want to prove something for *every* `n`, such as `pow2(n) >= 1`? We can't write out infinitely many steps. But we can write a function that takes one step, and calls itself for the rest. This is a proof by induction:

```mojo
@proof
@requires(n >= 0)
@ensures(pow2(n) >= 1)
@decreases(n)
def lemma_pow2_pos(n: Int):
    if n > 0:
        use_lemma(lemma_pow2_pos(n - 1))
```

A function marked `@proof` is ghost code that proves something, also called a *lemma*. The fact it proves is its postcondition. There are two cases:

* If `n` is zero, `pow2(n)` is 1 by definition, and there's nothing left to do.
* If `n` is positive, `pow2(n)` is `2 * pow2(n - 1)`. The lemma calls itself with `use_lemma`, and its postcondition tells us that `pow2(n - 1) >= 1`. So `pow2(n)` is at least 2.

The `@decreases` clause matters here as well. Without it, a lemma could "prove" anything by calling itself forever.

To use the lemma somewhere else, call `use_lemma(lemma_pow2_pos(n))`. After that, Verus knows that `pow2(n) >= 1`.

## Checklist: what to do when proofs go wrong

**A proof is failing and I don't expect it to. What's going wrong?**

There are three main possibilities: the code or its specification is wrong, Verus is missing a fact, or there's a bug in mojo2verus. (Hopefully this is not common.) Some things to try:

* Look for inputs that make the check fail. If you find some, fix the code, or add a [precondition](#preconditions) that rules them out.
* Add `prove` statements to find out [which fact is missing](#using-prove-and-assume-to-develop-proofs).
* Does the fact come from calling another function? Make sure that it's in the function's [postcondition](#postconditions).
* Is it about a variable that is changed in a loop? Make sure that it's in a [loop invariant](#loops-and-invariants).
* Is it about the fields of a struct? Consider a [struct invariant](#struct-invariants).
* Are you using `forall`? Make sure that something in the code [matches its trigger](#forall-and-triggers).
* Are you multiplying variables or using bitwise operations? Try [`by=nonlinear` or `by=bit_vector`](#nonlinear-arithmetic-and-bitwise-operations).
* Are you using a recursive spec function? You may need a [proof by induction](#recursive-spec-functions-and-proofs-by-induction).
* Split a large function into smaller ones with their own specifications.

**I think it's a bug in mojo2verus. What can I do?**

* Run `mojo2verus translate` on the file, and check that the generated Rust does the same thing as your Mojo code.
* If it doesn't, please [report it](../CONTRIBUTING.md), with a small program that shows the problem.

**Verification succeeds, but the code is still wrong. How is that possible?**

* Verus only proves what the specification says. Check that the [postcondition](#postconditions) says everything you meant.
* Look for `TRUSTED` in the output. It marks each [`assume`](#prove-and-assume) and `@trusted` function, which Verus believes without proof.

## Linear ghost types

Preconditions and postconditions describe the start and the end of a function. What if we want to check the steps along the way?

Suppose we're writing a function that transfers money between two accounts. It subtracts the amount from one account, and then adds it to the other. We want to make sure that nobody can accidentally add an early `return` halfway through and lose money.

We can do this with a ticket that keeps track of the transfer. Each step is recorded on the ticket, and the ticket can only be closed when the debits and credits balance:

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

The ticket is only needed for verification, so it's marked `@ghost`, and it won't be in the program you build. But what stops us from forgetting to close it? That's the job of `@explicit_destroy` and `not Deinitable`. They tell Mojo that a ticket can't just go out of scope. The only way to get rid of it is to call `ticket^.close()`, where `^` gives up ownership of the ticket. A type like this, which can't be copied or dropped, is called *linear*.

Let's see what happens when we make a mistake. If we forget `ticket.credit(amount)`, Verus complains that the precondition of `close` isn't satisfied, since `self.net` isn't zero. If we forget `ticket^.close()`, or return before we get to it, we get an error from Mojo:

```
error: 'ticket' abandoned without being explicitly destroyed: transfer must be balanced before returning
```

There's one mistake that the ticket doesn't catch. If we change `dst += amount` to `dst += 0`, the transfer still verifies, and the money is gone! The ticket records what we *said* we did, but nothing connects it to the actual value of `dst`. For that, we need postconditions, next to the `@requires` on `transfer`:

<!-- excerpt -->
```mojo
@ensures(src == old(src) - amount)
@ensures(dst == old(dst) + amount)
def transfer(mut src: Int, mut dst: Int, amount: Int):
    ...
```

Now Verus rejects the broken version. For this transfer I'd be happy with just the postconditions. Tickets get more useful when one function starts an operation and another must finish it.

## Pointers and permissions

Raw pointers are notoriously hard to verify. A pointer can be copied, so any part of the program might use it to change the memory, or free it. How can Verus know what the memory contains?

The [`m2v` library](../src/mojo2verus/mojo_lib/m2v/__init__.mojo) solves this by splitting a pointer into two pieces:

* A `PPtr` is the address. You can copy it as often as you like, but you can't do anything with it on its own.
* A `PtrPointsTo` is the *permission* to use the memory at that address. It's ghost code, and it can't be copied.

To read, write or free the memory, you need both. Since there's only one permission, whoever holds it can be sure that nobody else is changing the memory. That lets the permission keep track of what the memory contains, and we can use it in specifications.

For example, let's swap the values behind two pointers:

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

The preconditions say that `pa` is the permission for `a`, that `pb` is the permission for `b`, and that both contain a value. The postconditions say that the values have been swapped, and `main` uses them to prove that the values are now 20 and 10.

At the end, `into_inner` returns the value and frees the memory. It takes the permission as `pa^`, which gives up ownership, so the permission is gone afterward. If we tried to read from `a` again, or from a copy of it, we would have no permission to do it with. This is how use-after-free and double-free are ruled out.

Here we named each permission by hand. For a data structure with any number of nodes, see the [linked stack](../tests/pass/p5d_pptr_stack.mojo), which keeps one permission per node in a `TrackedMap`.

## Atomics

An atomic is a value that several tasks can change at the same time. Suppose the tasks share a counter that must never go above 100.

In the `m2v` library, using an atomic takes a *permission*, just like using a [pointer](#pointers-and-permissions). A permission can't be copied, so if one task holds it, the others can't use the counter. We need a way for them to share it.

This is what an `AtomicInvariant` is for. It holds the permission, together with a property that all of the tasks agree to keep true. When a task wants to use the counter, it borrows the permission for a single atomic operation:

```mojo
from m2v import PAtomicU64, PermissionU64, AtomicCellId, AtomicInvariant, open_atomic_invariant


@spec
def counter_inv(k: AtomicCellId, p: PermissionU64) -> Bool:
    return p.patomic() == k and p.value() <= 100


@requires(inv.constant() == a.id())
@ensures(result <= 100)
def bump(a: PAtomicU64, inv: AtomicInvariant[AtomicCellId, PermissionU64, "counter_inv"]) -> UInt64:
    var v: UInt64 = 0
    with open_atomic_invariant(inv) as perm:
        v = a.load(perm)
    if v < 100:
        var ok = False
        with open_atomic_invariant(inv) as perm:
            ok = a.compare_exchange(perm, v, v + 1)
    return v
```

The property is `counter_inv`, which says that the counter is at most 100. (The other half, `p.patomic() == k`, says that this is the permission for our counter and not for some other one.)

Each `with` block borrows the permission. This works a lot like a loop invariant: Verus assumes `counter_inv` at the start of the block, and we have to prove that it's still true at the end.

The first block only reads the counter, so nothing changes. By the time we get to the second block, another task may have changed the counter, so we can't simply write `v + 1`. Instead, we use `compare_exchange`, which only writes `v + 1` if the counter is still equal to `v`. We checked that `v < 100`, so the new value is at most 100. If the counter has changed, nothing is written. Either way, `counter_inv` is still true.

What does `bump` tell its caller? Only that the value it read was at most 100. If two tasks both read 99, only one of them gets to increment the counter, but both return 99. A caller that needs to know who succeeded would need `ok` as well.

## Reference

### Commands

```sh
mojo2verus check file.mojo          # Verify a file
mojo2verus check --diff file.mojo   # Also compare output with `mojo run` (requires main)
mojo2verus build file.mojo          # Verify a file, then build the program (-o to name it)
mojo2verus erase file.mojo          # Print the file without annotations
mojo2verus translate file.mojo      # Print the generated Rust
```

### Specification syntax

| Mojo | Meaning |
|---|---|
| `@requires(e)`, `@ensures(e)` (`result`, `old(x)`), `@decreases(e)` | function contracts |
| `@spec`, `@proof` | spec function / lemma (erased before `mojo build`) |
| `invariant(e)`, `decreases(e)`, `loop_ensures(e)` | leading statements of a loop body |
| `prove(e)`, `prove(e, by=nonlinear, requires=(...))`, `prove(e, by=lemma(x))`, `assert e` | proof obligations |
| `by=bit_vector`, `by=compute` | bit-vector reasoning or proof by evaluation |
| `assume(e)`, `use_lemma(f(x))`, `var g = ghost(e)`, `reveal(f)` | proof steps (`assume` is believed without proof) |
| `forall(Int, lambda i: ...)`, `exists(...)`, `implies(a, b)`, `iff(a, b)` | spec logic |
| `@ensures_err(e)` (`error`), `@raises_if(c)` | contracts on the error path of a `raises` function |
| `loop_index()`, `loop_iter()` | next index and iterator in a `for` loop invariant |
| `@wf(e)` on a struct | type invariant required of every argument of that type, re-established by `mut` arguments and `__init__` |
| `f.requires(x)`, `f(x)` in specs | precondition and result of a function-valued parameter `f` |
| `filter(xs, lambda x: p)`, `map(xs, lambda x: f)` | sequence filter/map in specs (exact specs of comprehensions) |
| `@measure(e)` on an iterator struct | measure that every successful `__next__` must decrease |
| `@wrapping` on a function, `check --wrapping` | Mojo's wrapping integer semantics instead of proving no overflow |
| `@invariant(e)` on a `vectorize` body | loop invariant with the index argument naming the next index to process |
| `valid(p, n)`, `initialized(p, n)`, `unchanged_except(p, n)`, `p[unsafe_offset=k]` | pointer bounds, initialization, modifies clause, contents |
| `live(p)`, `start(p)`, `cells(p)`, `init(p, k)`, `@modifies(p)` | ghost-heap specs for untracked pointers |
| `@trusted` | skip verification of the body and believe its contract |

### Passing a ticket or permission

| Mojo | Verus | Meaning |
| --- | --- | --- |
| `t: T` | `Tracked<&T>` | borrow for reading |
| `mut t: T` | `Tracked<&mut T>` | borrow for mutation |
| `var t: T`, called with `t^` | `Tracked<T>` | transfer ownership |
| `var x = ghost(e)` | ghost local | copyable spec value |

### Permissioned memory and atomics

| Type | Permission | Operations |
|---|---|---|
| `PPtr` | `PtrPointsTo` with `perm.pptr() == ptr` | `read`, `write`, `put`, `take`, `replace`, `free`, `into_inner` |
| `PCell` | `PointsTo` with `perm.id() == cell.id()` | `borrow`, `put`, `take`, `replace`, `into_inner` |

Both permissions expose `is_init()`, `is_uninit()` and `value()` in contracts. See [the Mojo definitions](../src/mojo2verus/mojo_lib/m2v/__init__.mojo) for type bounds and argument conventions.

`TrackedMap[K, V]` supports `tracked_insert(k, tok^)`, `tracked_remove(k)`, `tracked_borrow(k)` and `tracked_borrow_mut(k)`.

Use `m2v.PAtomic*` with sequentially consistent ordering. The translator rejects direct use of `std.atomic` and weaker orderings.

### Built-in lemmas

Invoke these [prelude lemmas](../src/mojo2verus/prelude.py) with `use_lemma(...)`.

| Topic | Lemmas |
|---|---|
| Remainders | `lemma_floormod_range(m)`, `lemma_mod_unique(n, q, r, m)`, `lemma_mod_add_mod(x, j, m)`, `lemma_mod_below_twice(y, m)` |
| Integer bounds | `lemma_wrap_i64_id(x)`, `lemma_list_len_fits(xs)` |
| Bit counts | `lemma_popc_bits64(w)`, `lemma_ctz64(x)`, `lemma_ctz64_neg(x)` |
| Pigeonhole principle | `lemma_pigeonhole(a, b)` for two `List[Int]` values |

Bit count specifications can use `pop_count`, `count_leading_zeros`, `count_trailing_zeros` and `m2v_bitcount64(w, n)`. The pigeonhole lemma uses `m2v_distinct(xs)` and `m2v_mem(xs, y)`.

### Solver notes and current limits

If a quantified variable appears only in an exponent such as `2 ** k`, the power expression serves as the default trigger. Use `trigger(...)` to choose a different pattern.

For `by=bit_vector`, the translator binds struct fields such as `self.cap` to locals. In a bitwise operation (`&`, `|` or `^`), an arithmetic expression inherits the other operand's bit width.

The translator doesn't support token reassignment or multiple constructors on a `@ghost` struct. Atomic invariant predicates can take permissions, but general `@spec` functions can't take tokens. Other unsupported Verus features include local invariants, VerusSync tokenized state machines, ghost fields on ordinary structs and explicit `Ghost<T>` or `Tracked<T>` wrappers.

## Where to go next

* [tests/pass](../tests/pass) has more verified examples.
* [COVERAGE.md](COVERAGE.md) lists which Mojo features are supported.
* [VALIDATION.md](VALIDATION.md) explains what "verified" guarantees and what it depends on.
* The [Verus guide](https://verus-lang.github.io/verus/guide/overview.html) covers the ideas here in more depth.
