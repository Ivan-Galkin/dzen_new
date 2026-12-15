"""Public handles only. Private IDs are resolved on the owner's PC."""
import re
import poster as p
from queue_cloud import CHANNELS

TELEGRAM = {
    "svoi": "@dzen_svoi_i_chuzhie",
    "kuhnya": "@soviet_kitchen",
    "mamenka": "@mamenka_stories",
    "barskaya": "@barskaya_volya",
    "lazurnaya": "@lazurnaya_dzen",
    "zzi": "@zzi_stories",
    "aigul": "@aigul_dzen",
}
MAX_PUBLIC = {
    "svoi": "channel_dzen_svoi_i_chuzhie",
    "kuhnya": "channel_soviet_kitchen",
    "mamenka": "channel_mamenka_stories",
    "barskaya": "channel_barskaya_volya",
}
AUTO = "auto"


def defaults():
    return {code: {"telegram": TELEGRAM.get(code, AUTO),
                   "max": "-82368512037438" if code == "svoi" else ("-82411025895998" if code == "kuhnya" else AUTO)}
            for code in CHANNELS}


def normalize(text):
    return " ".join(re.findall(r"[a-zа-я0-9]+", (text or "").lower().replace("ё","е")))


def label_matches(code, title):
    words = " " + normalize(title) + " "
    labels = [CHANNELS[code][0]]
    if code == "zzi":
        labels.append("Жизненные женские истории")
    if code == "kuhnya":
        labels.append("Советская кухня")
    if code == "aigul":
        labels.append("Айгуль")
    if code == "lazurnaya":
        labels.append("Лазурная")
    return any(" " + normalize(label) + " " in words for label in labels)


def matches(service, code, chat):
    if chat.get("type") != "channel":
        return False
    if service == "telegram":
        if code in TELEGRAM:
            return "@" + (chat.get("username") or "").lower() == TELEGRAM[code]
        return not chat.get("username") and label_matches(code, chat.get("title"))
    if code in MAX_PUBLIC:
        link = (chat.get("link") or "").split("?")[0].rstrip("/")
        return link == "https://max.ru/" + MAX_PUBLIC[code]
    return not chat.get("is_public") and label_matches(code, chat.get("title"))


def title_only(service, code, chat):
    link = chat.get("link") or ""
    return (service == "max" and code in ("kuhnya","mamenka","barskaya")
            and chat.get("type") == "channel"
            and (not link or link.startswith("https://max.ru/join/"))
            and label_matches(code, chat.get("title")))


def tg_id(value):
    value = value.strip()
    m = re.fullmatch(r"(?:https://)?web[.]telegram[.]org/[ak]/#-([0-9]+)(?:_[0-9]+)?", value)
    if m:
        return "-" + m[1] if m[1].startswith("100") else "-100"+m[1]
    if re.fullmatch(r"-100[0-9]+", value):
        return value
    m = re.fullmatch(r"(?:https://)?t\.me/c/([0-9]+)/(?:[0-9]+/)?[0-9]+/?(?:\?.*)?", value)
    if m:
        return "-100" + m[1]
    raise p.Problem("Нужна ссылка на сообщение t.me/c/… или ID -100…")


def discover(api, service, token):
    found = {}
    if service == "telegram":
        # Never advance the offset or change the bot's update subscription.
        result = p.request(api, "https://api.telegram.org/bot"+token+"/getUpdates",
                           params={"limit":100,"timeout":0})
        for event in result.get("result", []):
            for kind in ("my_chat_member","channel_post","edited_channel_post"):
                chat = event.get(kind, {}).get("chat", {})
                if chat.get("type") == "channel":
                    found[str(chat["id"])] = chat
        return found
    headers = {"Authorization":token}
    events = p.request(api, p.MAX+"/updates", headers=headers,
                       params={"timeout":1,"limit":100,"types":"bot_added"})
    for e in reversed(events.get("updates") or []):
        cid = str(e.get("chat_id",""))
        if e.get("update_type") != "bot_added" or not re.fullmatch(r"-[0-9]+",cid) or cid in found:
            continue
        try:
            found[cid] = p.request(api, p.MAX+"/chats/"+cid, headers=headers)
        except p.Problem:
            continue
    return found


def choose(service, code, found):
    ids = [cid for cid,chat in found.items() if matches(service,code,chat)]
    if len(ids) == 1:
        return ids[0]
    if not ids:
        candidates = [cid for cid,chat in found.items() if title_only(service,code,chat)]
        if len(candidates) == 1:
            return candidates[0]
    name = CHANNELS[code][0]
    if service == "max":
        p.print(name, "— откройте этот канал в web.max.ru и скопируйте адрес с минусом.")
    else:
        p.print(name, "— откройте канал в web.telegram.org и вставьте адрес с числом после #. Или скопируйте ссылку на пост (t.me/c/…), приглашение t.me/+ не подходит.")
    while True:
        raw = input(f"{service} / {name} — адрес или ID, Enter пропустить: ").strip()
        if not raw:
            return None
        try:
            return tg_id(raw) if service == "telegram" else str(p.max_id(raw))
        except p.Problem as exc:
            p.print(str(exc))
