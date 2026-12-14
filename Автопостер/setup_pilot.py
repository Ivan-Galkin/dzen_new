"""Подготовка двух публикаций на ПК владельца. Токены передаются gh только через stdin."""
import base64
import io
import json
import os
import shutil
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
    gh = find()
    if not gh and shutil.which("winget"):
        if input("Установить GitHub CLI через winget? 1 — да, Enter — отмена: ").strip() == "1":
            subprocess.run(["winget", "install", "--id", "GitHub.cli", "--exact", "--source", "winget"], check=True)
            gh = find()
    if not gh:
        raise p.Problem("Установите GitHub CLI с https://cli.github.com и повторите запуск")
    if subprocess.run([gh, "auth", "status", "--hostname", "github.com"],
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        p.print("Войдите в GitHub как Ivan-Galkin в открывшемся браузере.")
        subprocess.run([gh, "auth", "login", "--hostname", "github.com", "--web",
                        "--git-protocol", "https", "--skip-ssh-key"], check=True)
    return gh


def prepare(jobs):
    if datetime.now(p.MSK) >= due(7).replace(hour=6, minute=37):
        raise p.Problem("Время подготовки двух заданий истекло.")
    package = {}
    for hour, (title, url) in SLOTS.items():
        if url not in jobs or jobs[url][1] != title:
            raise p.Problem("Не совпала ссылка или название " + title)
        _, _, texts, photo = jobs[url]
        package[f"PILOT_{hour:02}"] = encode(hour, texts, photo)
        p.print(f"{hour:02}:00 МСК", title)
    gh = cli()
    api = p.build_opener(p.NoRedirect())
    for name, platform in (("PILOT_TG", "telegram"), ("PILOT_MAX", "max")):
        value, bot = p.secret(api, platform)
        if platform == "max" and bot.get("user_id") != 638333753:
            raise p.Problem("Не совпал ID бота MAX")
        package[name] = value

    def run(*args, data=None):
        return subprocess.run([gh, *args, "--repo", REPO], input=data, stdout=subprocess.PIPE,
                              check=True, timeout=50).stdout.decode().strip()

    def runs():
        return json.loads(run("run", "list", "--workflow", FLOW, "--event", "workflow_dispatch",
                              "--limit", "5", "--json", "databaseId,conclusion,url"))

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
