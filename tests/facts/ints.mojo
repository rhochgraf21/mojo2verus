def main():
    var big = Int.MAX
    var one = 1
    print("MAX+1:", big + one)
    print("-7//2:", -7 // 2, " 7//-2:", 7 // -2, " -7%2:", -7 % 2, " 7%-2:", 7 % -2)
    var mn = Int.MIN
    var m1 = -1
    print("MIN//-1:", mn // m1)
    var s = 64
    print("1<<64:", one << s, " 1<<63:", one << 63)
    var neg = -8
    print("-8>>1:", neg >> 1)
    var x = 300
    print("UInt8(300):", UInt8(x), " Int8(200):", Int8(x - 100))
    var u8 = UInt8(250)
    print("u8+10:", u8 + 10)
    print("2**10:", 2 ** 10)
    print("-7/2:", -7 / 2)
    print("Int width:", Int.MAX)
