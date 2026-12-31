#!/usr/bin/env python3
"""Emulator of the LED displays: receives their UDP packets and draws them in the browser.

    python emulator.py
    python luxeria_display.py --host 127.0.0.1     in a second terminal

Both displays use the same port, so they are told apart by the size of the packet
(rows x cols x 3 bytes: R, G, B, row by row).
"""
import argparse
import base64
import json
import os
import socket
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Written down again here on purpose: this is what the real displays expect, whatever the sender does.
DISPLAYS = [
    dict(name="round", rows=9, cols=110, ring=True),
    dict(name="square", rows=24, cols=48, ring=False),
]
BY_SIZE = {d["rows"] * d["cols"] * 3: d["name"] for d in DISPLAYS}
PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "emulator.html")
KEEP_ALIVE = 1.0         # seconds without news until the browser gets an empty message


class Frames:
    """The latest frame of each display; browsers wait here for the next one."""

    def __init__(self):
        self.changed = threading.Condition()
        self.latest = {}   # display name -> (number, packet)
        self.number = 0

    def put(self, name, packet):
        with self.changed:
            self.number += 1
            self.latest[name] = self.number, packet
            self.changed.notify_all()

    def newer_than(self, number):
        """Return the last number and {name: packet} of what came after `number`; waits up to KEEP_ALIVE."""
        with self.changed:
            self.changed.wait_for(lambda: self.number > number, KEEP_ALIVE)
            return self.number, {name: packet for name, (n, packet) in self.latest.items() if n > number}


FRAMES = Frames()


def receive(sock):
    complained = set()
    while True:
        try:
            packet, sender = sock.recvfrom(65535)
        except OSError as e:  # one bad packet must not stop the emulator
            print(f"Receiving: {e}", flush=True)
            time.sleep(0.1)
            continue
        name = BY_SIZE.get(len(packet))
        if name:
            FRAMES.put(name, packet)
        elif len(packet) not in complained and len(complained) < 20:
            complained.add(len(packet))
            sizes = " or ".join(f"{size} ({name})" for size, name in BY_SIZE.items())
            print(f"Ignoring packets of {len(packet)} bytes from {sender[0]}, expected {sizes}", flush=True)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            with open(PAGE, encoding="utf-8") as file:
                body = file.read().replace("/*DISPLAYS*/[]", json.dumps(DISPLAYS)).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/frames":
            self.stream()
        else:
            self.send_error(404)

    def stream(self):
        """Server-sent events: {display name: frame in base64}."""
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        number = 0
        try:
            while True:
                number, packets = FRAMES.newer_than(number)
                message = json.dumps({name: base64.b64encode(p).decode() for name, p in packets.items()})
                self.wfile.write(f"data: {message}\n\n".encode())
        except OSError:
            pass  # the page was closed

    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    daemon_threads = True
    # On Windows, reusing the address would let two emulators share the port without an error.
    allow_reuse_address = os.name != "nt"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--listen", default="127.0.0.1", help="address to receive frames on (default: %(default)s)")
    parser.add_argument("--port", type=int, default=54321, help="UDP port for the frames (default: %(default)s)")
    parser.add_argument("--web-port", type=int, default=8054, help="port of the web page (default: %(default)s)")
    parser.add_argument("--no-browser", action="store_true", help="do not open the page")
    args = parser.parse_args()

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.bind((args.listen, args.port))
        server = Server(("127.0.0.1", args.web_port), Handler)
    except OSError as e:
        parser.exit(1, f"Cannot start, maybe an emulator is already running: {e}\n")
    threading.Thread(target=receive, args=(sock,), daemon=True).start()
    url = f"http://127.0.0.1:{args.web_port}"
    print(f"Emulator: {url}, waiting for frames on UDP {args.listen}:{args.port}. Ctrl+C stops it.", flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
