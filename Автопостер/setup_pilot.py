"""Подготовка двух публикаций на ПК владельца. Токены передаются gh только через stdin."""
import base64
import io
import json
import os
import shutil
import webbrowser
import subprocess
import time
from pathlib import Path
from datetime import datetime
from PIL import Image
import poster as p
from cloud_pilot import SLOTS, decode, due

REPO = "Ivan-Galkin/dzen_new"
FLOW = "dzen-pilot.yml"


def encode(hour, texts, photo):
    with Image.open(io.BytesIO(photo)) as cover:
        img = cover.convert("RGB")
        img.thumbnail((640, 360))
        for quality in (94, 86, 75, 60, 45):
            buf = io.BytesIO()
            img.save(buf, "JPEG", quality=quality, optimize=True)
            data = dict(texts, photo=base64.b64encode(buf.getvalue()).decode())
            value = base64.b64encode(json.dumps(data, ensure_ascii=False).encode()).decode()
            if len(value) < 48000:
                decode(hour, value)
                return value
    raise p.Problem("Размер обложки превышает лимит GitHub Secrets")


def cli():
    def find():
        path = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "GitHub CLI" / "gh.exe"
        return shutil.which("gh") or (str(path) if path.exists() else None)
    p.print("Проверяю наличие GitHub CLI.")
    gh = find()
    if not gh and shutil.which("winget"):
        p.print("GitHub CLI не найден. Для установки через winget введите 1 и нажмите Enter.")
        if input("1 — установить, Enter — отмена: ").strip() == "1":
            result = subprocess.run(["winget", "install", "--id", "GitHub.cli", "--exact", "--source", "winget"])
            p.print("Код выхода winget:", result.returncode)
            gh = find()
        else:
            raise p.Problem("Установка GitHub CLI отменена. Для продолжения выберите 1 и при запросе установки снова 1.")
    if not gh:
        webbrowser.open("https://cli.github.com/")
        p.print("Нажмите Download for Windows, установите программу и заново откройте Тест_сейчас.bat.")
        raise p.Problem("Установите GitHub CLI с https://cli.github.com и повторите запуск")
    p.print("GitHub CLI найден. Проверяю вход в GitHub.")
    if subprocess.run([gh, "auth", "status", "--hostname", "github.com"],
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        p.print("Войдите в GitHub как Ivan-Galkin в открывшемся браузере.")
        result = subprocess.run([gh, "auth", "login", "--hostname", "github.com", "--web",
                                 "--git-protocol", "https"])
        if result.returncode:
            raise p.Problem("Вход в GitHub CLI не завершён. Проверьте авторизацию в браузере.")
    return gh


def prepare(jobs):
    p.print("Подготовка двух заданий для GitHub Actions.")
    if datetime.now(p.MSK) >= due(7).replace(hour=6, minute=37):
        raise p.Problem("Время подготовки двух заданий истекло.")
    package = {}
    for hour, (title, url) in SLOTS.items():
        if url not in jobs or jobs[url][1] != title:
            raise p.Problem("Не совпала ссылка или название " + title)
        _, _, texts, photo = jobs[url]
        try:
            package[f"PILOT_{hour:02}"] = encode(hour, texts, photo)
        except ValueError:
            raise p.Problem("Не удалось проверить текст или обложку — " + title) from None
        p.print(f"{hour:02}:00 МСК", title)
    gh = cli()
    api = p.build_opener(p.NoRedirect())
    for name, platform in (("PILOT_TG", "telegram"), ("PILOT_MAX", "max")):
        value, bot = p.secret(api, platform)
        if platform == "max" and bot.get("user_id") != 638333753:
            raise p.Problem("Не совпал ID бота MAX")
        package[name] = value

    def run(*args, data=None):
        step = " ".join(args[:2])
        try:
            result = subprocess.run([gh, *args, "--repo", REPO], input=data, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, timeout=50)
        except subprocess.TimeoutExpired:
            raise p.Problem("GitHub не ответил за 50 секунд — " + step) from None
        if result.returncode:
            reason = result.stderr.lower()
            hint = "Проверьте подключение и вход в GitHub CLI."
            if b"403" in reason or b"permission" in reason:
                hint = "У аккаунта нет нужных прав на Actions или Secrets."
            elif b"404" in reason:
                hint = "Проверьте доступ к репозиторию и наличие workflow."
            elif b"unknown flag" in reason:
                hint = "Обновите GitHub CLI на https://cli.github.com."
            raise p.Problem(f"Ошибка gh {step} (код {result.returncode}). {hint}")
        return result.stdout.decode().strip()

    def runs():
        return json.loads(run("run", "list", "--workflow", FLOW, "--event", "workflow_dispatch",
                              "--limit", "5", "--json", "databaseId,conclusion,url"))

    p.print("Проверяю доступ к GitHub Actions.")
    previous = {r["databaseId"] for r in runs()}
    for key, value in package.items():
        run("secret", "set", key, data=value.encode())
        p.print("Сохранено в Actions Secrets:", key)
    run("workflow", "run", FLOW, "--ref", "master")
    p.print("Проверяю доступ с GitHub. Новых постов сейчас не будет.")
    for _ in range(45):
        time.sleep(5)
        recent = [r for r in runs() if r["databaseId"] not in previous]
        if recent and recent[0]["conclusion"]:
            p.print(recent[0]["url"])
            if recent[0]["conclusion"] == "success":
                p.print("GitHub проверил оба подключения. ПК можно выключить.")
                return
            raise p.Problem("GitHub не подтвердил готовность. Пришлите ссылку на запуск.")
    raise p.Problem("Проверка ещё не завершена. Посмотрите вкладку Actions → Dzen pilot.")
