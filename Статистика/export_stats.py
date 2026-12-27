"""Daily Studio exports for the shared Windows browser profile."""
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
import os
import re
import sqlite3
import sys
from urllib.parse import parse_qs, urlsplit
import subprocess
from time import sleep
import tempfile
import xml.etree.ElementTree as ET
from zipfile import ZipFile

REMOTE = "https://github.com/Ivan-Galkin/dzen_new.git"
MSK = timezone(timedelta(hours=3))
DAY = timedelta(days=1)
REFRESH_DAYS = 5
START = date(2026, 12, 10)
OLD_STYLE = "По старому стилю"
CHANNELS = {
    "Барская воля": "6ae66f59e7c94415a6b7bed0",
    "Свои и чужие": "6abaedf23d86857e41a5326c",
    "Общая кухня": "6abf9e78978ea5735f0256cc",
    "Маменька велела": "6ac2b2c6e271ea3da0f47ca1",
    "Лазурная": "6aed19b0b53ae82b53421f61",
    "Тётя Айгуль": "6af1167cf77a4312d1c11381",
    "ЖЖИ": "6ada8d1aa71ae9124777eede",
    OLD_STYLE: "6b31224b28e5e74ab153053a",
}
NAMES = {
    "Лазурная": "Анастасия Лазурная | Писатель души",
    "Тётя Айгуль": "Тётя Айгуль | Рецепты и истории с Юга",
    "ЖЖИ": "ЖЖИ | Жизненные женские истории",
}



HISTORY = {
    OLD_STYLE: date(2026,12,23),
    "Барская воля": date(2026,11,2), "Свои и чужие": date(2026,9,29),
    "Общая кухня": date(2026,10,26), "Маменька велела": date(2026,10,26),
    "Лазурная": date(2026,11,7), "Тётя Айгуль": date(2026,11,12),
    "ЖЖИ": date(2026,12,7),
}
GENERAL = "Аналитика/Выгрузки"
SUBS = "Аналитика/Выгрузки_подписчики"


def report_url(folder, day, subscribers=False):
    start = int(datetime.combine(day, time.min, MSK).timestamp()) * 1000
    return (f"https://dzen.ru/profile/editor/id/{CHANNELS[folder]}/publications-stat"
            "?publicationsSelectedField=pageViews&statType=publications&intervalType=custom"
            f"&intervalStart={start}&intervalEnd={start + 86399999}" + ("&subscribersOnly=true" if subscribers else ""))


def validate(path, folder, day):
    with ZipFile(path) as book:
        if sum(x.file_size for x in book.infolist()) > 100_000_000 or book.testzip():
            raise ValueError("Повреждённый или слишком большой Excel")
        strings = []
        if "xl/sharedStrings.xml" in book.namelist():
            strings = ["".join(s.itertext()) for s in ET.fromstring(book.read("xl/sharedStrings.xml"))]
        sheet = ET.fromstring(book.read("xl/worksheets/sheet1.xml"))
        values = {}
        for cell in sheet.findall(".//{*}c"):
            value = cell.findtext("{*}v", "")
            if cell.get("t") == "s":
                value = strings[int(value)]
            elif cell.get("t") == "inlineStr":
                value = "".join(cell.itertext())
            values[cell.get("r")] = value
    title = f'Публикации канала "{NAMES.get(folder, folder)}", по времени события, период {day} - {day}'
    if values.get("A1") != title:
        raise ValueError(f"Проверьте канал и период Excel: {values.get('A1', '')[:180]}")
    if values.get("A4") != "Всего" or values.get("F3") != "Показы" or not values.get("F4"):
        raise ValueError("В Excel нет таблицы с итогами")
    ids = set(re.findall(r"/id/([a-f0-9]{24})/", " ".join(v for k,v in values.items() if k.startswith("E"))))
    if ids and ids != {CHANNELS[folder]}:
        raise ValueError("Ссылки в Excel ведут на другой канал")
    return len([k for k in values if k.startswith("E") and values[k].startswith("https://")])


FILTER = """element => {
    for (let el=element; el && el!==document.body; el=el.parentElement) {
        if (el.innerText.trim()!==element.innerText.trim()) break;
        for (const key of ['aria-pressed','aria-checked','aria-selected']) {
            const v = el.getAttribute(key);
            if (v==='true' || v==='false') return v==='true';
        }
        const c=getComputedStyle(el).backgroundColor.match(/[0-9.]+/g);
        if (c && c.length>=3 && (c.length===3 || Number(c[3])>=0.9)) {
            const mean=c.slice(0,3).reduce((s,x)=>s+Number(x),0)/3;
            if (mean<100) return true;
            if (mean>190) return false;
        }
    }
    return null;
}"""


def verify_filter(page, url, subscribers):
    actual, wanted = urlsplit(page.url), urlsplit(url)
    params = parse_qs(actual.query)
    if (actual.scheme, actual.netloc, actual.path.rstrip("/")) != (wanted.scheme, wanted.netloc, wanted.path):
        raise PermissionError("Проверьте авторизацию и доступ к каналу.")
    for key in ("intervalStart","intervalEnd","statType","intervalType"):
        if params.get(key) != parse_qs(wanted.query)[key]:
            raise ValueError("Студия изменила период или вид статистики")
    if params.get("subscribersOnly",["false"]) != ["true" if subscribers else "false"]:
        raise ValueError("Фильтр в адресе не совпал с выбранной аудиторией")
    toggle = page.get_by_text("Только подписчики",exact=True).filter(visible=True)
    toggle.first.wait_for(timeout=10000)
    for _ in range(20):
        if toggle.count()==1 and toggle.evaluate(FILTER) is subscribers:
            return
        page.wait_for_timeout(250)
    raise ValueError("Не подтверждено состояние кнопки «Только подписчики». Файл пропущен.")


def download(page, folder, day, path, subscribers=False):
    url = report_url(folder, day, subscribers)
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    def visible(label):
        return page.get_by_text(label, exact=True).filter(visible=True)
    if page.url.split("?")[0].rstrip("/") != url.split("?")[0]:
        raise PermissionError("Проверьте авторизацию и доступ к каналу.")
    visible("По дате события").first.wait_for()
    visible("Все платформы").first.wait_for()
    # The summary row is optional. Validate the actual period in the Excel header.
    reports = page.get_by_text(re.compile(r"^\s*Отч[её]т\s*$", re.I)).filter(visible=True)
    reports.first.wait_for(timeout=15000)
    if page.url.split("?")[0].rstrip("/") != url.split("?")[0]:
        raise ValueError("Студия сменила адрес канала. Проверьте вход.")
    verify_filter(page,url,subscribers)
    reports.click(timeout=15000)
    visible("Выбранный период").first.wait_for(timeout=15000)
    reports.nth(1).wait_for(timeout=15000)
    buttons = reports.all()
    if len(buttons) != 2:
        raise ValueError("Не удалось определить кнопку скачивания отчёта")
    lower = max(buttons, key=lambda b: b.bounding_box()["y"])
    verify_filter(page,url,subscribers)
    with page.expect_download(timeout=90000) as event:
        lower.click(timeout=15000)
    event.value.save_as(path)
    validate(path, folder, day)


def git(repo, *args, data=None):
    result = subprocess.run(["git", "-C", str(repo), *args], input=data,
                            capture_output=True, timeout=240)
    if result.returncode:
        raise RuntimeError(result.stderr.decode("utf8", "replace")[-500:])
    return result.stdout.decode("utf8").strip()


def fetch(repo):
    git(repo, "fetch", "--no-auto-maintenance", "--depth=1", "--no-tags", REMOTE, "refs/heads/master")
    return git(repo, "rev-parse", "FETCH_HEAD")


def inventory(repo, head):
    files = {}
    listing = git(repo, "ls-tree", "-r", "-z", head, "--", GENERAL+"/", SUBS+"/")
    for record in listing.split("\0"):
        if not record:
            continue
        info, path = record.split("\t", 1)
        match = re.fullmatch(r"Аналитика/Выгрузки(?:_подписчики)?/([^/]+)/dzen_stat_(\d{4}-\d\d-\d\d)_\2(?: \(\d+\))?\.xlsx", path)
        if match and match[1] in CHANNELS:
            key = match[1], date.fromisoformat(match[2])
            if path.startswith(SUBS+"/"):
                key += ("subs",)
            if key in files:
                files[key] = None
            else:
                files[key] = path, info.split()[2]
    return files


def plan(folder, today, files, subscribers=False, history=False):
    day = today - DAY
    refresh_from = today - REFRESH_DAYS * DAY
    start = HISTORY[folder] if history else min(START, refresh_from)
    if folder == OLD_STYLE:
        start = max(start, HISTORY[folder])
    while day >= start:
        key = (folder,day,"subs") if subscribers else (folder,day)
        if key not in files or (not history and day >= refresh_from):
            yield day
        day -= DAY


def retry_fetch(repo, log):
    for attempt in range(3):
        try:
            return fetch(repo)
        except (RuntimeError, subprocess.TimeoutExpired) as exc:
            log(f"Git fetch, попытка {attempt + 1}/3: {exc}")
            if attempt == 2:
                raise
            sleep(3 * (attempt + 1))


def publish(repo, head, original, pending, log=print):
    for attempt in range(3):
        current = inventory(repo, head)
        git(repo, "read-tree", head)
        for key, (path, blob) in pending.items():
            if current.get(key) == (path, blob):
                continue
            if current.get(key) != original.get(key) or (key in current and not current[key]):
                raise RuntimeError(f"Файл параллельно изменён: {path}. Повторите запуск.")
            git(repo, "update-index", "--add", "--cacheinfo", "100644", blob, path)
        tree = git(repo, "write-tree")
        if tree == git(repo, "rev-parse", head + "^{tree}"):
            return head
        commit = git(repo, "-c", "user.name=Dzen Statistics", "-c", "user.email=stats@localhost",
                     "commit-tree", tree, "-p", head, "-m", "Обновить ежедневные отчёты Студии Дзена")
        try:
            git(repo, "push", REMOTE, commit + ":refs/heads/master")
            return commit
        except (RuntimeError, subprocess.TimeoutExpired) as exc:
            log(f"Git push, попытка {attempt + 1}/3: {exc}")
            sleep(3 * (attempt + 1))
            head = retry_fetch(repo, log)
            if attempt == 2:
                remote_files = inventory(repo, head)
                if all(remote_files.get(key) == value for key, value in pending.items()):
                    return head
                raise


def run(state, log, history=False):
    from playwright.sync_api import sync_playwright
    repo = state / "stats-git"
    repo.mkdir(exist_ok=True)
    if not (repo / "HEAD").exists():
        git(repo, "init", "--bare")
    log("Статистика 19.12.1 — " + ("история подписчиков" if history else "общая и подписчики"))
    today = datetime.now(MSK).date()
    head = retry_fetch(repo, log)
    log(f"Исходная версия master — {head}")
    files = inventory(repo, head)
    pending = {}
    failures = 0
    checked = [0,0]
    sent = 0

    def flush():
        nonlocal head, sent
        if pending:
            log(f"Отправляю в GitHub файлов: {len(pending)}")
            head = publish(repo, head, files, pending, log)
            files.update(pending)
            sent += len(pending)
            log(f"GitHub master — {head}, файлов: {len(pending)}")
            pending.clear()

    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        ctx = pw.chromium.launch_persistent_context(str(state / "profiles" / "main"),
                  headless=False, locale="ru-RU", timezone_id="Europe/Moscow", accept_downloads=True)
        try:
            page = ctx.new_page()
            for subscribers in ([True] if history else [False,True]):
                log("Только подписчики" if subscribers else "Все читатели")
                for folder in CHANNELS:
                    if page.is_closed() or "captcha" in page.url.lower() or "passport." in page.url:
                        raise PermissionError("Проверьте вход в Студию и повторите запуск.")
                    days = list(plan(folder, today, files, subscribers, history))
                    log(f"{folder} — в плане дней: {len(days)}")
                    for day in days:
                        key = (folder,day,"subs") if subscribers else (folder,day)
                        log(f"{folder} — {day}")
                        if key in files and files[key] is None:
                            failures += 1
                            log("В папке несколько отчётов за эту дату. Проверьте вручную.")
                            continue
                        name = f"dzen_stat_{day}_{day}.xlsx"
                        base = SUBS if subscribers else GENERAL
                        target, previous = files.get(key, (f"{base}/{folder}/{name}", None))
                        path = Path(tmp) / name
                        try:
                            download(page, folder, day, path, subscribers)
                            blob = git(repo, "hash-object", "-w", "--stdin", data=path.read_bytes())
                            if blob != previous:
                                pending[key] = target, blob
                            checked[int(subscribers)] += 1
                            log("Excel проверен" if blob != previous else "Файл совпадает")
                        except Exception as exc:
                            failures += 1
                            log(f"Ошибка: {str(exc)[:450]}")
                            if page.is_closed() or "captcha" in page.url.lower() or "passport." in page.url:
                                raise PermissionError("Проверьте вход в Студию и повторите запуск.") from exc
                            if isinstance(exc, PermissionError) or "Timeout" in str(exc) or "фильтр" in str(exc).lower() or "кнопки" in str(exc):
                                log("Оставшиеся даты этого канала отложены до следующего запуска.")
                                break
                        if history and len(pending) >= 10:
                            flush()
                    if history:
                        flush()
                flush()
        finally:
            ctx.close()
    log(f"Проверено общих: {checked[0]}, по подписчикам: {checked[1]}. Передано в GitHub: {sent}. Ошибок: {failures}")
    return int(bool(failures))


if __name__ == "__main__":
    history = sys.argv[1:] == ["--history"]
    if sys.argv[1:] and not history:
        raise SystemExit("Неизвестный параметр")
    state = Path(os.environ["LOCALAPPDATA"]) / "DzenDraftLoader"
    state.mkdir(exist_ok=True)
    lock = sqlite3.connect(state / "lock.sqlite", timeout=0)
    try:
        lock.execute("BEGIN EXCLUSIVE")
    except sqlite3.OperationalError:
        raise SystemExit("Загрузчик уже работает или журнал блокировки недоступен.")
    try:
        label = "stats-history" if history else "stats-report"
        report_path = state / (label+".txt")
        if report_path.exists():
            report_path.replace(state / (label+"-previous.txt"))
        with report_path.open("w", encoding="utf-8-sig") as report:
            def log(message):
                print(message, flush=True)
                print(message, file=report, flush=True)
            try:
                log(f"Начало {datetime.now(MSK):%Y-%m-%d %H:%M:%S} МСК")
                raise SystemExit(run(state, log, history))
            except Exception as error:
                log(f"Остановлено: {error}")
                raise SystemExit(1)
    finally:
        lock.close()
