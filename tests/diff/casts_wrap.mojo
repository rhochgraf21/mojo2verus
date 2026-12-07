# Differential test for P20: integer casts wrap modulo 2^bits.
def main():
    for v in range(-300, 301, 37):
        print(v, UInt8(v), Int8(v), UInt16(v), Int16(v), UInt32(v), UInt(v))
    var big = Int.MAX
    var small = Int.MIN
    print(Int32(big), UInt32(big), Int8(small), UInt8(small), UInt(small), Int(UInt.MAX))
    var u: UInt8 = 200
    print(Int8(u), Int(u), UInt64(u), Int16(Int8(u)))
