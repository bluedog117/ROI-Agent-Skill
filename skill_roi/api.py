import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Dict, Tuple

from .schemas import SchemaError
from .storage import connect, ingest_event, init_db


class CollectorApp:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = connect(self.db_path)
        try:
            init_db(conn)
        finally:
            conn.close()

    def handle_event(self, event: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
        conn = connect(self.db_path)
        try:
            ingest_event(conn, event)
            return 202, {"status": "accepted"}
        except SchemaError as exc:
            return 422, {"status": "rejected", "error": str(exc)}
        finally:
            conn.close()


def make_handler(app: CollectorApp):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802 - stdlib callback name
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length).decode("utf-8")
            try:
                event = json.loads(body)
            except json.JSONDecodeError as exc:
                status, payload = 400, {"status": "rejected", "error": str(exc)}
            else:
                status, payload = app.handle_event(event)
            encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

    return Handler


def run_server(db_path: Path, port: int = 8787) -> None:
    app = CollectorApp(db_path)
    server = HTTPServer(("127.0.0.1", port), make_handler(app))
    server.serve_forever()
