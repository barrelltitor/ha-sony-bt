"""AVRCP frame and state-machine checks without Bluetooth or Home Assistant."""
import asyncio
from contextlib import aclosing
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parents[1] / "custom_components" / "sony_bluetooth_volume"))
import avrcp


class ProtocolTest(unittest.TestCase):
    def test_exact_read_only_frames(self):
        cap = avrcp.encode(avrcp.Packet(7, False, 1, avrcp.GET_CAPABILITIES, b"\x03"))
        subscribe = avrcp.encode(avrcp.Packet(8, False, 3, avrcp.REGISTER_NOTIFICATION, b"\x0d\0\0\0\0"))
        self.assertEqual(cap.hex(), "70110e0148000019581000000103")
        self.assertEqual(subscribe.hex(), "80110e034800001958310000050d00000000")

    def test_decode_live_examples(self):
        raw = bytes.fromhex("82110e0f4800001958310000020d19")
        self.assertEqual(avrcp.parse_volume(avrcp.decode(raw)), 25)
        zero = bytes.fromhex("82110e0d4800001958310000020d00")
        self.assertEqual(avrcp.parse_volume(avrcp.decode(zero)), 0)

    def test_ignore_truncated_and_reject_invalid_volume(self):
        raw = bytes.fromhex("82110e0f4800001958310000020d")
        self.assertIsNone(avrcp.decode(raw))
        invalid = avrcp.decode(raw + b"\x80")
        with self.assertRaises(avrcp.VolumeReadError):
            avrcp.parse_volume(invalid)

    def test_display_estimate(self):
        for raw, steps in [(0, 0), (7, 3), (10, 4), (25, 10), (127, 50)]:
            self.assertEqual(avrcp.panel_steps(raw, 50), steps)


class FakeSocket:
    def __init__(self, *args):
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.closed = True

    def setblocking(self, _):
        pass


class FakeLoop:
    def __init__(self, replies):
        self.replies = iter(replies)
        self.sent = []

    def time(self):
        return 0

    async def sock_connect(self, *_):
        pass

    async def sock_recv(self, *_):
        return next(self.replies)

    async def sock_sendall(self, _, data):
        self.sent.append(avrcp.decode(data))


class SessionTest(unittest.IsolatedAsyncioTestCase):
    async def test_dispatches_and_resubscribes(self):
        replies = [
            avrcp.Packet(1, False, 1, 0x10, b"\x03"),
            avrcp.Packet(7, True, 12, 0x10, b"\x03\x01\x0d"),
            avrcp.Packet(8, True, 15, 0x31, b"\x0d\x19"),
            avrcp.Packet(8, True, 13, 0x31, b"\x0d\x07"),
            avrcp.Packet(9, True, 15, 0x31, b"\x0d\x00"),
        ]
        fake_loop = FakeLoop(map(avrcp.encode, replies))
        fake_socket = FakeSocket()
        # A Windows test runner cannot open Linux Bluetooth sockets.
        with patch.object(avrcp, "_open_socket", return_value=fake_socket), \
             patch.object(avrcp.asyncio, "get_running_loop", return_value=fake_loop):
            async with aclosing(avrcp.volumes("00:00:00:00:00:00")) as stream:
                self.assertEqual([await anext(stream) for _ in range(3)], [25, 7, 0])
        self.assertTrue(fake_socket.closed)
        self.assertEqual([p.pdu for p in fake_loop.sent if not p.response], [0x10, 0x31, 0x31])
        self.assertEqual([p.label for p in fake_loop.sent if not p.response], [7, 8, 9])

    async def test_disconnect_ends_the_stream(self):
        fake_loop = FakeLoop([b""])
        fake_socket = FakeSocket()
        with patch.object(avrcp, "_open_socket", return_value=fake_socket), \
             patch.object(avrcp.asyncio, "get_running_loop", return_value=fake_loop):
            async with aclosing(avrcp.volumes("00:00:00:00:00:00")) as stream:
                with self.assertRaises(avrcp.VolumeReadError):
                    await anext(stream)
        self.assertTrue(fake_socket.closed)
