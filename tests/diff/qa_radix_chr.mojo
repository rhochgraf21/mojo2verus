# check-flags: --wrapping
# bin/oct/hex with and without prefix= (negative values put "-" before the prefix; Bool is 0/1), chr.
def main():
    print(bin(5), bin(-5), bin(0), oct(8), oct(-8), oct(0), hex(255))
    print(bin(UInt8(5)), oct(Int16(-9)), bin(True))
    print(chr(65), chr(233), chr(8364))
    print(bin(5, prefix="0B"), oct(8, prefix=""))
