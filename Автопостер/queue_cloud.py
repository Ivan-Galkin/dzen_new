"""One verified Dzen article per timed environment. No Windows dependencies."""
import base64
import hashlib
import json
import os
import re
import sys
import time
from urllib.request import build_opener
import poster as p
from cloud_pilot import max_api

CHANNELS = {
    "svoi": ("Свои и чужие", "Рассказы", "svoi_i_chuzhie"),
    "kuhnya": ("Общая кухня", "Общая кухня", "soviet_kitchen"),
    "mamenka": ("Маменька велела", "Маменька велела", "mamenka_stories"),
    "barskaya": ("Барская воля", "Барская воля", "barskaya_volya"),
    "lazurnaya": ("Анастасия Лазурная", "Анастасия Лазурная", "lazurnaya"),
    "aigul": ("Тётя Айгуль", "Тётя Айгуль", "aigul_stories"),
    "zzi": ("ЖЖИ", "ЖЖИ", "zzi_stories"),
}


def key(channel, url):
    return "dz-" + hashlib.sha256((channel + "|" + url).encode()).hexdigest()[:24]


def unpack(value, env):
    job = json.loads(base64.b64decode(value, validate=True))
    if job["channel"] not in CHANNELS or key(job["channel"], job["url"]) != env:
        raise p.Problem("Не совпадает задание")
    if not re.fullmatch(r"https://dzen\.ru/a/[\w-]+", job["url"]) or not job["to"]:
        raise p.Problem("Нет ссылки или назначения")
    for service, target in job["to"].items():
        if service not in ("telegram","max") or not re.fullmatch(r"-[0-9]+", target):
            raise p.Problem("Неверный адрес")
        text = job[service]
        if not text.endswith(job["url"]) or len(text.encode("utf-16-le")) > (2048 if service=="telegram" else 8000):
            raise p.Problem("Не прошла проверка подписи")
    photo = base64.b64decode(job["photo"], validate=True)
    if not photo.startswith(b"\xff\xd8") or not photo.endswith(b"\xff\xd9"):
        raise p.Problem("Ошибка обложки")
    return job, {"buffer": photo}


def read_payload():
    first = os.environ["ARTICLE"]
    if not first.startswith("v2:"):
        return first + "".join(os.getenv(f"ARTICLE_{i}", "") for i in range(1,8))
    _, count, checksum, start = first.split(":", 3)
    if count not in "12345678" or len(count) != 1:
        raise p.Problem("Некорректное число частей задания")
    data = start + "".join(os.getenv(f"ARTICLE_{i}", "") for i in range(1,int(count)))
    if hashlib.sha256(data.encode()).hexdigest() != checksum:
        raise p.Problem("Не все части задания загружены верно")
    return data


def deliver():
    if os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch" or os.getenv("GITHUB_RUN_ATTEMPT") != "1":
        raise p.Problem("Повторная отправка отключена")
    payload = read_payload()
    job, photo = unpack(payload, os.environ["QUEUE_KEY"])
    delay = job["at"] - time.time()
    if delay > 100 or delay < -3600:
        raise p.Problem("Вне времени отправки")
    time.sleep(max(0, delay))
    failed = False
    for service, target in job["to"].items():
        try:
            if service == "telegram":
                api = build_opener(p.NoRedirect())
                token = os.environ["PILOT_TG"]
                bot = p.request(api, "https://api.telegram.org/bot" + token + "/getMe")["result"]
            else:
                api = max_api()
                token = os.environ["PILOT_MAX"]
                bot = p.request(api, p.MAX + "/me", headers={"Authorization": token})
            if bot["user_id" if service=="max" else "id"] != job["bots"][service]:
                raise p.Problem("Заменён бот")
            send = p.connect(api, service, credentials=(token,bot), destination=target)
            print(service, job["channel"], "отправлено", send(job[service], photo))
        except Exception as exc:
            failed = True
            print(service, p.error(exc))
    return int(failed)


if __name__ == "__main__":
    try:
        sys.exit(deliver())
    except Exception as exc:
        print(p.error(exc))
        sys.exit(1)
