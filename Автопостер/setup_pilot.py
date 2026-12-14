"""Разовый тест с таймерами GitHub. Секреты уже загружены."""
import base64
import io
import json
import os
import shutil
import webbrowser
import subprocess
import time
from pathlib import Path
from datetime import datetime, timedelta
from PIL import Image
import poster as p
from cloud_pilot import SLOTS, decode, targets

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


def arm(tomorrow):
    gh = cli()
    def api(path, *args):
        result = subprocess.run([gh, "api", "repos/" + REPO + "/" + path, *args],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=45)
        if result.returncode:
            raise p.Problem("GitHub отклонил запрос " + path + ". Проверьте права на Actions и Environments.")
        return json.loads(result.stdout) if result.stdout.strip() else {}

    def runs():
        return api("actions/workflows/" + FLOW + "/runs?event=workflow_dispatch&per_page=30")["workflow_runs"]

    for r in runs():
        if r["display_title"].startswith("Dzen pilot ") and r["display_title"] != "Dzen pilot check":
            if r["status"] == "completed" and r["conclusion"] != "success":
                jobs = api("actions/runs/" + str(r["id"]) + "/jobs")["jobs"]
                if any(j["name"].startswith("send") and j["conclusion"] != "skipped" and j.get("steps") for j in jobs):
                    raise p.Problem("Возможна частичная отправка. Проверьте журнал " + r["html_url"])
            if r["status"] != "completed" or r["conclusion"] == "success":
                raise p.Problem("Уже есть активный или успешный тест. " + r["html_url"])
    now = datetime.now(p.MSK)
    if tomorrow:
        start = (now + timedelta(days=1)).replace(hour=7, minute=0, second=0, microsecond=0)
        delta = 10800
    else:
        start = now + timedelta(minutes=5)
        delta = 300
    batch = f"{int(start.timestamp())}-{int(start.timestamp())+delta}"
    expected = {}
    for hour, stamp in targets(batch).items():
        name = f"dzen-pilot-{batch}-{hour:02}"
        minutes = max(1, int((stamp-now.timestamp()+1)//60))
        result = api("environments/"+name, "-X", "PUT", "-F", f"wait_timer={minutes}")
        if not any(rule.get("wait_timer") == minutes for rule in result.get("protection_rules", [])):
            raise p.Problem("GitHub не подтвердил таймер. Отправка не запущена.")
        expected[name] = minutes
        p.print(SLOTS[hour][0], datetime.fromtimestamp(stamp, p.MSK).strftime("%d.%m %H:%M МСК"))
    p.print("Запускаю проверку ботов и оба таймера.")
    api("actions/workflows/"+FLOW+"/dispatches", "-f", "ref=master", "-f", "inputs[batch]="+batch)
    link = "https://github.com/"+REPO+"/actions"
    run_id = None
    for _ in range(45):
        time.sleep(4)
        if not run_id:
            run = next((r for r in runs() if r["display_title"] == "Dzen pilot "+batch), None)
            if not run:
                continue
            run_id = run["id"]
            link = run["html_url"]
            p.print(link)
        base = f"actions/runs/{run_id}"
        if api(base)["status"] == "completed":
            raise p.Problem("Проверка завершилась до подтверждения таймеров. " + link)
        pending = api(base+"/pending_deployments")
        confirmed = {d["environment"]["name"]:d["wait_timer"] for d in pending if d.get("wait_timer_started_at")}
        if confirmed == expected:
            p.print("GitHub подтвердил оба таймера. Можно выключить ПК.")
            return
    raise p.Problem("Нет подтверждения таймеров. Не повторяйте запуск, проверьте " + link)
