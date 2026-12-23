# Проверка имён главных героев (решение владельца 01.12.2026, СТИЛЬ.md «Имена по эпохе»).
# Нельзя: имя героини и главных героев (обидчик, муж, жених) как у главного героя
# в пятнадцати последних рассказах; то же сочетание имени и отчества у главного.
# Второстепенным имена повторять можно. Главный герой в старом рассказе: имя
# (или домашнее: Гаша, Луша) есть в его строке `Сюжеты_рассказов.md` или
# таблицы `00_НАЧНИ-ОТСЮДА.md`, либо встречается в тексте MAIN_MIN раз и больше.
# Запуск из папки канала ДО сохранения нового рассказа:
#   python3 Инструменты/проверка_имён.py Ксения Гордей "Гордей Лукич"
import sys, glob, re
MAIN_MIN = 8
files = glob.glob('Рассказ-*.md')
def num(f):
    return int(re.match(r'Рассказ-(\d+)', f).group(1))
last = sorted({num(f) for f in files})[-15:]
texts = {num(f): open(f, encoding='utf-8').read() for f in files if num(f) in last}
rows = {n: '' for n in last}
for reg in ('Сюжеты_рассказов.md', '00_НАЧНИ-ОТСЮДА.md'):
    for line in open(reg, encoding='utf-8'):
        m = re.match(r'\|\s*(\d+)\s*\|', line)
        if m and int(m.group(1)) in rows:
            rows[int(m.group(1))] += line
DIM = {'Авдотья': 'Дуня Дуняша', 'Анна': 'Нюра Нюша', 'Глафира': 'Глаша', 'Дарья': 'Даша',
       'Лукерья': 'Луша', 'Маланья': 'Малаша', 'Марья': 'Маша', 'Настасья': 'Настя',
       'Пелагея': 'Палаша', 'Степанида': 'Стеша', 'Татьяна': 'Таня', 'Ульяна': 'Уля',
       'Федосья': 'Феня', 'Агафья': 'Гаша', 'Катерина': 'Катя', 'Евдокия': 'Дуня Дуняша',
       'Аграфена': 'Груня Груша', 'Агриппина': 'Груня Груша', 'Ефросинья': 'Фрося',
       'Варвара': 'Варя', 'Ксения': 'Ксеня', 'Устинья': 'Устя', 'Любовь': 'Люба',
       'Надежда': 'Надя', 'Наталья': 'Наташа', 'Клавдия': 'Клаша', 'Иван': 'Ваня',
       'Филипп': 'Филька', 'Митрофан': 'Митрошка', 'Яков': 'Яшка', 'Алексей': 'Алёша',
       'Григорий': 'Гриша', 'Михаил': 'Миша', 'Василий': 'Вася', 'Егор': 'Егорка'}
def pat(n):
    if n.endswith('ия'): st, end = n[:-2], r'(?:ия|ии|ию|ией)'
    elif n.endswith(('а', 'я')): st, end = n[:-1], r'(?:а|я|ы|и|е|у|ю|ой|ою|ей|ею)'
    elif n.endswith(('й', 'ь')): st, end = n[:-1], r'(?:й|ь|я|ю|ем|е|и)'
    else: st, end = n, r'(?:|а|у|ом|е|ы)'
    return r'(?<![А-Яа-яЁё])' + re.escape(st) + end + r'(?![а-яё])'
print('Последние рассказы:', ', '.join(map(str, last)))
for arg in sys.argv[1:]:
    parts = arg.split()
    if len(parts) == 2:  # имя и отчество
        p = pat(parts[0]) + r'\s+' + re.escape(parts[1][:-2])
        hits = [n for n, t in texts.items() if re.search(p, t)]
        print(f'{arg}: ' + (f'сочетание было в {", ".join(map(str, hits))}, взять другое отчество' if hits else 'можно'))
        continue
    forms = [arg] + DIM.get(arg, '').split()
    cnt = {n: sum(len(re.findall(pat(x), t)) for x in forms) for n, t in texts.items()}
    main = sorted(n for n, c in cnt.items() if c >= MAIN_MIN or any(re.search(pat(x), rows[n]) for x in forms))
    minor = sorted(n for n, c in cnt.items() if c and n not in main)
    if main:
        print(f'{arg}: главный герой в {", ".join(map(str, main))}, для главных героев взять другое')
    else:
        print(f'{arg}: можно' + (f' (второстепенным мелькало в {", ".join(map(str, minor))})' if minor else ''))
