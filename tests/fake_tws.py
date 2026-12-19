"""Minimal fake TWS server (offline) speaking just enough of the API socket protocol
for the real ibapi client: handshake, startApi -> managedAccounts + nextValidId, reqCurrentTime."""
import socket
import struct
import threading


def frame(fields):
    payload = "".join(f"{f}\0" for f in fields).encode()
    return struct.pack(">I", len(payload)) + payload


class FakeTWS:
    def __init__(self, accounts="DU1234567", server_version=176, send_accounts=True):
        self.accounts, self.server_version, self.send_accounts = accounts, server_version, send_accounts
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(1)
        self.port = self.sock.getsockname()[1]
        self.received_msg_ids = []
        self._t = threading.Thread(target=self._serve, daemon=True)

    def start(self):
        self._t.start()
        return self

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass

    @staticmethod
    def _recv_exact(conn, n):
        buf = b""
        while len(buf) < n:
            chunk = conn.recv(n - len(buf))
            if not chunk:
                raise ConnectionError
            buf += chunk
        return buf

    def _serve(self):
        try:
            conn, _ = self.sock.accept()
            assert self._recv_exact(conn, 4) == b"API\0"
            (n,) = struct.unpack(">I", self._recv_exact(conn, 4))
            self._recv_exact(conn, n)  # "v100..176"
            conn.sendall(frame([self.server_version, "20261219 10:00:00 EET"]))
            while True:
                (n,) = struct.unpack(">I", self._recv_exact(conn, 4))
                fields = self._recv_exact(conn, n).decode().split("\0")
                msg_id = fields[0]
                self.received_msg_ids.append(msg_id)
                if msg_id == "71":  # startApi
                    if self.send_accounts:
                        conn.sendall(frame(["15", "1", self.accounts]))
                    conn.sendall(frame(["9", "1", "100"]))
                elif msg_id == "49":  # reqCurrentTime
                    conn.sendall(frame(["49", "1", "1797674400"]))
        except (ConnectionError, OSError, AssertionError):
            pass
