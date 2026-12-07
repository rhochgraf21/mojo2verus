# verus-test: traits_extend_ensures.rs::test_spec_mode_fail
# verus-expect: reject
trait Tr:
    @staticmethod
    @spec
    def stuff() -> Bool:
        ...


@fieldwise_init
struct X(Tr):
    @staticmethod
    @spec
    @ensures(True)
    def stuff() -> Bool:
        return True
