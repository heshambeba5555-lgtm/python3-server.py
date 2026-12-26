"""نظام إدارة الامتحانات - خادم محلي (مكتبة بايثون القياسية فقط)."""
import json, sqlite3, shutil, webbrowser
from contextlib import closing
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
DB = ROOT / "exams.db"
PORT = 8000
HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
KEYS = {"PERIODS": list, "STAFF": list, "EMPTY_ROOMS": list, "DIST_ROWS": list,
        "SENIOR_GROUPS": list, "HALLS": list, "SETTINGS": dict, "ATTENDANCE": dict}

def query(sql, args=()):
    with closing(sqlite3.connect(DB, timeout=10)) as con, con:
        return con.execute(sql, args).fetchall()

def init():
    if DB.exists():  # نسخة احتياطية عند كل تشغيل
        folder = ROOT / "backups"
        folder.mkdir(exist_ok=True)
        shutil.copy2(DB, folder / f"exams_{datetime.now():%Y%m%d_%H%M%S}.db")
    query("CREATE TABLE IF NOT EXISTS data(key TEXT PRIMARY KEY, value TEXT, updated TEXT)")

class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, kind="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host") not in HOSTS:
            return self.send(403, b"{}")
        if self.path == "/":
            html = (ROOT / "index.html").read_text(encoding="utf-8")
            html = html.replace("</body>", '<script src="/app.js"></script></body>')
            self.send(200, html.encode(), "text/html")
        elif self.path == "/app.js":
            self.send(200, (ROOT / "app.js").read_bytes(), "text/javascript")
        elif self.path == "/api/data":
            saved = {k: json.loads(v) for k, v in query("SELECT key, value FROM data")}
            self.send(200, json.dumps(saved, ensure_ascii=False).encode())
        else:
            self.send(404, b"{}")

    def do_PUT(self):
        key = self.path.removeprefix("/api/data/")
        if (self.headers.get("Host") not in HOSTS or key not in KEYS
                or self.headers.get("Content-Type") != "application/json"):
            return self.send(403, b"{}")
        try:
            value = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert isinstance(value, KEYS[key])
        except (ValueError, TypeError, AssertionError):
            return self.send(400, b"{}")
        query("INSERT OR REPLACE INTO data VALUES(?,?,?)",
              (key, json.dumps(value, ensure_ascii=False), datetime.now().isoformat()))
        self.send(200, b"{}")

    def log_message(self, *args):
        pass

if __name__ == "__main__":
    init()
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    url = f"http://127.0.0.1:{PORT}"
    print("البرنامج يعمل على", url, "- للإيقاف اضغط Ctrl+C")
    webbrowser.open(url)
    server.serve_forever()
