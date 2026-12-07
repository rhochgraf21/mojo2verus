from std.runtime._asyncrt import create_task
__async def f(x: Int) -> Int:
    return x + 1
def main():
    var t = create_task(f(7))
    print("no wait")
