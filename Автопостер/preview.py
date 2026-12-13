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


def previews(source, title, opening, url):
    article = parse(source)
    prefix = " ".join(opening.split()).rstrip(".…")
    if len(prefix) < 30 or not " ".join(article.body.split()).startswith(prefix):
        raise ValueError("Начало в Студии отличается от исходника")
    if not re.fullmatch(r"https://dzen\.ru/(?:a|b|media)/[\w/-]+", url):
        raise ValueError("Нужна читательская ссылка на статью Дзена")
    head = title.strip() + "\n\n"
    footer = "\n\nДочитать рассказ в Дзене → " + url
    body = article.body.strip().encode("utf-16-le")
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

