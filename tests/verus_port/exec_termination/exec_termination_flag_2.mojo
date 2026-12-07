# verus-test: exec_termination.rs::exec_termination_flag_2
# verus-expect: ok
trait A:
    @staticmethod
    def b():
        ...


struct X(A):
    @staticmethod
    @partial
    def b():
        while True:
            pass
