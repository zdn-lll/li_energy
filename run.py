"""Start the local Li Auto real-energy dashboard."""

from __future__ import annotations

import argparse
import socket
import threading
import webbrowser

from li_energy import __version__
from li_energy.web import create_app


def _free_port(preferred: int) -> int:
    for port in range(preferred, preferred + 21):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise SystemExit(f"端口 {preferred}–{preferred + 20} 均被占用，请用 --port 指定其他端口")


def main() -> None:
    parser = argparse.ArgumentParser(description="理想汽车真实能耗统计（本地版）")
    parser.add_argument("--port", type=int, default=8765, help="本地端口，默认 8765")
    parser.add_argument("--host", default="127.0.0.1", help="监听地址，默认仅本机")
    parser.add_argument("--no-browser", action="store_true", help="启动后不自动打开浏览器")
    args = parser.parse_args()

    port = _free_port(args.port)
    url = f"http://127.0.0.1:{port}/"
    app = create_app()

    print("")
    print("  理想汽车 · 真实能耗账本")
    print(f"  v{__version__}")
    print("  ─────────────────────────────────────────")
    print(f"  已启动：{url}")
    print("  数据仅保存在本机 data/ 目录，按 Ctrl+C 退出。")
    print("")
    if not args.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        app.run(host=args.host, port=port, debug=False, threaded=True, use_reloader=False)
    except KeyboardInterrupt:
        print("\n已退出。")


if __name__ == "__main__":
    main()
