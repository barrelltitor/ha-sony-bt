"""Read the Bluetooth Classic AVRCP volume without sending media controls."""
from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass
import socket

AVCTP_CONTROL_PSM = 0x17
AVRCP_PID = b"\x11\x0e"
SIG_COMPANY = b"\x00\x19\x58"
GET_CAPABILITIES, REGISTER_NOTIFICATION = 0x10, 0x31
EVENTS_CAPABILITY, VOLUME_CHANGED = 3, 0x0D
STABLE, INTERIM, CHANGED, NOT_IMPLEMENTED = 0x0C, 0x0F, 0x0D, 0x08
RAW_MAX = 127
REQUEST_TIMEOUT = 12
IDLE_TIMEOUT = 180


class VolumeReadError(Exception):
    """The peer did not provide a usable volume."""


@dataclass(frozen=True)
class Packet:
    """One single-packet, panel-subunit AVRCP vendor message."""

    label: int
    response: bool
    code: int
    pdu: int
    payload: bytes


def encode(packet: Packet) -> bytes:
    """Encode an AVCTP single packet carrying AVRCP."""
    return (
        bytes([(packet.label << 4) | (2 if packet.response else 0)])
        + AVRCP_PID + bytes([packet.code, 0x48, 0]) + SIG_COMPANY
        + bytes([packet.pdu, 0]) + len(packet.payload).to_bytes(2, "big")
        + packet.payload
    )


def decode(data: bytes) -> Packet | None:
    """Ignore incompatible headers and truncated or fragmented frames."""
    if (
        len(data) < 13 or data[0] & 0x0D or data[1:3] != AVRCP_PID
        or data[4:6] != b"\x48\x00" or data[6:9] != SIG_COMPANY
        or data[10] & 3 or len(data) != 13 + int.from_bytes(data[11:13], "big")
    ):
        return None
    return Packet(data[0] >> 4, bool(data[0] & 2), data[3] & 15, data[9], data[13:])


def peer_reply(request: Packet) -> Packet:
    """Declare that this client offers no media or volume control services."""
    if request.pdu == GET_CAPABILITIES and request.payload == bytes([EVENTS_CAPABILITY]):
        return Packet(request.label, True, STABLE, GET_CAPABILITIES, b"\x03\x00")
    return Packet(request.label, True, NOT_IMPLEMENTED, request.pdu, b"")


def supports_volume(packet: Packet) -> bool:
    data = packet.payload
    return (
        packet.code == STABLE and len(data) >= 2 and data[0] == EVENTS_CAPABILITY
        and len(data) == 2 + data[1] and VOLUME_CHANGED in data[2:]
    )


def parse_volume(packet: Packet) -> int:
    data = packet.payload
    if (
        packet.code not in (INTERIM, CHANGED) or len(data) != 2
        or data[0] != VOLUME_CHANGED or data[1] > RAW_MAX
    ):
        raise VolumeReadError("Invalid or rejected Sony volume notification")
    return data[1]


def panel_steps(raw: int, maximum: int) -> int:
    """Convert to calibrated panel steps with integer rounding."""
    return (raw * maximum * 2 + RAW_MAX) // (2 * RAW_MAX)


def _open_socket() -> socket.socket:
    """Create a Linux Bluetooth socket."""
    try:
        return socket.socket(socket.AF_BLUETOOTH, socket.SOCK_SEQPACKET, socket.BTPROTO_L2CAP)
    except AttributeError as exc:
        raise VolumeReadError("Linux Classic Bluetooth sockets unavailable") from exc


async def volumes(address: str) -> AsyncIterator[int]:
    """Read an initial volume and subscribe again after each change."""
    loop = asyncio.get_running_loop()
    with _open_socket() as conn:
        conn.setblocking(False)
        await asyncio.wait_for(loop.sock_connect(conn, (address, AVCTP_CONTROL_PSM)), REQUEST_TIMEOUT)
        label = 7
        pending = GET_CAPABILITIES
        await loop.sock_sendall(conn, encode(Packet(label, False, 1, pending, b"\x03")))
        deadline = loop.time() + REQUEST_TIMEOUT
        while True:
            raw = await asyncio.wait_for(loop.sock_recv(conn, 1024), max(0, deadline - loop.time()))
            if not raw:
                raise VolumeReadError("Sony closed the Bluetooth connection")
            pkt = decode(raw)
            if pkt is None:
                continue
            if not pkt.response:
                await loop.sock_sendall(conn, encode(peer_reply(pkt)))
                continue
            if pkt.label != label or pkt.pdu != pending:
                continue
            if pending == GET_CAPABILITIES:
                if not supports_volume(pkt):
                    raise VolumeReadError("Peer did not advertise volume notifications")
                pending = REGISTER_NOTIFICATION
            else:
                value = parse_volume(pkt)
                if pkt.code == INTERIM:
                    deadline = loop.time() + IDLE_TIMEOUT
                    yield value
                    continue
                yield value

            label = (label + 1) % 16
            subscription = Packet(label, False, 3, REGISTER_NOTIFICATION, b"\x0d\x00\x00\x00\x00")
            await loop.sock_sendall(conn, encode(subscription))
            deadline = loop.time() + REQUEST_TIMEOUT
