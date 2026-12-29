import socket
import time


class SerialTransport:
    def __init__(self, port):
        import serial

        self._port = serial.Serial(port, 115200, timeout=1)

    def request(self, frame):
        self._port.write(frame)
        return self._port.read(256)

    def capture(self, path, seconds):
        deadline = time.monotonic() + seconds
        with open(path, "wb") as out:
            while time.monotonic() < deadline:
                chunk = self._port.read(64)
                if chunk:
                    out.write(time.time_ns().to_bytes(8, "big"))
                    out.write(len(chunk).to_bytes(2, "big"))
                    out.write(chunk)


class WifiTransport:
    def __init__(self, host):
        self._address = (host, 7420)

    def request(self, frame):
        with socket.create_connection(self._address, timeout=2) as connection:
            connection.sendall(frame)
            return connection.recv(256)
