#!/usr/bin/env python3
"""Компактный отчёт для автора «Барской воли». Только чтение, без API."""
import argparse
from collections import Counter
from pathlib import Path
import re

CHANNEL = Path(__file__).resolve().parents[1]

def read(name):
    return (CHANNEL / name).read_text(encoding="utf-8-sig")

def table(text):
    rows = []
    for line in text.splitlines():
        if re.match(r"^\|\s*\d+\s*\|", line):
            cols = [c.strip() for c in line.strip()[1:-1].split("|")]
            rows.append((int(cols[0]), cols))
    return rows

def section(text, heading):
    lines = text.splitlines()
    starts = [i for i, line in enumerate(lines) if line.startswith("## " + heading)]
    if len(starts) != 1:
        raise ValueError("Не найден однозначный раздел: " + heading)
    i = starts[0]
    j = next((k for k in range(i+1, len(lines)) if lines[k].startswith("## ")), len(lines))
    return "\n".join(lines[i:j])

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["start", "rotation"])
    args = parser.parse_args()
    registry = sorted(table(section(read("00_НАЧНИ-ОТСЮДА.md"), "Опубликовано и написано")))
    # В архиве сюжетов несколько таблиц с одинаковыми номерами:
    # проверяем только главную, не таблицу приёмов и не чужие сюжеты.
    plots = table(read("Сюжеты_рассказов.md").split("\n## ", 1)[0])
    # Действующая партия тем та, у которой номер в имени файла больше (с 22.12.2026; было: всегда партия 02).
    # В партии 02 статус стоит в колонке заголовка (12 колонок), с партии 03 в последней колонке (13 колонок).
    party = max(CHANNEL.glob("Темы_партия-*.md"), key=lambda p: int(re.search(r"(\d+)$", p.stem)[1]))
    topics = table(section(read(party.name), "Очередь"))
    if not registry or not plots or not topics or any(len(c) != 17 for _, c in registry) or any(len(c) not in (12, 13) for _, c in topics):
        raise ValueError("Неожиданный формат таблиц; сверить исходники вручную.")
    ids = {n for n, _ in registry}
    n = max(ids)
    print(f"Последний номер: {n}; следующий: {n+1}")
    for label, records in (("реестр", registry), ("сюжеты", plots), ("темы", topics)):
        for num, count in Counter(x[0] for x in records).items():
            if count > 1:
                print(f"ПРОВЕРИТЬ: повтор номера {num} в {label} (главы?)")
    for num in sorted({x[0] for x in plots} ^ ids):
        print(f"ПРОВЕРИТЬ: несоответствие реестра и главной таблицы сюжетов, №{num}")
    for p in sorted(CHANNEL.glob("Рассказ-*_ГОТОВО-К-ВСТАВКЕ.md")):
        m = re.match(r"Рассказ-(\d+)", p.name)
        if m and int(m[1]) > n:
            print("ПРОВЕРИТЬ: файл новее реестра:", p.name)
    print("Задания:", ", ".join(p.name for p in sorted(CHANNEL.glob("ЗАДАЧА_*.md"))) or "нет")
    print("Партия тем:", party.name)
    for num, c in topics:
        status = c[12] if len(c) == 13 else c[1]
        used = bool(re.search(r"\bнаписан[аы]?\b", status, re.I))
        if used != (num in ids):
            print(f"ПРОВЕРИТЬ: статус темы №{num} и реестр не совпадают")
    unused = [(num,c) for num,c in topics if num not in ids and not re.search(r"отложен", c[-1] if len(c) == 13 else c[1], re.I)]
    print("Свободные темы по номерам реестра:", len(unused))
    for _, c in unused[:5]:
        print(" | ".join(c))
    if len(unused) > 5:
        print("Остальные свободные темы: смотреть очередь по необходимости.")
    print("Последние 15 записей (без статистики, описания обложки сокращены):")
    print("№ | тип заголовка | рубрика | двигатель | чья воля | обидчик | год | место | героиня | байка | формат | обложка")
    for _, c in registry[-15:]:
        cover = re.match(r"(?:тип\s*)?\d+", c[12], re.I)
        print(" | ".join([c[0], *c[2:12], cover.group() if cover else c[12]]))
    print("Счёт за последние 15 (скользящее окно, не решение о блоке выпуска):")
    for label,col,extract in (
        ("формы",11,lambda s:s.split(";")[0].strip()),
        ("рубрики",3,lambda s:s.split()[0] if s.split() else ""),
    ):
        counts=Counter(extract(c[col]) for _,c in registry[-15:])
        print(label+": "+", ".join(f"{k}={v}" for k,v in sorted(counts.items())))
    print("Действующие нормы:")
    print(section(read("ИНСТРУКЦИЯ.md"), "Ротация"))
    print("Отчёт не заменяет смысловую проверку, сверку канона и признаков, отсутствующих в таблице.")

if __name__ == "__main__":
    main()
