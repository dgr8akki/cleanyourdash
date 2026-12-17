"""M6: closed, using local sockets only."""
import socket
import subprocess
import sys
import unittest

from support import DASH

from dashlib import netcheck


def dash(*args):
    return subprocess.run([sys.executable, DASH] + list(args), capture_output=True, text=True)


def free_port():
    probe = socket.socket()
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()
    return port


class ClosedTest(unittest.TestCase):
    def test_exit_0_when_the_port_refuses(self):
        result = dash("closed", "127.0.0.1", str(free_port()))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("closed", result.stdout.lower())

    def test_exit_1_when_the_port_is_open(self):
        server = socket.socket()
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        try:
            result = dash("closed", "127.0.0.1", str(server.getsockname()[1]))
        finally:
            server.close()
        self.assertEqual(result.returncode, 1)
        self.assertIn("open", (result.stdout + result.stderr).lower())

    def test_exit_2_when_nothing_answers(self):
        def silent(address, timeout):
            raise socket.timeout("timed out")
        self.assertEqual(netcheck.closed("192.0.2.10", 5555, connect=silent)[0], 2)

    def test_exit_2_when_the_address_is_unreachable(self):
        def unreachable(address, timeout):
            raise OSError(101, "Network is unreachable")
        self.assertEqual(netcheck.closed("192.0.2.10", 5555, connect=unreachable)[0], 2)

    def test_default_port_is_5555(self):
        seen = []

        def record(address, timeout):
            seen.append(address)
            raise ConnectionRefusedError()
        code, _ = netcheck.closed("192.0.2.10", connect=record)
        self.assertEqual(code, 0)
        self.assertEqual(seen, [("192.0.2.10", 5555)])

    def test_a_bad_port_is_a_usage_error(self):
        self.assertEqual(dash("closed", "192.0.2.10", "70000").returncode, 64)
        self.assertEqual(dash("closed", "192.0.2.10", "abc").returncode, 64)

    def test_one_host_only(self):
        for bad in ("192.0.2.0/24", "192.0.2.1-20", "*"):
            self.assertEqual(dash("closed", bad).returncode, 64, bad)


if __name__ == "__main__":
    unittest.main()
