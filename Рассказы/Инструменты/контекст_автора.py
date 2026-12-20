#!/usr/bin/env python3
"""Компактный контекст для автора «Своих и чужих» (с 30.11.2026, экономия токенов).

Только чтение файлов канала (кроме команд «добавить» и «заменить»). Запускать из папки «Рассказы»:
  python3 Инструменты/контекст_автора.py старт              # шаг 0: номер, сверка, темы, ротация, изменения за 7 дней
  python3 Инструменты/контекст_автора.py ротация            # перед каждым рассказом: раздел «Ротация» и последние 20 строк
  python3 Инструменты/контекст_автора.py изменения [дней]   # записи ИЗМЕНЕНИЯ.md про «Свои» и все каналы
  python3 Инструменты/контекст_автора.py логика             # правила Логика_повествования.md без журнала
  python3 Инструменты/контекст_автора.py форма <код>        # общая часть Формы_рассказов.md и карточка формы
  python3 Инструменты/контекст_автора.py система <код>      # общая часть Системы_рассказов.md и карточка системы
  python3 Инструменты/контекст_автора.py образец <форма>    # путь к последнему рассказу этой формы
  python3 Инструменты/контекст_автора.py добавить <файл> "<начало заголовка>|КОНЕЦ" < строки.txt
  python3 Инструменты/контекст_автора.py заменить <файл> < замена.txt   # в файле: старая строка, строка ===, новая
  python3 Инструменты/контекст_автора.py указатель [N]      # с 02.12.2026: сжатый архив для сверки повторов (N: первый номер замысла)
  python3 Инструменты/контекст_автора.py строки N1 N2 ...    # полные строки архива, картины, вещи и «не повторять» по номерам
  python3 Инструменты/контекст_автора.py партия [N]          # правила для составителя партии: стоп-лист, ротация, опоры, коды, образец
"""
import re
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

CHANNEL = Path(__file__).resolve().parents[1]
ROOT = CHANNEL.parent
OTHER = ["Общая кухня", "Кухн", "Маменьк", "Барская", "Барской", "Анастаси", "Айгуль",
         "Маркетинг", "Изнанк", "История", "Digital Ivan", "Новый канал"]
OURS = ["Свои", "Своих", "Рассказы/", "Все каналы", "все каналы", "всех каналах", "всех шести",
        "Все шесть", "все шесть", "всех семи", "ретро-канал", "ОБЩИЕ_ПРАВИЛА", "Логика_повествования",
        "Формы_рассказов", "Системы_рассказов", "вычитчик", "Вычитчик"]


def read(path):
    return Path(path).read_text(encoding="utf-8-sig")


def sections(text):
    """Список (уровень, заголовок, начало, конец) по строкам; раздел кончается на следующем заголовке."""
    lines = text.splitlines()
    heads = [(i, len(m.group(1)), m.group(2)) for i, l in enumerate(lines)
             if (m := re.match(r"^(#{1,4}) (.*)", l))]
    out = []
    for k, (i, lvl, title) in enumerate(heads):
        j = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        out.append((lvl, title, i, j))
    return lines, out


def section(text, prefix, whole=False):
    """Текст раздела по началу заголовка. whole: до следующего заголовка того же или старшего уровня."""
    lines, secs = sections(text)
    found = [s for s in secs if s[1].startswith(prefix)]
    if len(found) != 1:
        raise SystemExit(f"Раздел «{prefix}» найден {len(found)} раз: сверить файл вручную.")
    lvl, _, i, j = found[0]
    if whole:
        nxt = [s[2] for s in secs if s[2] > i and s[0] <= lvl]
        j = nxt[0] if nxt else len(lines)
    return "\n".join(lines[i:j]).rstrip()


def registry():
    text = section(read(CHANNEL / "00_НАЧНИ-ОТСЮДА.md"), "Опубликовано и написано")
    rows = []
    for line in text.splitlines():
        if re.match(r"^\|\s*\d", line):
            cols = [c.strip() for c in line.strip().strip("|").split("|")]
            rows.append((int(re.match(r"\d+", cols[0]).group()), cols))
    if not rows or any(len(c) != 12 for _, c in rows):
        raise SystemExit("Неожиданный формат таблицы 00_НАЧНИ-ОТСЮДА.md: читать таблицу вручную.")
    return rows


def plot_numbers():
    main = read(CHANNEL / "Сюжеты_рассказов.md").split("\n## ", 1)[0]
    return {int(m.group(1)) for m in re.finditer(r"^\|\s*(\d+)", main, re.M)}


def form_of(cols):
    return cols[7].split(";")[0].strip()


def fmt_field(cols, key):
    m = re.search(key + r" ([^;]+)", cols[7])
    return m.group(1).strip() if m else "—"


def print_rows(rows):
    print("№ | заголовок | тип заг. | рубрика | двигатель | год | место | формат | обложка")
    for _, c in rows:
        print(" | ".join(c[:9]))


def print_counts(rows):
    print(f"Счёт за последние {len(rows)} (номера {rows[0][1][0]}–{rows[-1][1][0]}):")
    items = [
        ("формы", lambda c: form_of(c)),
        ("рубрики", lambda c: c[3].split()[0] if c[3] else "—"),
        ("системы", lambda c: fmt_field(c, "система")),
        ("развязки", lambda c: fmt_field(c, "развязка")),
        ("финалы", lambda c: fmt_field(c, "финал")),
        ("обложки", lambda c: (re.match(r"\d+", c[8]) or [c[8][:12]])[0]),
        ("тип заголовка", lambda c: c[2]),
    ]
    for label, f in items:
        cnt = Counter(f(c) for _, c in rows)
        print(f"  {label}: " + ", ".join(f"{k} {v}" for k, v in sorted(cnt.items(), key=lambda x: -x[1])))
    tags = Counter()
    for _, c in rows:
        for t in ("дальние края", "ТЕСТ-10", "продолжение"):
            if t in c[7]:
                tags[t] += 1
    if tags:
        print("  пометки: " + ", ".join(f"{k} {v}" for k, v in tags.items()))
    print("  подряд (последние 3): " + "; ".join(f"{c[0]}: {c[3].split()[0]}, {form_of(c)}, {c[6][:30]}" for _, c in rows[-3:]))


def topics():
    files = sorted(CHANNEL.glob("Темы_партия-*.md"), key=lambda p: int(re.search(r"(\d+)", p.stem).group()))
    if not files:
        return None, []
    last = files[-1]
    text = read(last)
    free = []
    lines, secs = sections(text)
    for lvl, title, i, j in secs:
        if lvl == 3 and re.match(r"\d+ \(\d+\)", title) and not re.search(r"\bвзята\b|\bнаписан|\bотложен", title):
            free.append("\n".join(lines[i:j]).rstrip())
    return last.name, free


def changes(days):
    text = read(ROOT / "ИЗМЕНЕНИЯ.md")
    out = []
    cur_date = None
    block = []

    def flush():
        if cur_date and block:
            body = "\n".join(block).strip()
            head = body[:400]
            ours = any(k in head for k in OURS)
            other = any(k in head for k in OTHER)
            if body and (ours or not other):
                out.append((cur_date, body))

    for line in text.splitlines():
        m = re.match(r"^## (\d\d)\.(\d\d)\.(\d{4})", line)
        if m:
            flush()
            block = []
            cur_date = date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
            continue
        if line.startswith("**") and block:
            flush()
            block = []
        if cur_date:
            block.append(line)
    flush()
    if not out:
        return []
    newest = max(d for d, _ in out)
    border = max(newest, date.today()) - timedelta(days=days)
    return [(d, b) for d, b in out if d > border]


def cmd_changes(days):
    rows = changes(days)
    print(f"ИЗМЕНЕНИЯ.md за {days} дн., записи про «Свои» и все каналы ({len(rows)}). "
          "Записи только про другие каналы пропущены; если запись спорная, открыть ИЗМЕНЕНИЯ.md.")
    for d, b in rows:
        print(f"\n[{d:%d.%m.%Y}] {b}")


def cmd_start():
    rows = sorted(registry())
    ids = {n for n, _ in rows}
    n = max(ids)
    print(f"Последний номер в таблице: {n}; следующий: {n + 1}")
    problems = []
    for p in CHANNEL.glob("Рассказ-*_ГОТОВО-К-ВСТАВКЕ.md"):
        m = re.match(r"Рассказ-(\d+)", p.name)
        if m and int(m.group(1)) > n:
            problems.append(f"файл новее таблицы: {p.name}")
    missing = ids - plot_numbers()
    extra = plot_numbers() - ids
    if missing:
        problems.append("нет строки в Сюжеты_рассказов.md: " + ", ".join(map(str, sorted(missing))))
    if extra:
        problems.append("строка в Сюжеты_рассказов.md без строки в таблице: " + ", ".join(map(str, sorted(extra))))
    print("Сверка: " + ("; ".join(problems) if problems else "сбоев нет"))
    tasks = sorted(p.name for p in CHANNEL.glob("ЗАДАЧА_*.md"))
    print("Задания владельца: " + (", ".join(tasks) if tasks else "нет"))
    name, free = topics()
    print(f"\nПартия тем: {name}; свободных тем: {len(free)}")
    for t in free:
        print(t)
    print()
    cmd_rotation(rows)
    print()
    cmd_changes(7)


def cmd_rotation(rows=None):
    rows = rows or sorted(registry())
    print(section(read(CHANNEL / "ИНСТРУКЦИЯ.md"), "Ротация"))
    print("\nПоследние 20 строк таблицы 00_НАЧНИ-ОТСЮДА.md (без статистики):")
    print_rows(rows[-20:])
    print()
    print_counts(rows[-15:])
    print("Отчёт не заменяет проверку каждого пункта «Ротации»; если признака нет в строках, открыть нужные строки таблицы или рассказ.")


def cmd_logic():
    text = read(CHANNEL / "Логика_повествования.md")
    print(text.split("\n## Журнал", 1)[0].rstrip())
    print("\n(Журнал замечаний не выведен: его уроки уже записаны в правила. Нужна строка журнала: grep по номеру правила.)")


def cmd_form(code):
    text = read(CHANNEL / "Формы_рассказов.md")
    lines, secs = sections(text)
    keep_h2 = ("Формы и коды", "Ротация форм", "Что форма не меняет", "Заголовки")
    print("\n".join(lines[:secs[0][2]]).rstrip())
    for lvl, title, i, j in secs:
        if lvl == 2 and title.startswith(keep_h2):
            print("\n".join(lines[i:j]).rstrip())
    cards = [s for s in secs if s[0] == 3 and f"({code}" in s[1]]
    if code == "рассказ" and not cards:
        print("\n(Классический рассказ: отдельной карточки нет, каркас по СТРУКТУРА.md, «Каркас законченного рассказа».)")
        return
    if len(cards) != 1:
        raise SystemExit(f"Карточка формы «{code}» найдена {len(cards)} раз: открыть Формы_рассказов.md, «Карточки форм».")
    print("\n".join(lines[cards[0][2]:cards[0][3]]).rstrip())
    print("\n(Ротация форм в «Своих» своя: ИНСТРУКЦИЯ.md, «Ротация», она сильнее общего файла.)")


def cmd_system(code):
    text = read(CHANNEL / "Системы_рассказов.md")
    lines, secs = sections(text)
    print("\n".join(lines[:secs[0][2]]).rstrip())
    for lvl, title, i, j in secs:
        if lvl == 2 and not title.startswith("Перенос в эпоху"):
            # с 15.12.2026: общие разделы целиком, с подразделами (варианты конструктора, «Редкие»); карточки систем ниже отдельно
            if not title.startswith("Восемь систем"):
                nxt = [s[2] for s in secs if s[2] > i and s[0] <= 2]
                j = nxt[0] if nxt else len(lines)
            print("\n".join(lines[i:j]).rstrip())
    cards = [s for s in secs if s[0] == 3 and s[1].split(" ")[0] == code]
    if len(cards) != 1:
        raise SystemExit(f"Карточка системы «{code}» найдена {len(cards)} раз: открыть Системы_рассказов.md, «Восемь систем».")
    print("\n" + "\n".join(lines[cards[0][2]:cards[0][3]]).rstrip())


def cmd_sample(form):
    rows = sorted(registry())
    for n, c in reversed(rows):
        if form_of(c) == form:
            files = sorted(CHANNEL.glob(f"Рассказ-{c[0]}*_ГОТОВО-К-ВСТАВКЕ.md"))
            if files:
                print(f"Образец формы «{form}»: {files[-1].name} («{c[1]}»)")
                return
    print(f"Рассказа формы «{form}» нет: взять последний рассказ таблицы.")


def cmd_add(fname, heading):
    path = CHANNEL / fname
    new = sys.stdin.read().rstrip("\n")
    if not new.strip():
        raise SystemExit("Нечего добавлять: строки подаются на вход команды.")
    text = read(path)
    lines = text.splitlines()
    if heading == "КОНЕЦ":
        pos = len(lines)
        while pos and not lines[pos - 1].strip():
            pos -= 1
        insert = ["", new] if not new.startswith("|") else [new]
    else:
        _, secs = sections(text)
        found = [s for s in secs if s[1].startswith(heading)]
        if len(found) != 1:
            raise SystemExit(f"Заголовок «{heading}» найден {len(found)} раз в {fname}: ничего не записано.")
        _, _, i, j = found[0]
        body = list(range(i + 1, j))
        if new.startswith("|"):
            table = [k for k in body if lines[k].startswith("|")]
            if not table:
                raise SystemExit("В разделе нет таблицы: ничего не записано.")
            pos = table[-1] + 1
        else:
            filled = [k for k in body if lines[k].strip()]
            pos = (filled[-1] + 1) if filled else i + 1
        insert = [new]
    lines[pos:pos] = insert
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Добавлено в {fname} после строки {pos}: {new.splitlines()[0][:120]}")


def cmd_replace(fname):
    path = CHANNEL / fname
    raw = sys.stdin.read()
    if "\n===\n" not in raw:
        raise SystemExit("Формат: старый текст, строка ===, новый текст.")
    old, new = raw.split("\n===\n", 1)
    old, new = old.rstrip("\n"), new.rstrip("\n")
    text = read(path)
    if text.count(old) != 1:
        raise SystemExit(f"Старый текст найден {text.count(old)} раз в {fname}: ничего не заменено.")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"Заменено в {fname}: {old.splitlines()[0][:80]} → {new.splitlines()[0][:80]}")


WINDOW = 50  # окно ядра, картин, вещей и списка «не повторять» (с 02.12.2026; «Навсегда» без срока)


def cut(text, n):
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= n:
        return text
    return text[:n].rsplit(" ", 1)[0] + "…"


def table_rows(text):
    """Строки таблицы с номером в первой колонке: [(номер, [колонки])]."""
    out = []
    for line in text.splitlines():
        m = re.match(r"^\|\s*(\d+)\s*\|", line)
        if m:
            out.append((int(m.group(1)), [c.strip() for c in line.strip().strip("|").split("|")]))
    return out


def archive():
    text = read(CHANNEL / "Сюжеты_рассказов.md")
    main, rest = text.split("\n## ", 1)
    rows = table_rows(main)
    if not rows or any(len(c) != 7 for _, c in rows):
        raise SystemExit("Неожиданный формат таблицы Сюжеты_рассказов.md: читать файл вручную.")
    items = [l for l in section(text, "Что уже было").splitlines() if l.startswith("- ")]
    return rows, items


def item_numbers(item):
    nums = set()
    for g in re.findall(r"\(([\d ,–-]+)\)", item):
        nums |= {int(x) for x in re.findall(r"\d+", g)}
    return nums


def pictures():
    text = read(CHANNEL / "Картины-и-ходы.md")
    return (table_rows(section(text, "1. Яркие картины")), table_rows(section(text, "2. Вещи-ружья")),
            section(text, "3. Частые ходы"))


def next_number(arg):
    return int(arg) if arg else max(n for n, _ in registry()) + 1


def cmd_index(arg):
    n = next_number(arg)
    lo = n - WINDOW
    rows, items = archive()
    pics, things, moves = pictures()
    print(f"Указатель архива «Своих» для замысла с номера {n}. Окно {WINDOW}: номера {max(lo, 1)}–{n - 1}.")
    print("Правила: ядро (кто вредит, чем, что отнимает) не ближе 50; завязка, поворот, ружьё: повтор, если с одним из 30 последних "
          "совпали два из трёх, или с любым рассказом архива все три; один общий элемент или тот же тип обидчика не повтор. "
          "Приёмы «не повторять», картины и вещи: только внутри окна, кроме пометки «Навсегда». "
          "Близкий номер проверить полной строкой: `контекст_автора.py строки N`.")
    print(f"\n## Архив сюжетов ({len(rows)} строк; в окне коротко, старше окна ещё короче)")
    print("№ | название | рубрика | завязка (ядро) | поворот и развязка | ружьё")
    for num, c in rows:
        if num >= lo:
            print(f"{c[0]} | {c[1]} | {c[2]} | {cut(c[4], 210)} | {cut(c[5], 110)} | {cut(c[6], 60)}")
        else:
            print(f"{c[0]} | {c[1]} | {c[2]} | {cut(c[4], 90)} | {cut(c[5], 50)} | {cut(c[6], 35)}")
    active = [i for i in items if "Навсегда" in i or any(x >= lo for x in item_numbers(i))]
    print(f"\n## Не повторять: действуют {len(active)} из {len(items)} (в окне или «Навсегда»)")
    for i in active:
        print(cut(i, 180))
    print(f"\n## Картины номеров {max(lo, 1)}–{n - 1} (не брать)")
    for num, c in pics:
        if num >= lo:
            print(f"{c[0]} | {cut(c[1], 100)}")
    print(f"\n## Вещи-ружья номеров {max(lo, 1)}–{n - 1} (не брать)")
    for num, c in things:
        if num >= lo:
            print(f"{c[0]} | {cut(c[1], 70)}")
    print("\n" + moves)


def cmd_lines(nums):
    want = {int(x) for x in nums}
    rows, items = archive()
    pics, things, _ = pictures()
    for num, c in rows:
        if num in want:
            print(f"\n[{c[0]}] {c[1]} | {c[2]} | {c[3]}\nЗавязка: {c[4]}\nПоворот и развязка: {c[5]}\nРужьё: {c[6]}")
            for pn, pc in pics:
                if pn == num:
                    print(f"Картина: {pc[1]}")
            for tn, tc in things:
                if tn == num:
                    print(f"Вещь: {tc[1]}")
            for i in items:
                if num in item_numbers(i):
                    print(f"Не повторять: {i[2:]}")
    missing = want - {num for num, _ in rows}
    if missing:
        print("\nНет в архиве: " + ", ".join(map(str, sorted(missing))))


def cmd_batch(arg):
    n = next_number(arg)
    print(f"Партия с номера {n}: 15 тем, номера {n}–{n + 14} (счёт «Основы и разведки» на 15).")
    instr = read(CHANNEL / "ИНСТРУКЦИЯ.md")
    print("\n" + section(instr, "Завязка: стоп-лист"))
    struct = read(CHANNEL / "СТРУКТУРА.md")
    for h in ("Пять опор", "Двигатели сюжета", "Мир канала", "Сериальность", "Не каждый раз молва",
              "Разнообразие сюжетов", "Дальние края"):
        print("\n" + section(struct, h))
    systems = read(CHANNEL / "Системы_рассказов.md")
    lines, secs = sections(systems)
    print("\n## Системы (коды; карточку открыть, только если нужно: `контекст_автора.py система <код>`)")
    start = next(s[2] for s in secs if s[1].startswith("Восемь систем"))
    stop = next(s[2] for s in secs if s[1].startswith("Шесть типов"))
    for lvl, title, i, j in secs:
        if lvl == 3 and start < i < stop:
            print("- " + title)
    print("\n" + section(systems, "Шесть типов развязки"))
    print("\n" + section(read(CHANNEL / "Формы_рассказов.md"), "Формы и коды"))
    print("\n" + section(read(CHANNEL / "Летопись-Ключей.md"), "Кандидаты на продолжение"))
    print()
    cmd_rotation()
    files = sorted(CHANNEL.glob("Темы_партия-*.md"), key=lambda p: int(re.search(r"(\d+)", p.stem).group()))
    if files:
        text = read(files[-1])
        lines, secs = sections(text)
        cards = [s for s in secs if s[0] == 3]
        end = cards[1][2] if len(cards) > 1 else len(lines)
        print(f"\n## Образец формата: шапка и первая карточка {files[-1].name}")
        print("\n".join(lines[:end]).rstrip())
    name, free = topics()
    print(f"\nСвободных тем в {name}: {len(free)}")
    for t in free:
        print(t)


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        return
    cmd = a[0]
    if cmd in ("старт", "start"):
        cmd_start()
    elif cmd in ("ротация", "rotation"):
        cmd_rotation()
    elif cmd in ("изменения", "changes"):
        cmd_changes(int(a[1]) if len(a) > 1 else 7)
    elif cmd in ("логика", "logic"):
        cmd_logic()
    elif cmd in ("форма", "form") and len(a) == 2:
        cmd_form(a[1])
    elif cmd in ("система", "system") and len(a) == 2:
        cmd_system(a[1])
    elif cmd in ("образец", "sample") and len(a) == 2:
        cmd_sample(a[1])
    elif cmd in ("добавить", "add") and len(a) == 3:
        cmd_add(a[1], a[2])
    elif cmd in ("заменить", "replace") and len(a) == 2:
        cmd_replace(a[1])
    elif cmd in ("указатель", "index"):
        cmd_index(a[1] if len(a) > 1 else None)
    elif cmd in ("строки", "lines") and len(a) > 1:
        cmd_lines(a[1:])
    elif cmd in ("партия", "batch"):
        cmd_batch(a[1] if len(a) > 1 else None)
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
