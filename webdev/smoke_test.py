#!/usr/bin/env python3
"""HTTP end-to-end test of the portable adapter; creates a new test database."""
import argparse
import http.cookiejar
import json
import sqlite3
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from portable import Handler, initialize

MESSAGES = ["Привет всем!", "Чат работает!", "Проверка связи."]

def run(path):
    if path.exists():
        raise FileExistsError(f"Refusing to overwrite existing database: {path}")
    initialize(path)
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.database = path
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    jar = http.cookiejar.CookieJar()
    session = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    def get(route):
        with session.open(base + route, timeout=5) as response:
            return response.status, response.read().decode("utf-8")
    def guard(route):
        try:
            urllib.request.urlopen(base+route,timeout=5)
        except urllib.error.HTTPError as error:
            assert error.code == 401, error
        else:
            raise AssertionError("Anonymous request was accepted")
    report = {}
    try:
        status, login = get("/login.php")
        assert status == 200 and 'name="user"' in login and 'name="pwd"' in login
        report["login_get"] = status
        guard("/chat.php")
        guard("/api/addMessage.php?msg=test")
        report["anonymous_blocked"] = True
        form = urllib.parse.urlencode({"user":"Вася","pwd":"wrong"}).encode()
        with session.open(base + "/login.php", form, timeout=5) as response:
            assert "неверный пароль" in response.read().decode("utf-8")
        report["wrong_password_rejected"] = True
        form = urllib.parse.urlencode({"user":"Вася","pwd":"123456"}).encode()
        with session.open(base + "/login.php", form, timeout=5) as response:
            assert response.status == 200 and "Привет, Вася!" in response.read().decode("utf-8")
        assert list(jar)
        status, chat = get("/chat.php")
        assert status == 200 and "<h1>Вася</h1>" in chat and "Послать" in chat
        report["authenticated_chat"] = status
        for message in MESSAGES:
            status, body = get("/api/addMessage.php?" + urllib.parse.urlencode({"msg":message}))
            assert status == 200 and body == ""
        status, history = get("/api/history.php")
        rows = json.loads(history)
        assert status == 200
        assert [row[2] for row in rows if row[1]=="Вася"] == list(reversed(MESSAGES)), rows
        assert len(rows)==9
        report["history_http"] = status
        report["history_records"] = len(rows)
        report["sent_as_Вася"] = [row for row in rows if row[1]=="Вася"]
        # Reopening the database verifies persistence independently of the HTTP session.
        with sqlite3.connect(path) as db:
            persisted = db.execute("SELECT * FROM messages WHERE UserName=? ORDER BY MessageID",("Вася",)).fetchall()
        assert [row[2] for row in persisted] == MESSAGES
        report["database_persistence"] = True
        report["result"] = "PASS"
        print(json.dumps(report,ensure_ascii=False,indent=2))
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, help="Keep results in a new SQLite file (optional)")
    args=parser.parse_args()
    if args.db:
        run(args.db)
    else:
        with tempfile.TemporaryDirectory() as folder:
            run(Path(folder)/"test.sqlite3")
