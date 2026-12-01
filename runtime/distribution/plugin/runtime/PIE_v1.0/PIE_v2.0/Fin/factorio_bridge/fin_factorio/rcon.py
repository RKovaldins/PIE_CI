from __future__ import annotations

import socket
import threading
import time
import struct


class Rcon:
    """Small Source-RCON client with an explicit Fin response boundary."""

    def __init__(self, host: str, port: int, password: str, timeout: float = 5.0) -> None:
        self.socket = socket.create_connection((host, port), timeout=timeout)
        self.sequence = 10
        self._command_lock = threading.Lock()
        self.metrics = {"commands": 0, "bytes_sent": 0, "bytes_received": 0, "latency_seconds": 0.0}
        try:
            self._send(1, 3, password)
            while True:
                identifier, kind, _ = self._receive()
                if identifier == -1:
                    raise PermissionError("RCON authentication rejected")
                if identifier == 1 and kind == 2:
                    break
        except BaseException:
            self.close()
            raise

    def close(self) -> None:
        self.socket.close()

    def __enter__(self) -> "Rcon":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _send(self, identifier: int, kind: int, value: str) -> None:
        payload = struct.pack("<ii", identifier, kind) + value.encode("utf-8") + b"\0\0"
        self.socket.sendall(struct.pack("<i", len(payload)) + payload)
        self.metrics["bytes_sent"] += len(payload) + 4

    def _exact(self, length: int) -> bytes:
        result = bytearray()
        while len(result) < length:
            chunk = self.socket.recv(length - len(result))
            if not chunk:
                raise ConnectionError("RCON connection closed")
            result.extend(chunk)
            self.metrics["bytes_received"] += len(chunk)
        return bytes(result)

    def _receive(self) -> tuple[int, int, str]:
        length = struct.unpack("<i", self._exact(4))[0]
        if not 10 <= length <= 4_194_304:
            raise ValueError("invalid RCON frame length")
        payload = self._exact(length)
        identifier, kind = struct.unpack("<ii", payload[:8])
        if payload[-2:] != b"\0\0":
            raise ValueError("invalid RCON terminator")
        return identifier, kind, payload[8:-2].decode("utf-8")

    def command(self, value: str) -> str:
        with self._command_lock:
            started = time.perf_counter()
            try:
                return self._command(value)
            finally:
                self.metrics["commands"] += 1
                self.metrics["latency_seconds"] += time.perf_counter() - started

    def _command(self, value: str) -> str:
        if any(character in value for character in ("\n", "\r", "\0")):
            raise ValueError("RCON commands must be one line")
        self.sequence += 2
        identifier = self.sequence
        self._send(identifier, 2, value)
        self._send(identifier + 1, 2, "/fin-sync")
        fragments: list[str] = []
        boundary = False
        for _ in range(1024):
            response_id, kind, payload = self._receive()
            if response_id == identifier + 1:
                boundary = True
            elif response_id == identifier and kind == 0:
                # Factorio may emit an empty command acknowledgement before the
                # rcon.print payload from the same command. It is not a reply.
                if payload:
                    fragments.append(payload)
            else:
                raise ValueError("unexpected RCON response")
            if boundary and fragments:
                return "".join(fragments).strip()
        raise ValueError("too many RCON response fragments")

    def send_no_reply(self, value: str) -> None:
        """Send a terminal command such as /quit, which closes RCON itself."""
        if any(character in value for character in ("\n", "\r", "\0")):
            raise ValueError("RCON commands must be one line")
        with self._command_lock:
            self.sequence += 1
            self._send(self.sequence, 2, value)
