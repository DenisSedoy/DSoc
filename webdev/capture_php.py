#!/usr/bin/env python3
"""Verify the live PHP deployment, capture screenshots and create the report.
Requires playwright, Chromium, python-docx. Start Docker/XAMPP first.
"""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from make_report import create_php_report

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / "evidence"
MESSAGES = ["Привет всем!", "Чат работает!", "Проверка связи."]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    parser.add_argument("--channel", choices=["chrome","msedge","chromium"], help="Use an already-installed browser")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    EVIDENCE.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=args.channel) if args.channel else p.chromium.launch()
        context = browser.new_context(viewport={"width":900,"height":620}, device_scale_factor=1.5, locale="ru-RU")
        page = context.new_page()
        errors = []
        page.on("pageerror",lambda e: errors.append(str(e)))
        login = page.goto(base+"/login.php", wait_until="domcontentloaded")
        assert login and login.status==200, "Страница входа не открылась"
        header = login.headers.get("server","")
        assert "BaseHTTP" not in header and "Python" not in header, "Обнаружен адаптер Python, а не PHP"
        page.locator('input[name="user"]').fill("Вася")
        page.locator('input[name="pwd"]').fill("123456")
        page.screenshot(path=str(EVIDENCE/"01-login.png"))
        page.locator('button').click()
        page.wait_for_url("**/chat.php",timeout=12000)
        assert page.locator("h1").inner_text()=="Вася", "Вход не выполнен"
        api=base+"/api/history.php"
        initial=page.request.get(api)
        assert initial.status==200
        known={str(row[0]) for row in initial.json()}
        for message in MESSAGES:
            page.locator("#msg").fill(message)
            with page.expect_response(lambda r: "/api/addMessage.php" in r.url) as sent:
                page.locator("button").click()
            assert sent.value.status==200
            page.wait_for_timeout(600)
        history=page.request.get(api)
        assert history.status==200
        rows=history.json()
        added=[row for row in rows if str(row[0]) not in known and row[1]=="Вася"]
        assert len(added)==3 and sorted(row[2] for row in added)==sorted(MESSAGES), added
        page.locator("#msg").fill("")
        page.reload()
        page.wait_for_function("document.getElementById('display').innerText.includes('Проверка связи.')")
        assert all(m in page.locator("#display").inner_text() for m in MESSAGES)
        assert not errors, errors
        page.screenshot(path=str(EVIDENCE/"02-chat.png"))
        result={"url":base+"/login.php","server":header,"php_header":login.headers.get("x-powered-by",""),
                "login":200,"authenticated_chat":True,"history_http":history.status,
                "new_messages":added,"reload":True,"javascript_errors":errors,"result":"PASS"}
        browser.close()
    (EVIDENCE/"php-test-result.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    create_php_report(result,EVIDENCE,ROOT/"DeploymentReport.docx")
    print("PASS: скриншоты сохранены в evidence/, DeploymentReport.docx обновлён.")

if __name__=="__main__":
    main()
