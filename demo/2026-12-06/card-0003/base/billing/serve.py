"""Production entry point: `python -m billing.serve`.

Pre-forks BILLING_WORKERS processes (default 4) that share one listening
socket, the way gunicorn's sync workers do. Each worker handles one request
at a time and opens its own database connection.
"""

import os
import signal
import sys
from wsgiref.simple_server import WSGIRequestHandler, WSGIServer

from billing import config
from billing.app import make_app
from billing.ledger import Ledger


class QuietHandler(WSGIRequestHandler):
    def log_message(self, format, *args):
        pass


class PreforkServer(WSGIServer):
    request_queue_size = 128

    def get_request(self):
        conn, addr = self.socket.accept()
        conn.setblocking(True)  # the listening socket is non-blocking, the connection is not
        return conn, addr


def _worker(server):
    signal.signal(signal.SIGTERM, lambda *_: os._exit(0))
    server.set_app(make_app(Ledger(config.DB_PATH)))
    try:
        server.serve_forever(poll_interval=0.05)
    finally:
        os._exit(0)


def main():
    Ledger(config.DB_PATH).create_account("acct_demo")  # creates the schema once
    server = PreforkServer((config.HOST, config.PORT), QuietHandler)
    server.socket.setblocking(False)  # workers that lose the accept race return to select
    children = []
    for _ in range(config.WORKERS):
        pid = os.fork()
        if pid == 0:
            _worker(server)
        children.append(pid)
    print(f"billing: {len(children)} workers on http://{config.HOST}:{config.PORT}", flush=True)

    def stop(*_):
        for pid in children:
            try:
                os.kill(pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        for pid in children:
            try:
                os.waitpid(pid, 0)
            except ChildProcessError:
                pass
        sys.exit(0)

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    while True:
        signal.pause()


if __name__ == "__main__":
    main()
