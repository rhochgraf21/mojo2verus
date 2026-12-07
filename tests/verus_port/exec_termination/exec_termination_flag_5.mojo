# verus-test: exec_termination.rs::exec_termination_flag_5
# verus-expect: ok
trait A:
    @staticmethod
    @partial
    def b():
        while True:
            pass
