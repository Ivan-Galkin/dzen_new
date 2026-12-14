"""One dated pilot. Manual workflow runs only check credentials, rights and payloads."""
import base64
import json
import os
import sys
import ssl
import hashlib
from pathlib import Path
from urllib.request import HTTPSHandler
import time
from datetime import datetime, timedelta
from urllib.request import build_opener
import poster as p

SLOTS = {
    7: ("Свёкор с одним мешком", "https://dzen.ru/a/ax70F5y1gzK_26de"),
    10: ("Телеграмма на развод", "https://dzen.ru/a/ax70KIWKxS2UpTKP"),
}
CID = -82368512037438
CRONS = {"37 3 14 12 *": 7, "37 6 14 12 *": 10}


def due(hour):
    return datetime(2026, 12, 14, hour, tzinfo=p.MSK)


def decode(hour, value):
    title, link = SLOTS[hour]
    obj = json.loads(base64.b64decode(value, validate=True))
    for platform, limit in (("telegram", 1024), ("max", 4000)):
        text = obj[platform]
        if not (text.startswith(title + "\n\n") and text.endswith(link)
                and len(text.encode("utf-16-le")) <= limit * 2):
            raise ValueError("Invalid post")
    photo = base64.b64decode(obj["photo"], validate=True)
    if not photo.startswith(b"\xff\xd8") or not photo.endswith(b"\xff\xd9"):
        raise ValueError("Invalid cover")
    return obj, {"buffer": photo}


def max_api():
    # Russian Trusted Root and Sub CA, https://www.gosuslugi.ru/crt
    certs = Path(__file__).with_name("max-ca.pem").read_text(encoding="ascii")
    fingerprints = [
        "d26d2d0231b7c39f92cc738512ba54103519e4405d68b5bd703e9788ca8ecf31",
        "bbbde2103e790b999ec62bd03cf625a5a2e7c316e10afe6a490eedead8b3fd9b",
    ]
    end = "-----END CERTIFICATE-----"
    parts = [part.strip()+end for part in certs.split(end) if part.strip()]
    if [hashlib.sha256(ssl.PEM_cert_to_DER_cert(x)).hexdigest() for x in parts] != fingerprints:
        raise p.Problem("Неверный отпечаток сертификата MAX")
    context = ssl.create_default_context()
    context.load_verify_locations(cadata=certs)
    return build_opener(p.NoRedirect(), HTTPSHandler(context=context))


def sender(api, platform):
    if platform == "max":
        api = max_api()
        token = os.environ["PILOT_MAX"]
        bot = p.request(api, p.MAX + "/me", headers={"Authorization": token})
        if bot["user_id"] != 638333753:
            raise p.Problem("Другой бот MAX")
        p.DATA.mkdir(parents=True, exist_ok=True)
        (p.DATA / (p.MAX_KEY + "-id.txt")).write_text(str(CID))
    else:
        token = os.environ["PILOT_TG"]
        bot = p.request(api, "https://api.telegram.org/bot" + token + "/getMe")["result"]
    return p.connect(api, platform, credentials=(token, bot))


def run():
    cron = os.getenv("EVENT_CRON", "")
    check = os.environ["GITHUB_EVENT_NAME"] in ("workflow_dispatch", "push")
    if not check:
        if os.environ["GITHUB_EVENT_NAME"] != "schedule":
            raise ValueError()
        hour = CRONS[cron]
        delay = (due(hour) - datetime.now(p.MSK)).total_seconds()
        if delay > 1500 or delay < -3600:
            raise p.Problem("Вне окна теста. Отправки нет.")
        obj, photo = decode(hour, os.environ[f"PILOT_{hour:02}"])
        time.sleep(max(0, delay))
    else:
        for hour in SLOTS:
            decode(hour, os.environ[f"PILOT_{hour:02}"])
    api = build_opener(p.NoRedirect())
    failed = False
    for platform in ("telegram", "max"):
        try:
            send = sender(api, platform)
            if check:
                print(platform, "подключение проверено, публикации нет")
            else:
                print(platform, "отправлено", send(obj[platform], photo), datetime.now(p.MSK))
        except Exception as exc:
            print(platform, p.error(exc))
            failed = True
    return int(failed)


if __name__ == "__main__":
    try:
        sys.exit(run())
    except Exception as exc:
        print("Проверка не пройдена:", p.error(exc))
        sys.exit(1)
