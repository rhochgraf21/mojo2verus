# verus-test: byte_string.rs::byte_string_equality_uses_view
# verus-expect: ok
# `uninterp spec fn` is a bodyless `@spec @trusted` def; the `external_body` exec fn is `@trusted`;
# `&'a [u8]` results are `List[UInt8]` (a Seq in specs); `b"hello world"` is `"hello world".as_bytes()`.
@fieldwise_init
struct ByteSource(Copyable):
    pass


@spec
@trusted
def modeled_bytes(source: ByteSource) -> List[UInt8]:
    ...


@trusted
@ensures(result == modeled_bytes(source))
def get_bytes(source: ByteSource) -> List[UInt8]:
    return List[UInt8]("hello world".as_bytes())


@spec
def is_hello(source: ByteSource) -> Bool:
    return modeled_bytes(source) == "hello world".as_bytes()


@ensures(result == is_hello(source))
def check(source: ByteSource) -> Bool:
    return get_bytes(source) == List[UInt8]("hello world".as_bytes())
