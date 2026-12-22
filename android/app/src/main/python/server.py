"""Android entry point: run the existing Flask app inside Chaquopy."""

from __future__ import annotations

import os
import socket
import threading


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def start_server() -> int:
    if not os.environ.get("LI_ENERGY_DATA_DIR"):
        home = os.environ.get("HOME") or "/data/local/tmp"
        data_dir = os.path.join(home, "li_energy_data")
        os.makedirs(data_dir, exist_ok=True)
        os.environ["LI_ENERGY_DATA_DIR"] = data_dir

    # Import after LI_ENERGY_DATA_DIR is set: config.py resolves DATA_DIR on import.
    from werkzeug.serving import make_server

    from li_energy.web import create_app

    app = create_app()
    port = _free_port()
    server = make_server("127.0.0.1", port, app, threaded=True)
    thread = threading.Thread(
        target=server.serve_forever, name="li-energy-http", daemon=True
    )
    thread.start()
    return port
