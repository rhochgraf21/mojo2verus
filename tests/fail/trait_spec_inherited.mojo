# expect-error: postcondition not satisfied
# Implementations inherit the trait's postconditions.
trait Positive:
    @ensures(result > 0)
    def value(self) -> Int:
        ...


@fieldwise_init
struct Zero(Positive):
    var x: Int

    def value(self) -> Int:
        return 0
