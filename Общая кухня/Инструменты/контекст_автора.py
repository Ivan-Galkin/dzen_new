#!/usr/bin/env python3
"""Read-only compact preparation for the Общая кухня author. No API calls."""
import argparse
import collections
import pathlib
import re
import sys

CHANNEL = pathlib.Path(__file__).resolve().parents[1]

def rows(path):
    out = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if re.match(r"^\|\s*\d+\s*\|", line):
            cols = [c.strip() for c in line.strip().strip("|").split("|")]
            out.append((int(cols[0]), cols, line))
    return out

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["start", "rotation", "plots"])
    args = parser.parse_args()
    registry = rows(CHANNEL / "00_НАЧНИ-ОТСЮДА.md")
    plots_path = CHANNEL / "Сюжеты_рассказов.md"
    plots = rows(plots_path)
    if not registry or not plots or any(len(c) != 13 for _, c, _ in registry):
        sys.exit("STOP: unexpected table format; inspect source files manually.")
    ids = {n for n, _, _ in registry}
    n = max(ids)
    recent = sorted(registry, key=lambda r: r[0])
    if args.stage == "plots":
        # Exact source rows, not a similarity filter: no plot is silently omitted.
        print("Полная сверка сюжетов: все строки и список запретов.")
        print(plots_path.read_text(encoding="utf-8-sig"))
        return
    # Рассказ вне очереди (ТЕСТ-33) или кусок наперёд (254–260) не должен прятать
    # ненаписанные номера перед ним, сколько бы их ни было.
    missing = [k for k in range(min(ids), n) if k not in ids]
    print(f"Последний номер: {n}; следующий: {missing[0] if missing else n+1}")
    if missing:
        print("Пропущены, писать первыми:", ", ".join(map(str, missing)))
    problems = []
    for label, records in (("реестр", registry), ("сюжеты", plots)):
        for num, count in collections.Counter(x[0] for x in records).items():
            if count > 1:
                problems.append(f"Повтор номера в {label}: {num} (проверить главы)")
    for num in sorted({x[0] for x in plots} - ids):
        problems.append(f"Сюжет вне реестра: {num}")
    for p in sorted(CHANNEL.glob("Рассказ-*_ГОТОВО-К-ВСТАВКЕ.md")):
        m = re.match(r"Рассказ-(\d+)", p.name)
        if m and int(m[1]) > n:
            problems.append(f"Файл новее реестра: {p.name}")
    for item in problems:
        print("ПРОВЕРИТЬ:", item)
    print("Задания:", ", ".join(p.name for p in sorted(CHANNEL.glob("ЗАДАЧА_*.md"))) or "нет")
    print("Партии тем:", ", ".join(p.name for p in sorted(CHANNEL.glob("Темы_партия-*.md"))) or "нет")
    print("Последние 15 записей (без статистики публикаций и длинных описаний обложек):")
    print("№ | рубрика | двигатель | год | место | дом | формат | тип обложки")
    for _, c, _ in recent[-15:]:
        cover = re.search(r"тип\s*\d+", c[9], re.I)
        print(" | ".join([c[0], c[3], c[4], c[5], c[6], c[7], c[8], cover.group() if cover else c[9]]))
    if args.stage == "rotation":
        print("Счёт форм и рубрик в последних 15 записях (не заменяет правило блока выпуска):")
        for label, col, extract in (
            ("формы", 8, lambda s: s.split(";")[0].strip()),
            ("рубрики", 3, lambda s: s.split()[0] if s.split() else ""),
        ):
            counts = collections.Counter(extract(c[col]) for _, c, _ in recent[-15:])
            print(label + ": " + ", ".join(f"{k}={v}" for k,v in sorted(counts.items())))
    print("Смысловые признаки ротации, темы и исключения сверять по действующим правилам; этот отчёт не является разрешением писать.")

if __name__ == "__main__":
    main()
