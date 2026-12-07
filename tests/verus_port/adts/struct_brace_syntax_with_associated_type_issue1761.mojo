# verus-test: adts.rs::struct_brace_syntax_with_associated_type_issue1761
# verus-expect: ok
# Associated `type Output` -> trait `comptime Output: Copyable`; `Self::Output {}` -> `Self.Output()`.
trait T:
    comptime Output: Copyable

    @staticmethod
    def execute() -> Self.Output:
        ...


@fieldwise_init
struct Out(Copyable, Equatable):
    pass


struct I(T):
    comptime Output = Out

    @staticmethod
    @ensures(result == Self.Output())
    def execute() -> Self.Output:
        return Self.Output()
