#!/usr/bin/env python3
"""Local demonstration adapter for chat06, using its original page templates and API.
This executes Python, not PHP, and stores chat data in SQLite, not MariaDB.
"""
import argparse
import hashlib
import hmac
import html
import json
import re
import secrets
import sqlite3
from datetime import datetime
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent
PASSWORD_HASH = "8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92"
SESSIONS = {}
LOGIN = (ROOT / "login.php").read_text(encoding="utf-8")
CHAT = (ROOT / "chat.php").read_text(encoding="utf-8")
# Render the upstream PHP templates: only the server-side blocks are substituted.
LOGIN = re.sub(r"<\?php.*?\?>", "", LOGIN, count=1, flags=re.S)
CHAT = re.sub(r"<\?php.*?\?>", "", CHAT, count=1, flags=re.S)


def connect(path):
    return sqlite3.connect(path, timeout=10)


def initialize(path):
    with connect(path) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS messages (
          MessageID INTEGER PRIMARY KEY AUTOINCREMENT,
          UserName TEXT NOT NULL CHECK(length(UserName) <= 15),
          Message TEXT NOT NULL CHECK(length(Message) <= 20),
          Timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        db.execute("CREATE TABLE IF NOT EXISTS deployment_meta (key TEXT PRIMARY KEY)")
        if not db.execute("SELECT 1 FROM deployment_meta WHERE key='seeded'").fetchone():
            dump = (ROOT / "chat.sql").read_text(encoding="utf-8")
            match = re.search(r"INSERT INTO `messages`.*?VALUES\s*(.*?);", dump, re.S)
            if not match:
                raise RuntimeError("Initial messages missing from chat.sql")
            rows = re.findall(r"\((\d+), '([^']*)', '([^']*)', '([^']*)'\)", match.group(1))
            if len(rows) != 6:
                raise RuntimeError("Expected six upstream seed messages")
            db.executemany("INSERT INTO messages VALUES (?, ?, ?, ?)", rows)
            db.execute("INSERT INTO deployment_meta VALUES ('seeded')")


class Handler(BaseHTTPRequestHandler):
    def reply(self, body, status=200, typ="text/html; charset=utf-8", headers=None):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(data)

    def user(self):
        cookies = SimpleCookie()
        try:
            cookies.load(self.headers.get("Cookie", ""))
        except Exception:
            return None
        cookie = cookies.get("chat_session")
        return SESSIONS.get(cookie.value) if cookie else None

    def login_page(self, message=""):
        return re.sub(r"<\?php.*?\?>", lambda _: message, LOGIN, count=1, flags=re.S)

    def do_GET(self):
        route = urlsplit(self.path)
        if route.path in ("/", "/login.php"):
            self.reply(self.login_page())
        elif route.path == "/chat.php":
            user = self.user()
            if not user:
                self.reply("Требуется логин", status=401)
            else:
                self.reply(CHAT.replace('<?=$_SESSION["user"]?>', html.escape(user)))
        elif route.path == "/api/history.php":
            if not self.user():
                self.reply("[]", status=401, typ="application/json")
                return
            with connect(self.server.database) as db:
                rows = db.execute("SELECT * FROM messages ORDER BY Timestamp DESC, MessageID DESC").fetchall()
            # Upstream page renders history via innerHTML; escape text for that view.
            rows = [(i, html.escape(u), html.escape(m), ts) for i,u,m,ts in rows]
            self.reply(json.dumps(rows, ensure_ascii=False), typ="application/json; charset=utf-8")
        elif route.path == "/api/addMessage.php":
            user = self.user()
            if not user:
                self.reply("Требуется логин", status=401)
                return
            message = parse_qs(route.query).get("msg", [""])[0]
            if not message.strip() or len(message) > 20:
                self.reply("Длина сообщения: от 1 до 20 символов", status=400)
                return
            stamp = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S")
            with connect(self.server.database) as db:
                db.execute("INSERT INTO messages(UserName,Message,Timestamp) VALUES(?,?,?)",
                          (user, message, stamp))
            self.reply("", typ="text/plain; charset=utf-8")
        else:
            self.reply("Not found", status=404)

    def do_POST(self):
        if urlsplit(self.path).path not in ("/", "/login.php"):
            self.reply("Not found", status=404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        if length > 8192:
            self.reply("Request too large", status=413)
            return
        form = parse_qs(self.rfile.read(length).decode("utf-8"))
        user = form.get("user", [""])[0].strip()
        password = form.get("pwd", [""])[0]
        if not 0 < len(user) <= 15 or not hmac.compare_digest(
            hashlib.sha256(password.encode("utf-8")).hexdigest(), PASSWORD_HASH
        ):
            self.reply(self.login_page("неверный пароль или имя"))
            return
        session = secrets.token_urlsafe(32)
        SESSIONS[session] = user
        greeting = f'Привет, {html.escape(user)}!<meta http-equiv="refresh" content="3; url=chat.php">'
        self.reply(self.login_page(greeting), headers={
            "Set-Cookie": f"chat_session={session}; Path=/; HttpOnly; SameSite=Lax"
        })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--db", type=Path, default=ROOT / "chat-local.sqlite3")
    args = parser.parse_args()
    initialize(args.db)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    server.database = args.db
    print(f"chat06 (Python/SQLite adapter): http://127.0.0.1:{args.port}/login.php", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
