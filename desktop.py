"""Desktop entry point: run the Flask UI inside a native pywebview window.

The packaged EXE keeps its data in a ``li-energy-data`` folder next to the
executable (falling back to %LOCALAPPDATA% when that folder is read-only).
No browser is launched; the interface is rendered directly in a native window.
"""

from __future__ import annotations

import os
import socket
import sys
import threading
from pathlib import Path

APP_TITLE = "理想能耗账本"


def _portable_dir() -> Path:
    env = os.environ.get("LI_ENERGY_DATA_DIR")
    if env:
        return Path(env).expanduser().resolve()
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        candidates = [
            exe_dir / "li-energy-data",
            Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "LiEnergyLedger",
        ]
        for candidate in candidates:
            try:
                candidate.mkdir(parents=True, exist_ok=True)
                probe = candidate / ".write-test"
                probe.write_text("ok", encoding="utf-8")
                probe.unlink(missing_ok=True)
                return candidate
            except OSError:
                continue
    return Path(__file__).resolve().parent / "data"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _resource(name: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / name


def main() -> None:
    data_dir = _portable_dir()
    os.environ["LI_ENERGY_DATA_DIR"] = str(data_dir)

    # Import after LI_ENERGY_DATA_DIR is fixed: config.py resolves paths on import.
    from werkzeug.serving import make_server

    from li_energy.web import create_app
    import webview

    app = create_app()
    port = _free_port()
    server = make_server("127.0.0.1", port, app, threaded=True)
    http_thread = threading.Thread(
        target=server.serve_forever, name="li-energy-http", daemon=True
    )
    http_thread.start()

    icon = _resource("assets/app.ico")
    webview.create_window(
        APP_TITLE,
        f"http://127.0.0.1:{port}/",
        width=1440,
        height=920,
        min_size=(1000, 650),
        background_color="#f3f1eb",
        text_select=True,
    )
    webview.start(
        gui="edgechromium",
        private_mode=False,
        storage_path=str(data_dir / "webview"),
        icon=str(icon) if icon.exists() else None,
    )
    server.shutdown()


if __name__ == "__main__":
    main()
