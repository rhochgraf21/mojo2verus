# Target queries (CompilationTarget.is_x86() and the other no-argument Bool queries): compile-time Bools of the
# host, observed with Mojo 1.2 on the machine the tests run on (Linux, x86-64 with AVX-512); usable in proofs
# and comptime if.
from std.sys.info import CompilationTarget


def main():
    print("has_sse4", CompilationTarget.has_sse4())
    print("has_avx", CompilationTarget.has_avx())
    print("has_avx2", CompilationTarget.has_avx2())
    print("has_avx512f", CompilationTarget.has_avx512f())
    print("has_intel_amx", CompilationTarget.has_intel_amx())
    print("has_fma", CompilationTarget.has_fma())
    print("has_vnni", CompilationTarget.has_vnni())
    print("has_neon", CompilationTarget.has_neon())
    print("has_neon_int8_dotprod", CompilationTarget.has_neon_int8_dotprod())
    print("has_neon_int8_matmul", CompilationTarget.has_neon_int8_matmul())
    print("is_x86", CompilationTarget.is_x86())
    print("is_arm", CompilationTarget.is_arm())
    print("is_riscv", CompilationTarget.is_riscv())
    print("is_rv32", CompilationTarget.is_rv32())
    print("is_rv64", CompilationTarget.is_rv64())
    print("is_apple_m1", CompilationTarget.is_apple_m1())
    print("is_apple_m2", CompilationTarget.is_apple_m2())
    print("is_apple_m3", CompilationTarget.is_apple_m3())
    print("is_apple_m4", CompilationTarget.is_apple_m4())
    print("is_apple_m5", CompilationTarget.is_apple_m5())
    print("is_apple_silicon", CompilationTarget.is_apple_silicon())
    print("is_neoverse_n1", CompilationTarget.is_neoverse_n1())
    print("is_linux", CompilationTarget.is_linux())
    print("is_macos", CompilationTarget.is_macos())
    prove(CompilationTarget.is_x86() and not CompilationTarget.is_arm())
    comptime if CompilationTarget.is_linux():
        print("linux")
