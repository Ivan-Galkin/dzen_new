"""Подготовка анонса из исходника. Ссылка входит в лимит."""
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Автозагрузчик"))
from parser import parse

CHANNEL = {
    "pending": "https://dzen.ru/profile/editor/svoi_i_chuzhie/publications?state=pending",
    "max": "https://max.ru/channel_dzen_svoi_i_chuzhie",
    "telegram": "@dzen_svoi_i_chuzhie",
}


CHAPTER_NOTE = re.compile(
    r"(?im)^(?:(?:Начало истории здесь:|Продолжение истории ниже\.)\s*)?"
    r"(?:\*\*)?\[ССЫЛКА\s*[—–-]\s*вставить ссылку на (?:главу|часть) \d+(?: после публикации)?\](?:\*\*)?[ \t]*$"
)


def story_body(source):
    return CHAPTER_NOTE.sub("", parse(source).body).strip()


def previews(source, title, opening, url):
    text = story_body(source)
    prefix = " ".join(opening.split()).rstrip(".…")
    if len(prefix) < 30 or not " ".join(text.split()).startswith(prefix):
        raise ValueError("Начало в Студии отличается от исходника")
    if not re.fullmatch(r"https://dzen\.ru/(?:a|b|media)/[\w/-]+", url):
        raise ValueError("Нужна читательская ссылка на статью Дзена")
    head = title.strip() + "\n\n"
    footer = "\n\nДочитать рассказ в Дзене → " + url
    body = text.encode("utf-16-le")
    result = {}
    for platform, limit in (("max", 4000), ("telegram", 1024)):
        budget = limit * 2 - len((head + footer).encode("utf-16-le"))
        if budget < 4:
            raise ValueError("Слишком длинный заголовок или ссылка")
        if len(body) > budget:
            excerpt = body[:budget - 2].decode("utf-16-le", errors="ignore").rstrip() + "…"
        else:
            excerpt = body.decode("utf-16-le")
        result[platform] = head + excerpt + footer
    return result
