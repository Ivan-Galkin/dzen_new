"""Windows. Первая пара каналов — Свои и чужие."""
import io
from html import escape
import builtins
import subprocess
import json
import ssl
import socket
import uuid
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
import os
import re
import sys
import time
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit


from preview import CHANNEL, previews, parse, story_body

ROOT = Path(__file__).resolve().parent.parent
HOME = Path(os.getenv("LOCALAPPDATA", ".")) / "DzenDraftLoader"
DATA = HOME / "poster"
MSK = timezone(timedelta(hours=3))
TEST = {"Свёкор с одним мешком", "Телеграмма на развод"}
MAX_KEY = "max-" + urlsplit(CHANNEL["max"]).path.strip("/")
MAX = "https://platform-api2.max.ru"
MONTHS = "янв фев мар апр май июн июл авг сен окт ноя дек".split()


REPORT = None


def print(*args):
    if REPORT is not None:
        builtins.print(*args, file=REPORT, flush=True)
    builtins.print(*args, flush=True)


def history(db):
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='sent'").fetchone():
        for url, status in db.execute("SELECT url,status FROM sent WHERE platform=? ORDER BY rowid DESC LIMIT 6", (MAX_KEY,)):
            print("Журнал MAX —", url, status)


class Problem(Exception):
    pass


class BeforePost(Problem):
    pass


class Rejected(Problem):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def request(api, url, *, method="GET", params=None, headers=None, data=None, multipart=None):
    host = urlsplit(url).hostname
    headers = dict(headers or {})
    if params:
        url += "?" + urlencode(params)
    body = None
    if multipart:
        boundary = uuid.uuid4().hex
        parts = []
        for key, value in multipart.items():
            prefix = f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"'
            if isinstance(value, dict):
                prefix += '; filename="cover.jpg"\r\nContent-Type: image/jpeg'
                content = value["buffer"]
            else:
                content = value.encode()
            parts.extend([(prefix + "\r\n\r\n").encode(), content, b"\r\n"])
        body = b"".join(parts) + f"--{boundary}--\r\n".encode()
        headers["Content-Type"] = "multipart/form-data; boundary=" + boundary
    elif data is not None:
        body = json.dumps(data, ensure_ascii=False).encode()
        headers["Content-Type"] = "application/json"
    try:
        # Only repeat reads. Never resend a post after an ambiguous response.
        for attempt in range(3):
            try:
                with api.open(Request(url, body, headers, method=method), timeout=35) as response:
                    return json.load(response)
            except Exception as exc:
                cause = getattr(exc, "reason", exc)
                if (method != "GET" or attempt == 2 or
                        not isinstance(cause, (ssl.SSLEOFError, ConnectionError, TimeoutError))):
                    raise
                print(host, "— обрыв соединения, повтор проверки", attempt+1)
                time.sleep(2 ** attempt)
    except HTTPError as exc:
        code = ""
        if host == "platform-api2.max.ru":
            try:
                candidate = json.loads(exc.read(8192)).get("code", "")
                if re.fullmatch(r"[a-z][a-z._]{1,55}", candidate):
                    code = " — " + candidate
            except Exception:
                pass
        raise Rejected(f"HTTP {exc.code} от {host}{code}") from None
    except Exception as exc:
        cause = getattr(exc, "reason", exc)
        if isinstance(cause, ssl.SSLCertVerificationError):
            reason = f"Windows не подтвердила сертификат TLS (код {getattr(cause, 'verify_code', '?')})"
        elif isinstance(cause, socket.gaierror):
            reason = "DNS не нашёл адрес сервера"
        elif isinstance(cause, TimeoutError):
            reason = "сервер не ответил за 35 секунд"
        elif isinstance(cause, json.JSONDecodeError):
            reason = "сервер вернул некорректный JSON"
        else:
            reason = f"{type(cause).__name__}, код {getattr(cause, 'errno', None)}"
        raise Problem(f"{host} — {reason}") from None


def normalize_token(raw):
    # Убираем невидимые символы оформления при копировании из мессенджера.
    raw = re.sub(r"[\u200b-\u200f\u202a-\u202e\u2060\u2066-\u2069\ufeff]", "", raw)
    return raw.strip().strip("\u0060\"'«»").strip()


def token_error(value, telegram):
    if not value:
        return "Поле пустое"
    if "\x16" in value:
        return "Вместо текста получен Ctrl+V. Используйте кнопку «Вставить»."
    if any(c.isspace() for c in value):
        return "Внутри есть пробелы или переносы строк. Скопируйте только ключ."
    if not value.isascii() or not value.isprintable():
        return "Есть посторонние символы. Проверьте текст кнопкой «Показать»."
    if telegram and not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", value):
        return "Нужны цифры, двоеточие и ключ из @BotFather."
    if not telegram and value.startswith(("http:", "https:", "@")):
        return "Скопируйте токен бота MAX, проверьте содержимое буфера."
    return ""


def prompt_token(telegram):
    label = "Telegram из @BotFather" if telegram else "MAX для dzen_avtoposter"
    print("Введите токен " + label + " в отдельном окне.")
    try:
        import tkinter as tk
        from tkinter import ttk
        window = tk.Tk()
    except (ImportError, RuntimeError, OSError):
        return clipboard_token(label, telegram)
    except Exception as exc:
        if type(exc).__name__ == "TclError":
            return clipboard_token(label, telegram)
        raise
    window.title("Автопостер — " + label)
    window.attributes("-topmost", True)
    box = ttk.Frame(window, padding=18)
    box.pack(fill="both", expand=True)
    ttk.Label(box, text="Токен " + label, font=("Segoe UI", 13)).pack(anchor="w")
    ttk.Label(box, text="Скопируйте ключ и нажмите «Вставить». В отчёт ключ не попадёт.").pack(anchor="w", pady=6)
    raw = tk.StringVar(window)
    field = ttk.Entry(box, textvariable=raw, show="*", width=82)
    field.pack(fill="x", pady=5)
    status = ttk.Label(box)
    status.pack(anchor="w", pady=6)
    buttons = ttk.Frame(box)
    buttons.pack(fill="x")
    result = []

    def update(*args):
        value = normalize_token(raw.get())
        reason = token_error(value, telegram)
        status.configure(text=f"Знаков: {len(value)}. " + (reason or "Можно проверить токен."),
                         foreground="#a02b20" if reason else "#006638")
        ok.configure(state="disabled" if reason else "normal")

    def paste(event=None):
        try:
            raw.set(normalize_token(window.clipboard_get()))
            field.xview_moveto(0)
        except tk.TclError:
            raw.set("")
            status.configure(text="Буфер обмена недоступен. Скопируйте ключ ещё раз.")
        return "break"

    def accept(event=None):
        value = normalize_token(raw.get())
        if not token_error(value, telegram):
            result.append(value)
            window.destroy()

    def toggle():
        hidden = bool(field.cget("show"))
        field.configure(show="" if hidden else "*")
        reveal.configure(text="Скрыть" if hidden else "Показать")

    ttk.Button(buttons, text="Вставить", command=paste).pack(side="left")
    reveal = ttk.Button(buttons, text="Показать", command=toggle)
    reveal.pack(side="left", padx=6)
    ok = ttk.Button(buttons, text="Проверить", command=accept)
    ok.pack(side="right")
    ttk.Button(buttons, text="Пропустить", command=window.destroy).pack(side="right", padx=6)
    raw.trace_add("write", update)
    field.bind("<<Paste>>", paste)
    window.bind("<Return>", accept)
    window.bind("<Escape>", lambda event: window.destroy())
    update()
    field.focus_set()
    window.mainloop()
    return result[0] if result else ""


def clipboard_token(label, telegram):
    import win32clipboard as cb
    print("Окно недоступно. Скопируйте токен " + label + ". В консоль вставлять не нужно.")
    while input("Enter — взять из буфера обмена, 0 — пропустить: ").strip() != "0":
        try:
            cb.OpenClipboard()
            try:
                value = normalize_token(cb.GetClipboardData(cb.CF_UNICODETEXT))
            finally:
                cb.CloseClipboard()
        except Exception:
            print("Скопируйте текст ещё раз.")
            continue
        reason = token_error(value, telegram)
        print(f"Знаков: {len(value)}.", reason)
        if not reason and input("1 — проверить, Enter — повторить: ").strip() == "1":
            return value
    return ""


def secret(api, platform):
    import win32crypt
    telegram = platform == "telegram"
    name = "telegram" if telegram else MAX_KEY
    path = DATA / (name + ".bin")
    value = ""
    if path.exists():
        try:
            value = win32crypt.CryptUnprotectData(path.read_bytes(), None, None, None, 1)[1].decode()
        except Exception:
            print("Не удалось прочитать сохранённый токен.")
    value = normalize_token(value)
    if value and token_error(value, telegram):
        print(platform, "— старый ключ не подходит, введите заново.")
        value = ""
    for _ in range(3):
        saved = bool(value)
        if not saved:
            value = prompt_token(telegram)
            if not value:
                raise Problem("Пропущено по запросу")
        try:
            if telegram:
                bot = request(api, "https://api.telegram.org/bot" + value + "/getMe")["result"]
            else:
                bot = request(api, MAX + "/me", headers={"Authorization": value})
        except Rejected as exc:
            if not str(exc).startswith(("HTTP 401 ", "HTTP 404 ") if telegram else ("HTTP 401 ",)):
                raise
            print("Бот не принял токен. Введите заново.")
            value = ""
            continue
        if not saved:
            path.write_bytes(win32crypt.CryptProtectData(value.encode(), name, None, None, None, 1))
        print(platform, "токен проверен")
        return value, bot
    raise Problem("Не удалось проверить токен. Запустите заново.")


def max_id(raw):
    match = re.fullmatch(r"(?:https://web[.]max[.]ru/)?(-[1-9][0-9]{0,18})/?(?:[?#].*)?", raw.strip())
    if not match:
        raise Problem("MAX — нужен адрес открытого канала из web.max.ru с числом после минуса.")
    return int(match[1])


def max_caption(text):
    title, sep, rest = text.partition("\n\n")
    head = "<b>" + escape(title, quote=False) + "</b>" + sep
    result = head + escape(rest, quote=False)
    if len(result.encode("utf-16-le")) <= 4000 * 2:
        return result
    # При большом числе HTML-символов сокращаем только отрывок.
    excerpt, divider, footer = rest.rpartition("\n\n")
    tail = "…" + divider + escape(footer, quote=False)
    budget = 4000 * 2 - len((head + tail).encode("utf-16-le"))
    if budget < 2 or not divider:
        raise BeforePost("Слишком длинный заголовок или ссылка MAX")
    parts = []
    for char in excerpt:
        piece = escape(char, quote=False)
        budget -= len(piece.encode("utf-16-le"))
        if budget < 0:
            break
        parts.append(piece)
    return head + "".join(parts) + tail


def connect(api, platform, *, test=False, credentials=None, destination=None):
    token, bot = credentials or secret(api, platform)
    if platform == "telegram":
        def tg(endpoint, **kw):
            return request(api, "https://api.telegram.org/bot" + token + "/" + endpoint, **kw)["result"]
        target = destination or CHANNEL["telegram"]
        chat = tg("getChat", params={"chat_id": target})
        if chat["type"] != "channel" or target.lower() not in (str(chat["id"]), "@" + (chat.get("username") or "").lower()):
            raise Problem("Канал Telegram не совпал")
        cid = str(chat["id"])
        member = tg("getChatMember", params={"chat_id": cid, "user_id": str(bot["id"])})
        if not member.get("can_post_messages"):
            raise Problem("Нет права публикации Telegram")
        def send(text, photo):
            return tg("sendPhoto", method="POST", multipart={
                "chat_id": cid, "caption": text, "photo": photo,
                "caption_entities": json.dumps([{"type": "bold", "offset": 0,
                    "length": len(text.partition("\n\n")[0].encode("utf-16-le")) // 2}])})["message_id"]
        return send

    headers = {"Authorization": token}
    def mx(route, **kw):
        return request(api, MAX + route, headers=headers, **kw)
    if destination is not None:
        cid = int(destination)
        chat = mx(f"/chats/{cid}")
        if chat.get("type") != "channel" or chat.get("chat_id") != cid:
            raise Problem("Не совпадает ID канала MAX")
        status = chat.get("status")
    else:
        path = DATA / (MAX_KEY + "-id.txt")
        print("MAX —", CHANNEL["max"])
        print("Бот MAX:", bot.get("name") or bot.get("username") or bot.get("user_id", ""))
        print("MAX — ID бота", bot.get("user_id"), "ник", bot.get("username") or "не указан")
        status = None
        expected = CHANNEL["max"].rstrip("/")

        def matches(candidate):
            nonlocal status
            chat = mx(f"/chats/{candidate}")
            if chat.get("type") != "channel" or int(chat.get("chat_id", candidate)) != candidate:
                return False
            link = (chat.get("link") or "").split("?")[0].rstrip("/")
            if link != expected:
                print("MAX — у канала", chat.get("title", ""), "другая или отсутствующая публичная ссылка.")
                return False
            status = chat.get("status")
            return True

        cid = None
        if path.exists():
            saved = int(path.read_text())
            try:
                if matches(saved):
                    cid = saved
            except Rejected as exc:
                if not str(exc).startswith(("HTTP 403 ", "HTTP 404 ")):
                    raise
        if cid is None:
            try:
                response = mx("/updates", params={"timeout": 1, "types": "bot_added"})
                for event in reversed(response.get("updates") or []):
                    if event.get("update_type") != "bot_added" or not event.get("chat_id"):
                        continue
                    candidate = int(event["chat_id"])
                    try:
                        if matches(candidate):
                            cid = candidate
                            break
                    except Rejected:
                        continue
            except Problem as exc:
                print("MAX — события недоступны:", exc)
        if cid is None:
            print("Повторно добавлять бота не нужно. Откройте https://web.max.ru в браузере.")
            print("Выберите канал «Дзен - Свои и чужие» и скопируйте адрес из строки браузера.")
            raw = input("Адрес https://web.max.ru/-... или числовой ID с минусом (Enter — пропустить): ")
            cid = max_id(raw)
            try:
                if not matches(cid):
                    raise Problem("MAX — канал не совпал с " + expected + ". Отправка отменена.")
            except Rejected as exc:
                raise Problem(f"{exc}. Проверьте номер канала и права указанного выше бота.") from None
        path.write_text(str(cid))
    print("Канал MAX подтверждён:", cid)
    print("MAX — статус участия бота:", status or "не указан")
    if status in ("removed", "left", "closed"):
        raise Problem("Бот не активен в этом канале. Сверьте его ник в списке администраторов.")
    denied = False
    try:
        me = mx(f"/chats/{cid}/members/me")
    except Rejected as exc:
        print("MAX — проверка членства /members/me:", exc)
        if not (test and status == "active" and str(exc).startswith("HTTP 403 ") and
                str(exc).endswith("chat.denied")):
            raise
        print("MAX — участник активен. Проверим право публикации при тестовой отправке.")
    else:
        if me.get("user_id") is not None and me["user_id"] != bot.get("user_id"):
            raise Problem("MAX — ID участника и бота различаются")
        if not {"write", "post_edit_delete_message"}.intersection(me.get("permissions") or []):
            raise Problem("Выдайте боту MAX право писать посты и запустите ещё раз")
        print("MAX — право публикации подтверждено")

    def send(text, photo):
        nonlocal denied
        if denied:
            raise BeforePost("MAX уже отказал в публикации. Повторный запрос отменён.")
        print("MAX — загрузка обложки")
        try:
            url = mx("/uploads?type=image", method="POST")["url"]
            parsed = urlsplit(url)
            if parsed.scheme != "https" or not (parsed.hostname or "").endswith((".max.ru", ".oneme.ru")):
                raise Problem("Неизвестный адрес загрузки обложки")
            photos = request(api, url, headers=headers, method="POST", multipart={"data": photo})["photos"]
            image = next(iter(photos.values()))["token"]
        except Exception as exc:
            raise BeforePost("Ошибка обложки — " + error(exc)) from None
        print("MAX — обложка загружена, отправляю пост")
        time.sleep(3)
        route = f"/messages?chat_id={cid}"
        attachments = [{"type": "image", "payload": {"token": image}}]
        try:
            result = mx(route, method="POST", data={
                "text": max_caption(text), "format": "html", "attachments": attachments})
        except Rejected as exc:
            if str(exc).startswith("HTTP 403 "):
                denied = True
                print("MAX — отказ именно при отправке поста /messages. Проверьте право писать посты.")
            if (str(exc) != "HTTP 400 от platform-api2.max.ru — proto.payload"
                    or len(text.encode("utf-16-le")) > 8000):
                raise
            print("MAX отклонил разметку. Одна попытка без выделения заголовка.")
            result = mx(route, method="POST", data={"text": text, "attachments": attachments})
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
      if(src) {
        const variants = (x.srcset || "").split(",").map(v=>v.trim().split(/\s+/)[0]).filter(Boolean);
        pics.push([src, ...variants]);
      }
    }
    if(pics.length) return [text,pics[0]];
  }
}"""


def scheduled(text, now):
    relative = re.search(r"(?i)\b(сегодня|завтра)\s*,?\s*(\d{1,2}):(\d{2})", text)
    if relative:
        date = now + timedelta(days=int(relative[1].lower() == "завтра"))
        return date.replace(hour=int(relative[2]), minute=int(relative[3]), second=0, microsecond=0)
    match = re.search(r"(\d{1,2})\s+([а-яё]{3})[а-яё.]*\s+(\d{1,2}):(\d{2})", text.lower())
    if not match:
        raise Problem("Не найдена дата выхода")
    d, m, h, minute = match.groups()
    month = MONTHS.index(m) + 1
    year = now.year + int(now.month == 12 and month == 1)
    return datetime(year, month, int(d), int(h), int(minute), tzinfo=MSK)


def words(value):
    return " ".join(re.findall(r"[a-zа-я0-9]+", value.casefold().replace("ё","е")))


def find_source(sources, text, title):
    snippet = words(text.partition("\n")[2])
    matches = [(raw, start) for raw, start in sources
               if len(words(start)) >= 30 and words(start) in snippet]
    if len(matches) != 1:
        raise Problem(f"{title} — совпадений начала в исходниках {len(matches)}")
    return matches[0]


def cover(ctx, variants):
    from PIL import Image
    src, *others = variants
    root = urlsplit(src)
    if root.scheme != "https" or not root.hostname:
        raise Problem("Не найдена обложка")
    candidates = []
    if (root.hostname.endswith((".yandex.net", ".dzeninfra.ru", ".dzen.ru"))
            and re.fullmatch(r"/get-[^/]+/[^/]+/[^/]+/[^/]+", root.path)):
        candidates.append(root._replace(path=root.path.rsplit("/",1)[0]+"/orig").geturl())
    candidates.extend(reversed(others[:5]))
    candidates.append(src)
    best = None
    for url in dict.fromkeys(candidates):
        if urlsplit(url).scheme != "https" or urlsplit(url).netloc != root.netloc:
            continue
        try:
            res = ctx.request.get(url, timeout=15000 if url==src else 5000)
            if not res.ok:
                continue
            with Image.open(io.BytesIO(res.body())) as img:
                if img.width*img.height > 50000000 or min(img.size)<60:
                    continue
                if best is None or img.width > best.width:
                    img.thumbnail((1600,1600), Image.Resampling.LANCZOS)
                    best = img.convert("RGB")
            if best.width >= 1280:
                break
        except Exception:
            continue
    if best is None:
        raise Problem("Не скачалась обложка")
    if best.width < 640:
        print("Доступна только миниатюра", best.size)
    buf = io.BytesIO()
    best.save(buf, "JPEG", quality=95)
    return buf.getvalue(), best.size


def read_sources(folder):
    sources = []
    for path in (ROOT / folder).glob("*.md"):
        if not re.fullmatch(r"(?:Рассказ|Рецепт|Кухни)-\d+(?:-\d+)?(?:_ГОТОВО-К-ВСТАВКЕ)?\.md", path.name):
            continue
        raw = path.read_text(encoding="utf-8-sig")
        try:
            body = story_body(raw)
        except ValueError:
            continue
        sources.append((raw, " ".join(body.split())[:55]))
    return sources


def collect(ctx, test, channel=None, skipped=None):
    from PIL import Image
    page = ctx.new_page()
    name, folder, slug = channel or ("Свои и чужие", "Рассказы", "svoi_i_chuzhie")
    base = f"https://dzen.ru/profile/editor/{slug}/publications?state=pending"
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    page.get_by_text(re.compile("^" + re.escape(name) + r"(?:\.|\s*[|]\s*.+)?$", re.I)).filter(visible=True).first.wait_for(timeout=30000)
    page.wait_for_function(r"() => /Ожидают публикации\s*\d+/.test(document.body.innerText)", timeout=30000)
    count = int(re.search(r"Ожидают публикации\s*(\d+)", page.inner_text("body"))[1])
    if channel and not count:
        print("Нет ожидающих публикаций")
        return {}
    if not count:
        raise Problem("В Студии нет ожидающих публикаций")
    page.wait_for_timeout(1500)
    links = page.locator('a[href*="/a/"]')
    links.first.wait_for(state="attached", timeout=15000)
    if channel:
        for _ in range(min(count, 30)):
            if len(set(links.evaluate_all("xs => xs.map(a => a.href.split('?')[0])"))) >= count:
                break
            links.last.scroll_into_view_if_needed()
            page.wait_for_timeout(500)
    sources = read_sources(folder)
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
        try:
            raw, start = find_source(sources, text, title)
            due = datetime.now(MSK) if test else scheduled(text, datetime.now(MSK))
            captions = previews(raw, title, start, url)
            photo, size = cover(ctx, src)
            jobs[url] = (due, title, captions, photo)
            print(title, url, size)
        except (Problem, ValueError) as exc:
            if test or not channel:
                raise
            print("Пропуск статьи", title, error(exc))
    if test and {j[1] for j in jobs.values()} != TEST:
        raise Problem("В ожидании не найдены оба тестовых рассказа. Отправка остановлена.")
    if len(jobs) != (2 if test else count):
        if channel and not test and len(jobs) < count:
            if skipped is not None:
                skipped.append(f"{name} — пропущено {count-len(jobs)}")
            print(f"Подготовлено {len(jobs)} из {count}, проверьте пропуски выше")
            return jobs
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
            except BeforePost as exc:
                with db:
                    db.execute("DELETE FROM sent WHERE url=? AND platform=?", key)
                print(platform, title, exc, "— пост не отправлялся")
                continue
            except Rejected as exc:
                if str(exc).startswith(("HTTP 400 ", "HTTP 401 ", "HTTP 403 ", "HTTP 404 ", "HTTP 429 ")):
                    with db:
                        db.execute("DELETE FROM sent WHERE url=? AND platform=?", key)
                    print(platform, title, exc, "— запрос отклонён, можно повторить запуск")
                else:
                    print(platform, title, exc, "— проверьте канал")
                continue
            except Exception as exc:
                print(platform, title, error(exc), "— проверьте канал перед повтором")
                continue
            with db:
                db.execute("UPDATE sent SET status=? WHERE url=? AND platform=?", ("отправлено " + str(mid), *key))
            print(platform, title, "отправлено", mid)


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    test = sys.argv[1:] == ["test"]
    if sys.argv[1:] == ["configure"]:
        from series import configure, resolve
        (DATA / "edit-channels").touch()
        (DATA / "rebind").touch()
        resolve(configure())
        return
    if not test and sys.argv[1:] != ["plan"]:
        raise Problem("Выберите test или plan")
    print("Автопостер 23.12.1")
    if not test:
        from series import prepare
        prepare()
        return
    if test:
        print("1 — новый тест GitHub через 5 и 10 минут (два старых анонса в Telegram и MAX)")
        print("2 — немедленный локальный тест")
        print("3 — тест тех же двух анонсов завтра в 07:00 и 10:00 МСК")
        choice = input("Выберите 1, 2 или 3. Enter — отмена: ").strip()
        if choice in ("1", "3"):
            from setup_pilot import arm
            arm(choice == "3")
            return
        if choice != "2":
            raise Problem("Запуск отменён")
    print("ТЕСТ СЕЙЧАС" if test else "ПО РАСПИСАНИЮ", "— Свои и чужие")
    with sqlite3.connect(DATA / "posts.db") as db:
        history(db)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(str(HOME / "profiles" / "main"),
            headless=False, timezone_id="Europe/Moscow")
        try:
            jobs = collect(ctx, test)
        finally:
            ctx.close()
    # Системные сертификаты Windows. Заголовки и токены не пересылаем при редиректе.
    api = build_opener(NoRedirect())
    senders = {}
    with sqlite3.connect(DATA / "posts.db") as db:
        for name in ("telegram", "max"):
            try:
                senders[name] = connect(api, name, test=test)
                print(name, "подключение выполнено")
            except Exception as exc:
                print(name, error(exc))
                continue
            if test:
                deliver(db, jobs, {name: senders[name]}, True)
        if not senders:
            raise Problem("Нет подключённых каналов")
        if not test:
            deliver(db, jobs, senders, False)


def run():
    global REPORT
    DATA.mkdir(parents=True, exist_ok=True)
    path = DATA / "last-run.txt"
    with path.open("w", encoding="utf-8-sig") as report:
        REPORT = report
        try:
            print("Запуск по Москве", datetime.now(MSK).strftime("%d.%m.%Y %H:%M:%S"))
            print("Отчёт", path)
            main()
            print("Проверка завершена. Результаты отправки указаны выше.")
            return 0
        except Exception as exc:
            print("Остановка:", error(exc))
            return 1
        finally:
            REPORT = None


if __name__ == "__main__":
    # setup_pilot and cloud_pilot must share this report stream and exception class.
    sys.modules["poster"] = sys.modules[__name__]
    try:
        sys.exit(run())
    finally:
        if os.name == "nt" and sys.argv[1:] in (["test"], ["plan"], ["configure"]):
            try:
                subprocess.Popen(["notepad.exe", str(DATA / "last-run.txt")])
            except OSError:
                print("Откройте отчёт вручную", DATA / "last-run.txt")
