"""Подготовка анонса из исходника. Публичная ссылка передаётся отдельно для кнопки."""
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Автозагрузчик"))
from parser import parse

CHANNEL = {
    "pending": "https://dzen.ru/profile/editor/svoi_i_chuzhie/publications?state=pending",
    "max": "https://max.ru/channel_svoi_i_chuzhie",
    "telegram": "@dzen_svoi_i_chuzhie",
}


def previews(source, title, opening):
    article = parse(source)
    paragraphs = re.split(r"\n\s*\n", article.body.strip())
    prefix = " ".join(opening.split()).rstrip(".…")
    if len(prefix) < 30 or not " ".join(article.body.split()).startswith(prefix):
        raise ValueError("Начало в Студии отличается от исходника")
    result = {}
    for platform, limit in (("max", 2300), ("telegram", 980)):
        text = title.strip()
        for paragraph in paragraphs:
            candidate = text + "\n\n" + paragraph.strip()
            if len(candidate.encode("utf-16-le")) // 2 > limit:
                break
            text = candidate
        if text == title.strip():
            raise ValueError("Первый абзац не помещается в анонс")
        result[platform] = text
    return result
