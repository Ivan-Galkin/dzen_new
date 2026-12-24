#!/usr/bin/env python3
"""Сжатый указатель канала для составителя партии тем (с 20.12.2026, решение владельца 20.12.2026).

Только чтение. Один вызов даёт составителю всё, что занято, и всё, что нужно для новых тем,
до того как он их придумывает: архив сюжетов сжато, «не повторять», стоп-лист завязок,
ротацию и последние 20 строк таблицы, идущие тесты, сильные темы канала (ТЕСТ-28),
свободные темы и образец формата последней партии, свежие записи ИЗМЕНЕНИЯ.md.

  python3 Инструменты_общие/указатель_архива.py "<папка канала>" [N]
  python3 Инструменты_общие/указатель_архива.py "<папка канала>" --строки 12 45 101
  python3 Инструменты_общие/указатель_архива.py "<папка канала>" N --без-архива
  python3 Инструменты_общие/указатель_архива.py "<папка канала>" --остаток

N: первый номер новой партии (по умолчанию следующий после последнего в 00_НАЧНИ-ОТСЮДА.md).
--строки: полные строки архива по номерам (для близких тем) и пункты «не повторять» с ними.
--без-архива: только разделы 6–9 (тесты, сильные темы, текущая партия, ИЗМЕНЕНИЯ); для «Своих»,
где архив, ротацию и образец даёт `Рассказы/Инструменты/контекст_автора.py`.
--остаток: одна строка для первого ответа чата автора: сколько рассказов осталось до новой партии тем (с 22.12.2026).
"""
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WINDOW = 50   # ядро не ближе 50 номеров
RECENT = 30   # завязка, поворот, ружьё: два из трёх с одним из 30 последних
NAMES = {
    'Рассказы': '«Свои и чужие»', 'Маменька велела': '«Маменька велела»', 'Общая кухня': '«Общая кухня»',
    'Барская воля': '«Барская воля»', 'Анастасия Лазурная': '«Анастасия Лазурная»',
    'Тётя Айгуль': '«Тётя Айгуль»', 'ЖЖИ': 'ЖЖИ', 'По старому стилю': '«По старому стилю»',
}
# Слова в ИЗМЕНЕНИЯ.md, по которым запись относится к каналу (кроме общих «все каналы»).
TAGS = {
    'Рассказы': ['Свои', 'Своих'], 'Маменька велела': ['Маменьк'], 'Общая кухня': ['Кухн'],
    'Барская воля': ['Барск'], 'Анастасия Лазурная': ['Анастаси'], 'Тётя Айгуль': ['Айгуль'], 'ЖЖИ': ['ЖЖИ'],
    'По старому стилю': ['По старому стилю'],
}
COMMON = ['Все каналы', 'все каналы', 'всех каналах', 'всех семи', 'Все семь', 'ОБЩИЕ_ПРАВИЛА']


def read(p):
    return Path(p).read_text(encoding='utf-8-sig')


def cut(text, n):
    text = re.sub(r'\s+', ' ', str(text)).strip()
    return text if len(text) <= n else text[:n].rsplit(' ', 1)[0] + '…'


def cells(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


def section(text, prefix):
    """Раздел с заголовком, который начинается с prefix (любой уровень), до заголовка того же или старшего уровня."""
    lines = text.splitlines()
    for i, l in enumerate(lines):
        m = re.match(r'^(#+)\s+(.*)', l)
        if m and m.group(2).startswith(prefix):
            lvl, out = len(m.group(1)), [l]
            for l2 in lines[i + 1:]:
                m2 = re.match(r'^(#+)\s', l2)
                if m2 and len(m2.group(1)) <= lvl:
                    break
                out.append(l2)
            return '\n'.join(out).rstrip()
    return ''


def first_table(text, need=None):
    """Первая таблица с заголовком «| № …» (и словом need в шапке): (шапка, [(номер, колонки)])."""
    lines = text.splitlines()
    for i, l in enumerate(lines):
        if re.match(r'^\|\s*№', l) and (need is None or need in l):
            head, rows = cells(l), []
            for l2 in lines[i + 1:]:
                if not l2.startswith('|'):
                    if rows:
                        break
                    continue
                m = re.match(r'^\|\s*(\d+)', l2)
                if m:
                    rows.append((int(m.group(1)), cells(l2)))
            return head, rows
    return [], []


def registry(ch):
    p = ch / '00_НАЧНИ-ОТСЮДА.md'
    return first_table(read(p), 'Заголовок') if p.exists() else ([], [])


LIMITS_NEAR = {'Завязка': 170, 'Ядро': 170, 'Развязка': 110, 'Поворот': 110, 'Ход': 90, 'Ружьё': 60, 'Справедлив': 60,
               'Как пришла': 60, 'Название': 50, 'Обидчик': 35, 'Ставка': 45}
LIMITS_MID = {'Завязка': 120, 'Ядро': 120, 'Развязка': 70, 'Поворот': 70, 'Ход': 50, 'Ружьё': 45, 'Справедлив': 35,
              'Как пришла': 35, 'Название': 40, 'Обидчик': 25, 'Ставка': 30}
LIMITS_FAR = {'Завязка': 75, 'Ядро': 75, 'Развязка': 40, 'Поворот': 40, 'Ход': 0, 'Ружьё': 30, 'Справедлив': 0,
              'Как пришла': 0, 'Название': 32, 'Обидчик': 20, 'Ставка': 0, 'Система': 0}


def limit(name, tier):
    table = (LIMITS_NEAR, LIMITS_MID, LIMITS_FAR)[tier]
    for k, v in table.items():
        if name.startswith(k):
            return v
    return (25, 18, 14)[tier]


def archive(ch):
    p = ch / 'Сюжеты_рассказов.md'
    return first_table(read(p)) if p.exists() else ([], [])


def dont_repeat(ch, lo):
    """Пункты из разделов, где в заголовке «повторять»: списки и строки таблиц, сжато."""
    p = ch / 'Сюжеты_рассказов.md'
    if not p.exists():
        return []
    text, out = read(p), []
    for m in re.finditer(r'(?m)^(#+)\s+(.*повтор.*)$', text):
        body = section(text[m.start():], m.group(2))
        items = [l for l in body.splitlines()[1:] if l.startswith('- ') or re.match(r'^\|\s*\d', l)]
        keep = []
        for it in items:
            nums = [int(x) for g in re.findall(r'\(([\d ,–-]+)\)', it) for x in re.findall(r'\d+', g)]
            if 'Навсегда' in it or not nums or 'Чужое' in m.group(2) or max(nums) >= lo:
                keep.append(cut(it.lstrip('- '), 140))
        out.append((m.group(2), keep, len(items)))
    return out


def tests(ch):
    """Абзацы «**ТЕСТ-…» в ИНСТРУКЦИЯ, строки 12 последних тестов таблицы 07 с этим каналом, свежие брифы (по дате в имени)."""
    instr = read(ch / 'ИНСТРУКЦИЯ.md')
    paras = [p for p in re.split(r'\n\s*\n', instr) if re.match(r'^\*\*ТЕСТ-\d+', p.strip())]
    rows, p07 = [], ROOT / 'Аналитика' / '07_Гипотезы-и-тесты.md'
    if p07.exists():
        lines = read(p07).splitlines()
        i = next((k for k, l in enumerate(lines) if re.match(r'^\|\s*Что\s*\|\s*Канал', l)), None)
        if i is not None:
            table = []
            for l in lines[i + 2:]:
                if not l.startswith('|'):
                    break
                m = re.match(r'^\|\s*ТЕСТ-(\d+)', l)
                if m:
                    table.append((int(m.group(1)), l))
            top = max((x for x, _ in table), default=0)
            tags = TAGS.get(ch.name, [ch.name]) + ['все каналы']
            for x, l in table:
                c = cells(l)
                if x >= top - 11 and not re.search(r'остановлен|закрыт', c[0]) and any(tg in ' '.join(c[1:3]) for tg in tags):
                    rows.append(cut(l.strip('| '), 380))
    def when(f):
        m = re.search(r'(\d{4})-(\d\d)-(\d\d)', f.name)
        return m.groups() if m else ('0',)
    briefs = sorted(ch.glob('ТЕСТ-*.md'), key=when)[-4:]
    return [cut(p, 420) for p in paras], rows, [b.name for b in briefs]


def strong(ch):
    files = sorted((ROOT / 'Аналитика').glob('Сильные-темы_*.md'))
    if not files:
        return '', ''
    text = read(files[-1])
    # «Общий ход» с 22.12.2026: удачный ход одного канала, который можно брать во всех
    parts = [section(text, h) for h in ('Как составлять партию', 'Общий ход для всех каналов', NAMES.get(ch.name, ch.name))]
    return files[-1].name, '\n\n'.join(p for p in parts if p).strip()


def topic_nums(line):
    """Номера рассказов темы: в таблице первая ячейка, в карточке номера в скобках «(186)» или «(96–106)»."""
    if line.startswith('|'):
        m = re.match(r'^\|\s*(\d+)', line)
        return [int(m.group(1))] if m else []
    nums = []
    for g in re.findall(r'\((\d+)(?:[–-](\d+))?\)', line):
        a = int(g[0])
        nums += list(range(a, int(g[1]) + 1)) if g[1] else [a]
    return nums


def batch(ch, n):
    files = sorted(ch.glob('Темы_партия-*.md'), key=lambda f: int(re.search(r'(\d+)', f.stem).group()))
    if not files:
        return None, [], ''
    text = read(files[-1])
    lines = text.splitlines()
    free = []
    for l in lines:
        low = l.lower()
        if not (re.match(r'^\|\s*\d', l) or l.startswith('### ')):
            continue
        nums = topic_nums(l)
        status = cells(l)[-1].lower() if l.startswith('|') else low   # в таблице статус в последней колонке
        if nums and max(nums) >= n and not re.search(r'написан(?!и)|взята|отложен', status):
            free.append(cut(l, 260 if l.startswith('|') else 200))
    head_end = next((i for i, l in enumerate(lines) if re.match(r'^\|\s*\d|^### ', l)), min(len(lines), 25))
    sample = lines[:head_end]
    tail = [l for l in lines[head_end:head_end + 40]]
    if lines[head_end:head_end + 1] and lines[head_end].startswith('### '):
        nxt = next((j for j in range(head_end + 1, len(lines)) if lines[j].startswith('### ')), head_end + 40)
        tail = lines[head_end:nxt]
    else:
        tail = lines[head_end:head_end + 2]
    sample = '\n'.join(cut(l, 600) for l in sample + tail)
    return files[-1].name, free, sample


def left(ch, n):
    """Ненаписанные темы последней партии: (номер партии, [номера]).

    Таблица партии главнее карточек. Тема свободна, если в последней колонке «свободна» (номер любой: автор может
    взять темы не по порядку) или номер от n и нет пометки «написан», «взята», «отложена».
    Партия без таблицы («Свои») считается по карточкам «### 01 (197). …» с теми же пометками.
    """
    files = sorted(ch.glob('Темы_партия-*.md'), key=lambda f: int(re.search(r'(\d+)', f.stem).group()))
    if not files:
        return None, []
    used = r'написан(?!и)|взята|отложен'
    rows, cards, head = {}, {}, []
    for l in read(files[-1]).splitlines():
        if re.match(r'^\|\s*№', l):
            head = cells(l)
        elif not l.startswith('|'):
            if l.strip():
                head = []
            if l.startswith('### '):
                for x in topic_nums(l):
                    cards[x] = not re.search(used, l.lower())
        elif head and re.match(r'^\|\s*\d', l):
            c = cells(l)
            m = re.match(r'\d+', c[head.index('Рассказ')] if 'Рассказ' in head else c[0])
            if m:
                x, status = int(m.group()), c[-1].lower()
                rows[x] = status.startswith('свободн') or (x >= n and not re.search(used, status))
    return re.search(r'(\d+)', files[-1].stem).group(), sorted(x for x, ok in (rows or cards).items() if ok)


def plural(k):
    if k % 10 == 1 and k % 100 != 11:
        return 'рассказ'
    return 'рассказа' if k % 10 in (2, 3, 4) and k % 100 not in (12, 13, 14) else 'рассказов'


def changes(ch, days=7):
    p = ROOT / 'ИЗМЕНЕНИЯ.md'
    if not p.exists():
        return []
    text, out, since = read(p), [], date.today() - timedelta(days=days)
    tags = TAGS.get(ch.name, [ch.name]) + COMMON
    for m in re.finditer(r'(?m)^## (\d\d\.\d\d\.\d{4})\s*$', text):
        try:
            d = datetime.strptime(m.group(1), '%d.%m.%Y').date()
        except ValueError:
            continue
        if d < since:
            continue
        body = section(text[m.start():], m.group(1))
        for entry in re.split(r'\n\s*\n', body)[1:]:
            head = re.match(r'\*\*(.+?)\*\*', entry.strip())
            if head and any(t in head.group(1) for t in tags):
                out.append(f'{m.group(1)}: {cut(entry, 220)}')
    return out[:20]


def cmd_lines(ch, nums):
    want = {int(x) for x in nums}
    head, rows = archive(ch)
    for num, c in rows:
        if num in want:
            print(f'\n[{num}] ' + ' | '.join(f'{h}: {v}' for h, v in zip(head, c)))
            for title, items, _ in dont_repeat(ch, 0):
                for it in items:
                    if re.search(rf'\b{num}\b', it):
                        print(f'Не повторять ({cut(title, 40)}): {it}')
    missing = want - {n for n, _ in rows}
    if missing:
        print('\nНет в архиве: ' + ', '.join(map(str, sorted(missing))))


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        return 2
    ch = Path(a[0])
    if not ch.is_absolute():
        ch = ROOT / a[0]
    if not (ch / 'ИНСТРУКЦИЯ.md').exists():
        print(f'Нет папки канала с ИНСТРУКЦИЯ.md: {ch}')
        return 2
    if len(a) > 1 and a[1] in ('--строки', 'строки'):
        cmd_lines(ch, a[2:])
        return 0
    if '--остаток' in a:
        _, reg = registry(ch)
        party, nums = left(ch, max(x for x, _ in reg) + 1 if reg else 1)
        if party is None:
            print('До новой партии тем: партий ещё нет, начать с новой')
        elif not nums:
            print(f'До новой партии тем: 0 рассказов (партия {party} кончилась, следующий рассказ из новой партии)')
        else:
            print(f'До новой партии тем: {len(nums)} {plural(len(nums))} (партия {party}, {"свободна тема" if len(nums) == 1 else "свободны темы"} {", ".join(map(str, nums))})')
        return 0
    bare = '--без-архива' in a
    a = [x for x in a if x != '--без-архива']
    rh, reg = registry(ch)
    n = int(a[1]) if len(a) > 1 else (max(x for x, _ in reg) + 1 if reg else 1)
    lo = n - WINDOW
    name = NAMES.get(ch.name, ch.name)
    print(f'# Указатель канала {name} для партии с номера {n}')
    print(f'Окно ядра {WINDOW}: номера {max(lo, 1)}–{n - 1}; завязка, поворот и ружьё сверяются с {RECENT} последними.')
    print('Правила сверки: ядро (кто вредит, чем, что отнимает) не ближе 50 номеров; завязка, поворот, ружьё: повтор, если с одним '
          'из 30 последних совпали два из трёх или с любым рассказом архива все три; один общий элемент или тот же тип обидчика '
          'не повтор; приём из «не повторять» не брать (старше окна не действует, «Навсегда» и «Чужое» действуют всегда). '
          'Сравнивать смысл, а не слова. Близкий номер открыть полной строкой: `--строки N`.')

    if not bare:
        brief(ch, n, lo, rh, reg)
    tail(ch, n)
    return 0


def brief(ch, n, lo, rh, reg):
    head, rows = archive(ch)
    print(f'\n## 1. Архив сюжетов: {len(rows)} строк ({RECENT} последних подробно, до {WINDOW} короче, старше окна коротко)')
    if not rows:
        print('Таблица архива не найдена: читать `Сюжеты_рассказов.md` вручную.')
    print(' | '.join(head))
    for num, c in rows:
        tier = 0 if num >= n - RECENT else 1 if num >= lo else 2
        parts = []
        for h, v in zip(head, c):
            k = limit(h, tier)
            if h.startswith('№'):
                parts.append(str(num))
            elif k:
                parts.append(cut(v, k))
        print(' | '.join(parts))

    print('\n## 2. Не повторять')
    for title, items, total in dont_repeat(ch, lo):
        print(f'\n### {cut(title, 90)}: действуют {len(items)} из {total}')
        for it in items:
            print('- ' + it)

    instr = read(ch / 'ИНСТРУКЦИЯ.md')
    print('\n## 3. Стоп-лист завязок (ИНСТРУКЦИЯ.md)')
    print(section(instr, 'Завязка: стоп-лист') or 'нет раздела «Завязка: стоп-лист»')
    print('\n## 4. Ротация (ИНСТРУКЦИЯ.md)')
    rot = section(instr, 'Ротация')
    print('\n'.join(cut(l, 380) if l.strip() else '' for l in rot.splitlines()) if rot else 'нет раздела «Ротация»')
    print(f'\n## 5. Последние 20 строк таблицы 00_НАЧНИ-ОТСЮДА.md (всего {len(reg)})')
    print(' | '.join(rh))
    for num, c in reg[-20:]:
        print(' | '.join(cut(v, 50) for v in c))


def tail(ch, n):
    paras, rows, briefs = tests(ch)
    print('\n## 6. Идущие тесты (абзацы «ТЕСТ-…» в ИНСТРУКЦИЯ.md и строки таблицы `Аналитика/07_Гипотезы-и-тесты.md`; '
          'бриф теста читать целиком, если номера партии в тесте)')
    for p in paras:
        print('- ' + p)
    for r in rows:
        print('- 07: ' + r)
    print('Свежие брифы в папке: ' + (', '.join(briefs) if briefs else 'нет'))

    sname, stext = strong(ch)
    print(f'\n## 7. Сильные темы канала и правило партии (ТЕСТ-28, `Аналитика/{sname}`)')
    print(stext or 'файла сильных тем нет')

    bname, free, sample = batch(ch, n)
    print(f'\n## 8. Текущая партия {bname}: ненаписанных тем с номера {n} и дальше: {len(free)} (не «написан», «взята», «отложена»)')
    for f in free:
        print(f)
    print(f'\n### Образец формата: шапка и первая тема {bname}')
    print(sample)

    ch_list = changes(ch)
    print(f'\n## 9. ИЗМЕНЕНИЯ.md за 7 дней про этот канал и все каналы: {len(ch_list)} свежих записей (до 20, полностью в файле)')
    for e in ch_list:
        print('- ' + e)


if __name__ == '__main__':
    sys.exit(main())
