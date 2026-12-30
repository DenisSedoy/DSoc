#!/usr/bin/env python3
"""Generate a factual report from the actual test evidence."""
import json
from pathlib import Path
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT=Path(__file__).resolve().parent
REPO="https://github.com/yand1960/chat06/tree/main"
COMMIT="fb61a8ac17e3a8ee55eb7eb0239358292866b94a"

def doc_base():
    doc=Document()
    sec=doc.sections[0]
    sec.page_width=Inches(8.27)
    sec.page_height=Inches(11.69)
    sec.top_margin=sec.bottom_margin=Inches(0.85)
    sec.left_margin=sec.right_margin=Inches(0.9)
    for name in ("Normal","Title","Heading 1","Heading 2","Caption","List Bullet"):
        style=doc.styles[name]
        style.font.name="Times New Roman"
        style.font.size=Pt(12)
        style.font.color.rgb=RGBColor(0,0,0)
        style.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"),"Times New Roman")
        pf=style.paragraph_format
        pf.line_spacing=1.1
        pf.space_after=Pt(6)
    normal=doc.styles["Normal"]
    normal.paragraph_format.space_before=Pt(0)
    for name,size in [("Title",19),("Heading 1",15),("Heading 2",13)]:
        st=doc.styles[name]
        st.font.size=Pt(size)
        st.font.bold=True
        st.paragraph_format.keep_with_next=True
        st.paragraph_format.space_before=Pt(10 if name!="Title" else 0)
    for border in doc.styles["Title"].element.xpath("./w:pPr/w:pBdr/w:bottom"):
        border.set(qn("w:val"),"nil")
    doc.styles["Caption"].font.size=Pt(10)
    doc.styles["Caption"].font.italic=True
    footer=sec.footer.paragraphs[0]
    footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
    field=OxmlElement("w:fldSimple")
    field.set(qn("w:instr"),"PAGE")
    footer._p.append(field)
    doc.core_properties.title="DeploymentReport — chat06"
    doc.core_properties.subject="Развёртывание учебного чата"
    doc.add_paragraph("Отчёт о развёртывании chat06",style="Title")
    return doc

def source(doc):
    doc.add_paragraph("Исходный репозиторий: "+REPO+". Ветка main.")
    p=doc.add_paragraph("Коммит: "+COMMIT)
    p.paragraph_format.space_after=Pt(8)

def table(doc, rows, timestamp_note=None):
    tab=doc.add_table(rows=1,cols=3)
    tab.style="Table Grid"
    tab.autofit=False
    for i,w in enumerate([0.72,1.35,4.36]):
        tab.columns[i].width=Inches(w)
    for i,title in enumerate(["ID","Пользователь","Сообщение"]):
        c=tab.rows[0].cells[i]
        c.width=tab.columns[i].width
        c.text=title
        shading=OxmlElement("w:shd"); shading.set(qn("w:fill"),"E7EAF0")
        c._tc.get_or_add_tcPr().append(shading)
        for run in c.paragraphs[0].runs: run.bold=True
    for id_,user,message,*_ in sorted(rows,key=lambda r:int(r[0])):
        cells=tab.add_row().cells
        for i,value in enumerate([str(id_),str(user),str(message)]):
            cells[i].width=tab.columns[i].width
            cells[i].text=value
    for row in tab.rows:
        for c in row.cells:
            for p in c.paragraphs:
                p.paragraph_format.space_before=Pt(4)
                p.paragraph_format.space_after=Pt(4)
    if timestamp_note:
        doc.add_paragraph(timestamp_note,style="Caption")

def picture(doc,path,caption,width=6.3):
    p=doc.add_paragraph()
    p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next=True
    p.add_run().add_picture(str(path),width=Inches(width))
    c=doc.add_paragraph(caption,style="Caption")
    c.alignment=WD_ALIGN_PARAGRAPH.CENTER

def create_preliminary_report(evidence, target):
    result=json.loads((evidence/"test-result.json").read_text(encoding="utf-8"))
    assert result["result"]=="PASS"
    doc=doc_base()
    p=doc.add_paragraph("Подготовительная проверка: переносимый вариант")
    p.runs[0].bold=True
    source(doc)
    doc.add_paragraph("Цель работы",style="Heading 1")
    doc.add_paragraph("Подготовить локальное развёртывание PHP-чата с базой данных, войти под именем «Вася», отправить несколько сообщений и подтвердить их сохранение.")
    doc.add_paragraph("Подготовка приложения",style="Heading 1")
    for line in [
        "Получены шесть исходных файлов приложения; их Git-хеши сверены с репозиторием.",
        "Добавлены Dockerfile и compose.yaml для запуска PHP/Apache и MariaDB. В dal/chatdb.php настроено подключение через переменные окружения, UTF-8 и параметризованный INSERT.",
        "Из-за отсутствия PHP и MariaDB в доступной среде создан отдельный адаптер portable.py (Python 3.12 и SQLite), использующий шаблоны исходных страниц и те же HTTP-маршруты."
    ]: doc.add_paragraph(line,style="List Bullet")
    doc.add_paragraph("Фактические результаты HTTP-проверки",style="Heading 1")
    doc.add_paragraph("Проверка 30.12.2026: страница входа и чат вернули HTTP 200; вход с неверным паролем отклонён. После входа «Вася» три запроса отправки получили HTTP 200. API истории вернул девять записей, включая три новые; повторное открытие SQLite подтвердило сохранение.")
    table(doc,result["sent_as_Вася"],"Таблица 1. Реальные записи из базы SQLite (а не MySQL).")
    doc.add_paragraph("Доказательства и ограничение",style="Heading 1")
    doc.add_paragraph("Журнал HTTP, test-result.json и снимок SQLite включены в папку evidence. Скриншоты работающего PHP-приложения не получены: браузер не смог открыть локальный сервер, а PHP и MariaDB отсутствуют. Это не итоговое подтверждение запуска исходного PHP/MySQL-приложения.")
    doc.add_page_break()
    doc.add_paragraph("Завершение проверки на компьютере",style="Heading 1")
    doc.add_paragraph("Вариант Docker",style="Heading 2")
    doc.add_paragraph("В папке webdev запустить docker compose up -d --build. После старта контейнеров открыть http://127.0.0.1:8080/login.php.")
    doc.add_paragraph("Вариант Windows/XAMPP",style="Heading 2")
    doc.add_paragraph("Запустить Apache и MySQL. Скопировать login.php, chat.php и каталоги api, dal в htdocs/webdev. В phpMyAdmin создать БД chat и импортировать chat.sql. Открыть http://localhost/webdev/login.php.")
    doc.add_paragraph("Авторизация и снимки экрана",style="Heading 2")
    doc.add_paragraph("Имя: Вася. Учебный пароль: 123456. Отправить три реплики и убедиться, что они видны в истории после обновления страницы.")
    doc.add_paragraph("Для автоматического получения скриншотов и замены данного файла окончательным отчётом выполнить в webdev:")
    for line in [
        "python -m pip install playwright python-docx",
        "python -m playwright install chromium",
        "python capture_php.py --base-url http://127.0.0.1:8080"
    ]:
        p=doc.add_paragraph(line)
        p.runs[0].font.name="Courier New"; p.runs[0].font.size=Pt(10.5)
        p.paragraph_format.space_after=Pt(3)
    doc.add_paragraph("При XAMPP вместо адреса Docker использовать http://localhost/webdev. Сценарий проверит фактическое добавление новых сообщений, сделает два снимка и пересоздаст DeploymentReport.docx.")
    doc.add_paragraph("Вручную: вставить снимок входа и снимок истории с репликами Васи; указать реально использованный PHP/MySQL-стек.")
    doc.add_paragraph("Вывод",style="Heading 1")
    doc.add_paragraph("Переносимая функциональная проверка прошла успешно. Для выполнения требований задания необходимо запустить основной PHP-вариант, получить скриншоты и разместить окончательные файлы в webdev своего репозитория на основной ветке.")
    doc.save(target)

def create_php_report(result,evidence,target):
    assert result["result"]=="PASS" and result["reload"] and not result["javascript_errors"]
    assert len(result["new_messages"])==3
    for filename in ["01-login.png","02-chat.png"]:
        assert (evidence/filename).is_file()
    doc=doc_base()
    source(doc)
    url=result["url"]
    doc.add_paragraph("Цель работы",style="Heading 1")
    doc.add_paragraph("Развернуть исходный PHP-чат, войти от имени пользователя «Вася» и подтвердить отправку реплик с сохранением в общей истории.")
    doc.add_paragraph("Ход развёртывания",style="Heading 1")
    if "8080" in url:
        detail="Подготовлены контейнеры PHP/Apache и MariaDB, база chat инициализируется из chat.sql. Приложение доступно по локальному адресу."
    else:
        detail="PHP-приложение размещено на локальном веб-сервере, база chat подготовлена из дампа chat.sql."
    doc.add_paragraph("Получен код из ветки main. "+detail)
    doc.add_paragraph("Адрес: "+url+". В dal/chatdb.php настроены параметры подключения и кодировка utf8mb4; для записи используется подготовленный запрос.")
    doc.add_paragraph("Проверка входа",style="Heading 1")
    doc.add_paragraph("В форму введено имя «Вася» и учебный пароль. После входа открыт чат с именем пользователя в заголовке.")
    picture(doc,evidence/"01-login.png","Рисунок 1. Форма входа запущенного PHP-приложения.",5.95)
    doc.add_page_break()
    doc.add_paragraph("Проверка отправки сообщений",style="Heading 1")
    doc.add_paragraph("Через кнопку «Послать» отправлены три сообщения. API истории вернул три новых записи с уникальными идентификаторами. После обновления страницы все реплики отображаются в чате.")
    picture(doc,evidence/"02-chat.png","Рисунок 2. Работающий чат после отправки реплик и обновления страницы.",5.95)
    table(doc,result["new_messages"],"Таблица 1. Новые записи, полученные через API истории.")
    doc.add_paragraph("Вывод",style="Heading 1")
    doc.add_paragraph("Вход и отправка сообщений выполнены; API истории возвращает HTTP 200. Приложение функционирует, условие проверки от имени Васи выполнено.")
    doc.save(target)

if __name__=="__main__":
    create_preliminary_report(ROOT/"evidence",ROOT/"DeploymentReport.docx")
