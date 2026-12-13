"""Windows. Первая пара каналов — Свои и чужие."""
import io
import os
import re
import sys
import time
import sqlite3
from datetime import datetime, timedelta, timezone
from getpass import getpass
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image
from playwright.sync_api import sync_playwright
from preview import CHANNEL, previews, parse

ROOT = Path(__file__).resolve().parent.parent
HOME = Path(os.getenv("LOCALAPPDATA", ".")) / "DzenDraftLoader"
DATA = HOME / "poster"
MSK = timezone(timedelta(hours=3))
TEST = {"Свёкор с одним мешком", "Телеграмма на развод"}
MAX_KEY = "max-" + urlsplit(CHANNEL["max"]).path.strip("/")
MAX = "https://platform-api2.max.ru"
MONTHS = "янв фев мар апр май июн июл авг сен окт ноя дек".split()


class Problem(Exception):
    pass


def secret(name):
    import win32crypt
    path = DATA / (name + ".bin")
    if path.exists():
        return win32crypt.CryptUnprotectData(path.read_bytes(), None, None, None, 1)[1].decode()
    value = getpass("Вставьте токен " + name + " (ввод скрыт), Enter: ").strip()
    if not value or any(c.isspace() for c in value):
        raise Problem("Нет токена " + name)
    path.write_bytes(win32crypt.CryptProtectData(value.encode(), name, None, None, None, 1))
    return value


def request(api, url, **kwargs):
    try:
        r = api.fetch(url, timeout=30000, max_redirects=0, **kwargs)
        if not r.ok:
            raise Problem(f"HTTP {r.status} при обращении к {urlsplit(url).hostname}")
        return r.json()
    except Problem:
        raise
    except Exception:
        raise Problem("Нет подтверждения от " + urlsplit(url).hostname) from None


def connect(api, platform):
    token = secret(MAX_KEY if platform == "max" else platform)
    if platform == "telegram":
        if not re.fullmatch(r"\d+:[\w-]+", token):
            raise Problem("Формат токена Telegram")
        def tg(method, **kw):
            return request(api, "https://api.telegram.org/bot" + token + "/" + method, **kw)["result"]
        chat = tg("getChat", params={"chat_id": CHANNEL["telegram"]})
        if chat["type"] != "channel" or "@" + chat["username"] != CHANNEL["telegram"]:
            raise Problem("Канал Telegram не совпал")
        cid = str(chat["id"])
        member = tg("getChatMember", params={"chat_id": cid, "user_id": str(tg("getMe")["id"])})
        if not member.get("can_post_messages"):
            raise Problem("Нет права публикации Telegram")
        def send(text, photo):
            return tg("sendPhoto", method="POST", multipart={
                "chat_id": cid, "caption": text, "photo": photo})["message_id"]
        return send

    headers = {"Authorization": token}
    def mx(route, **kw):
        return request(api, MAX + route, headers=headers, **kw)
    path = DATA / (MAX_KEY + "-id.txt")
    print("MAX —", CHANNEL["max"])
    seen = set()

    def matches(candidate):
        if candidate in seen:
            return False
        seen.add(candidate)
        try:
            chat = mx(f"/chats/{candidate}")
        except Problem as exc:
            if str(exc).startswith(("HTTP 403 ", "HTTP 404 ")):
                return False
            raise
        return (chat["type"] == "channel" and
                (chat.get("link") or "").rstrip("/") == CHANNEL["max"])

    cid = int(path.read_text()) if path.exists() else None
    if cid is None or not matches(cid):
        print("Добавьте бота MAX в указанный канал с правом публикации.")
        params = {"timeout": 10, "types": "bot_added"}
        for _ in range(12):
            response = mx("/updates", params=params)
            ids = (int(e["chat_id"]) for e in response["updates"]
                   if e.get("update_type") == "bot_added")
            cid = next((i for i in ids if matches(i)), None)
            if cid is not None:
                path.write_text(str(cid))
                break
            if response.get("marker") is not None:
                params["marker"] = response["marker"]
        else:
            raise Problem("Канал MAX не определён. Повторно добавьте бота во время подключения.")
    me = mx(f"/chats/{cid}/members/me")
    if not {"write", "post_edit_delete_message"}.intersection(me.get("permissions") or []):
        raise Problem("Выдайте боту MAX право писать посты и запустите ещё раз")

    def send(text, photo):
        url = mx("/uploads?type=image", method="POST")["url"]
        parsed = urlsplit(url)
        if parsed.scheme != "https" or not (parsed.hostname or "").endswith((".max.ru", ".oneme.ru")):
            raise Problem("Неизвестный адрес загрузки обложки")
        photos = request(api, url, headers=headers, method="POST", multipart={"data": photo})["photos"]
        image = next(iter(photos.values()))["token"]
        time.sleep(3)
        result = mx(f"/messages?chat_id={cid}", method="POST", data={
            "text": text, "attachments": [{"type": "image", "payload": {"token": image}}]})
        return result["message"]["body"]["mid"]
    return send


# Выбираем ближайшую общую строку с заголовком, датой и обложкой.
ROW = r"""a => {
  for (let e=a; e && e!==document.body; e=e.parentElement) {
    let text=e.innerText || '';
    if (!/\d{1,2}:\d{2}/.test(text)) continue;
    let links=[...e.querySelectorAll('a[href]')].filter(x=>x.href.includes('/a/'));
    if(links.some(x=>x.href.split('?')[0]!==a.href.split('?')[0])) break;
    let pics=[];
    for(let x of [e,...e.querySelectorAll('*')]){
      let box=x.getBoundingClientRect();
      if(Math.min(box.width,box.height)<45) continue;
      let src=x.currentSrc || getComputedStyle(x).backgroundImage.match(/^url\("(.+)"\)$/)?.[1];
      if(src) pics.push(src);
    }
    if(pics.length) return [text,pics[0]];
  }
}"""


def scheduled(text, now):
    match = re.search(r"(\d{1,2})\s+([а-яё]{3})[а-яё.]*\s+(\d{1,2}):(\d{2})", text.lower())
    if not match:
        raise Problem("Не найдена дата выхода")
    d, m, h, minute = match.groups()
    month = MONTHS.index(m) + 1
    year = now.year + int(now.month == 12 and month == 1)
    return datetime(year, month, int(d), int(h), int(minute), tzinfo=MSK)


def collect(ctx, test):
    page = ctx.new_page()
    base = CHANNEL["pending"]
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    page.get_by_text("Свои и чужие", exact=True).filter(visible=True).first.wait_for(timeout=30000)
    page.wait_for_function(r"() => /Ожидают публикации\s*\d+/.test(document.body.innerText)", timeout=30000)
    count = int(re.search(r"Ожидают публикации\s*(\d+)", page.inner_text("body"))[1])
    if not count:
        raise Problem("В Студии нет ожидающих публикаций")
    page.wait_for_timeout(1500)
    links = page.locator('a[href*="/a/"]')
    links.first.wait_for(state="attached", timeout=15000)
    sources = []
    for path in (ROOT / "Рассказы").rglob("Рассказ-*.md"):
        if not re.fullmatch(r"Рассказ-\d+(?:_ГОТОВО-К-ВСТАВКЕ)?\.md", path.name):
            continue
        raw = path.read_text(encoding="utf-8-sig")
        try:
            article = parse(raw)
        except ValueError:
            continue
        sources.append((raw, " ".join(article.body.split())[:55]))
    jobs = {}
    for a in links.all():
        url = a.evaluate("a=>a.href.split('?')[0].split('#')[0]")
        if not re.fullmatch(r"https://dzen\.ru/a/[\w-]+", url) or url in jobs:
            continue
        row = a.evaluate(ROW)
        if not row:
            continue
        text, src = row
        title = next((line.strip() for line in text.splitlines() if line.strip()), "")
        if test and title not in TEST:
            continue
        if page.url != base or not re.search(r"Ожидает\s+публикации", text):
            raise Problem("Не подтверждён канал или статус")
        matches = [(raw, start) for raw, start in sources if len(start) >= 30 and start in " ".join(text.split())]
        if len(matches) != 1:
            raise Problem(f"{title} — совпадений начала в исходниках {len(matches)}")
        raw, start = matches[0]
        if urlsplit(src).scheme != "https":
            raise Problem("Не найдена обложка " + title)
        res = ctx.request.get(src, timeout=20000)
        if not res.ok:
            raise Problem("Не скачалась обложка " + title)
        buf = io.BytesIO()
        with Image.open(io.BytesIO(res.body())) as img:
            img.thumbnail((1800, 1800))
            img.convert("RGB").save(buf, "JPEG", quality=94)
            print(title, url, img.size)
        due = datetime.now(MSK) if test else scheduled(text, datetime.now(MSK))
        jobs[url] = (due, title, previews(raw, title, start, url), buf.getvalue())
    if test and {j[1] for j in jobs.values()} != TEST:
        raise Problem("В ожидании не найдены оба тестовых рассказа. Отправка остановлена.")
    if len(jobs) != (2 if test else count):
        raise Problem(f"Распознано {len(jobs)} строк из {count}. Отправка остановлена.")
    return jobs


def error(exc):
    return str(exc) if isinstance(exc, Problem) else type(exc).__name__


def deliver(db, jobs, senders, test):
    db.execute("CREATE TABLE IF NOT EXISTS sent(url,platform,status,PRIMARY KEY(url,platform))")
    for url, (due, title, texts, image) in sorted(jobs.items(), key=lambda j: j[1][0]):
        if not test:
            print(title, "отправка по Москве", due.strftime("%d.%m %H:%M"))
            while (delay := (due - datetime.now(MSK)).total_seconds()) > 0:
                time.sleep(min(delay, 30))
        for platform, send in senders.items():
            key = (url, MAX_KEY if platform == "max" else platform)
            with db:
                if not db.execute("INSERT OR IGNORE INTO sent VALUES(?,?,'сверить вручную')", key).rowcount:
                    status = db.execute("SELECT status FROM sent WHERE url=? AND platform=?", key).fetchone()[0]
                    print(platform, title, "пропуск —", status)
                    continue
            try:
                mid = send(texts[platform], {"name": "cover.jpg", "mimeType": "image/jpeg", "buffer": image})
            except Exception as exc:
                print(platform, title, error(exc), "— проверьте канал перед повтором")
                continue
            with db:
                db.execute("UPDATE sent SET status=? WHERE url=? AND platform=?", ("отправлено " + str(mid), *key))
            print(platform, title, "отправлено", mid)


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    test = sys.argv[1:] == ["test"]
    if not test and sys.argv[1:] != ["plan"]:
        raise Problem("Выберите test или plan")
    print("ТЕСТ СЕЙЧАС" if test else "ПО РАСПИСАНИЮ", "— Свои и чужие")
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(str(HOME / "profiles" / "main"),
            headless=False, timezone_id="Europe/Moscow")
        try:
            jobs = collect(ctx, test)
        finally:
            ctx.close()
        api = pw.request.new_context()
        senders = {}
        for name in ("telegram", "max"):
            try:
                senders[name] = connect(api, name)
                print(name, "права подтверждены")
            except Exception as exc:
                print(name, error(exc))
        if not senders:
            raise Problem("Нет подключённых каналов")
        with sqlite3.connect(DATA / "posts.db") as db:
            deliver(db, jobs, senders, test)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("Остановка:", error(exc))
        sys.exit(1)
