"""Check packet framing and the relay's UDP round trip."""

import socket
import struct
import subprocess
import sys
import unittest
from pathlib import Path

import connect


class RelayTest(unittest.TestCase):
    def test_fragmented_packets(self):
        buffer = bytearray(b"\x00\x00")
        self.assertEqual(connect.packets(buffer), [])
        buffer.extend(b"\x00\x03ab")
        self.assertEqual(connect.packets(buffer), [])
        buffer.extend(b"c\x00\x00\x00\x02de")
        self.assertEqual(connect.packets(buffer), [b"abc", b"de"])
        self.assertEqual(buffer, b"")

    def test_oversized_packet(self):
        with self.assertRaises(ValueError):
            connect.packets(bytearray(struct.pack("!I", 65508)))

    def test_ready_preserves_packet_data(self):
        reader, writer = socket.socketpair()
        with reader, writer:
            writer.sendall(connect.READY + b"packet")
            connect.wait_ready(reader, timeout=1)
            reader.settimeout(1)
            self.assertEqual(reader.recv(6), b"packet")

    def test_ready_rejects_bad_marker(self):
        for marker in (b"", b"unexpected output\n", connect.READY[:-1]):
            with self.subTest(marker=marker):
                reader, writer = socket.socketpair()
                with reader, writer:
                    writer.sendall(marker)
                    writer.shutdown(socket.SHUT_WR)
                    with self.assertRaisesRegex(RuntimeError, "failed to start"):
                        connect.wait_ready(reader, timeout=1)

    def test_ready_times_out(self):
        reader, writer = socket.socketpair()
        with reader, writer:
            with self.assertRaisesRegex(RuntimeError, "did not become ready"):
                connect.wait_ready(reader, timeout=0.01)

    def test_udp_round_trip(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as server:
            server.bind(("127.0.0.1", 0))
            server.settimeout(5)
            process = subprocess.Popen(
                [
                    sys.executable,
                    "-c",
                    "import connect, selectors\n"
                    "selectors.DefaultSelector = selectors.SelectSelector\n"
                    "raise SystemExit(connect.main())\n",
                    "--remote",
                    "--port",
                    str(server.getsockname()[1]),
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                cwd=Path(connect.__file__).parent,
            )
            try:
                with connect.pipe_socket(process.stdout.fileno()) as reader:
                    connect.wait_ready(reader, timeout=5)
                    reader.settimeout(5)
                    for payload in (b"", bytes(range(256)), b"\x00\r\n\x1a" * 4096, b"x" * 65507):
                        with self.subTest(size=len(payload)):
                            process.stdin.write(struct.pack("!I", len(payload)) + payload)
                            process.stdin.flush()
                            packet, peer = server.recvfrom(65535)
                            self.assertEqual(packet, payload)
                            response = payload[::-1]
                            server.sendto(response, peer)
                            received = bytearray()
                            size = 4 + len(response)
                            while len(received) < size:
                                chunk = reader.recv(size - len(received))
                                self.assertTrue(chunk)
                                received.extend(chunk)
                            self.assertEqual(connect.packets(received), [response])
                    process.stdin.close()
                    self.assertEqual(process.wait(timeout=5), 0)
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
                process.stdin.close()
                process.stdout.close()


if __name__ == "__main__":
    unittest.main()
