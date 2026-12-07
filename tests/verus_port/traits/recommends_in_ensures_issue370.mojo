# verus-test: traits.rs::recommends_in_ensures_issue370
# verus-expect: fail 1
trait Foo:
    @spec
    @recommends(True)
    def specfoo(self) -> Bool:
        ...

    @ensures(self.specfoo())  # FAILS
    def execfoo(self):
        ...


@fieldwise_init
struct Bar(Foo):
    @spec
    def specfoo(self) -> Bool:
        return False

    def execfoo(self):
        pass
