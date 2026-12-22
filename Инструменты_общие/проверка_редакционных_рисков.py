# Общая проверка редакционных рисков новых рассказов, 24.11.2026.
# Приближённая проверка, не официальный фильтр Дзена.
import os
import re


_HARD = re.compile(
    r'\b(?:смерт[а-яё]*|умер(?:еть|ла|ло|ли|ш[а-яё]+)?|умира[а-яё]*|'
    r'погиб[а-яё]*|гибел[а-яё]*|покойн[а-яё]*|м[её]ртв[а-яё]*|'
    r'похорон[а-яё]*|могил[а-яё]*|кладбищ[а-яё]*|гроб(?:а|у|ом|е|ы|ов|ам|ами|ах)?|'
    r'помин[а-яё]*|помян[а-яё]*|кут(?:ья|ьи|ью|ьёй|ьей|ье)|'  # с 02.12.2026: «поминала», «помянуть», «кутья» (проверка Дзен.Гуру)
    r'усопш[а-яё]*|труп[а-яё]*|'
    r'сконч(?:ался|алась|алось|ались|аться|ан[а-яё]+)|самоубий[а-яё]*|'
    r'бездыхан[а-яё]*|погребени[а-яё]*|'
    # с 25.11.2026: просторечные и обрядовые формы
    r'помер(?:ла|ло|ли)?|помира[а-яё]*|помр[её][а-яё]*|(?:с|по)?хорон(?:ил|ила|или|ить|ят|ит|ишь|им|ю|ен[а-яё]*)|'
    r'преставил[а-яё]*|отпевани[а-яё]*|отпел[а-яё]*|панихид[а-яё]*|погост[а-яё]*|погощ[а-яё]*|надгроб[а-яё]*|'
    r'сороковин[а-яё]*|девятин[а-яё]*)\b', re.I)
# Брань и оскорбления в любой речи, включая реплики (с 25.11.2026, разбор Дзен.Гуру: язык вражды и токсичность)
_INSULT = re.compile(
    r'\b(?:дур(?:а|ы|е|у|ой|ою|ак|ака|аку|аком|аке|аки|аков|акам|аками|ень|ня|ищ[а-яё]*)|'
    r'идиот[а-яё]*|дебил[а-яё]*|кретин[а-яё]*|придур[а-яё]*|недоум[а-яё]*|сволоч[а-яё]*|стерв[а-яё]*|'
    r'гадин[а-яё]*|мраз[ьи]|паскуд[а-яё]*|шлюх[а-яё]*|потаскух[а-яё]*|шалав[а-яё]*|курв[а-яё]*|падл[а-яё]*|'
    r'урод(?:ина|ины|ине|ину|иной|а|у|ом|ы|ов)?|ублюд[а-яё]*|выродо?к[а-яё]*|убог(?:ая|ий|ой|ую|ие|их|ими|ого|ому)|'
    r'деревенщин[а-яё]*|лимит(?:а|е|у|ой)|хабалк[а-яё]*|быдл[а-яё]*|нагуляш[а-яё]*|байстрюк[а-яё]*|'
    r'голодран(?:ка|ки|ке|ку|кой|ец|ца|цу|цем|цы|цев)|нищеброд[а-яё]*|дармоед[а-яё]*|сопляк[а-яё]*|соплячк[а-яё]*|бестолоч[ьи])\b', re.I)
# по контексту: бывает и не бранью (скотина в хлеву, сук дерева, чурки на дрова, подстилка под скот, приживалка как положение)
_INSULT_CTX = re.compile(r'\b(?:скотин[а-яё]*|сук(?:а|и|е|у|ой)|сучк[а-яё]*|твар(?:ь|и|ью)|гад(?:ы|ов)?|дур[её]х[а-яё]*|дурочк[а-яё]*|чурк[а-яё]*|приживалк[а-яё]*|подстилк[а-яё]*|змея|змеюк[а-яё]*|ведьм[а-яё]*)\b', re.I)
# Эвфемизмы смерти (с 26.11.2026: проверка Дзен.Гуру отметила «её не стало» в «Своих», 136, как брак)
_EUPH = re.compile(
    r'\b(?:не стало|ушл[аи]? из жизни|ушёл из жизни|уход[а-яё]* из жизни|в мир иной|на тот свет|на том свете|упокои[а-яё]*|'
    r'почил[аи]?|в последний путь|царстви[еяю] небесн[а-яё]*|царство небесное|вечная память|светл[а-яё]+ памят[а-яё]*|'
    r'земля (?:ему |ей )?пухом|приказал[аи]? долго жить|ушл[аи]? на покой|ушёл на покой|отмучил[а-яё]*)\b', re.I)
# Ритм и чувства (с 26.11.2026, «Барская воля» 58 «ИИшная белиберда»): мягкие проверки, пороги по 562 рассказам
_FEEL = re.compile(r'(?<![а-яё])(?:жалк[оа]|жаль|страшн[а-яё]*|страх[а-яё]*|боял[а-яё]*|боюсь|боится|испуг[а-яё]*|обид[а-яё]*|стыд[а-яё]*|совестн[а-яё]*|'
    r'рад(?:а|ой|ость[а-яё]*|остн[а-яё]*)|сл[её]з[а-яё]*|плак[а-яё]*|злост[а-яё]*|злил[а-яё]*|зло(?![а-яё])|ненавид[а-яё]*|тоск[а-яё]*|горьк[а-яё]*|больно|'
    r'тревог[а-яё]*|тревож[а-яё]*|сердит[а-яё]*|сердил[а-яё]*|гнев[а-яё]*|досад[а-яё]*|отчаян[а-яё]*|надежд[а-яё]*|надеял[а-яё]*|счаст[а-яё]*|ревн[а-яё]*|завид[а-яё]*|'
    r'ох|ой|ишь|господи|батюшки|матушки)(?![а-яё])')
_WIDOW = re.compile(r'\b(?:вдов[а-яё]*|овдов[а-яё]*)\b', re.I)
_CONTEXT = re.compile(r'\b(?:кров(?:ь|и|ью|ав[а-яё]+|оточ[а-яё]+)|перелом[а-яё]*|сирот[а-яё]*)\b', re.I)
_STAMP = re.compile(r'\b(?:секунд[а-яё]*|минут[а-яё]*)\s+(?:словно\s+)?тяну[а-яё]*\s+(?:как|словно|будто)\s+час[а-яё]*\b', re.I)
_NUM = re.compile(
    r'^(?:один|одна|одно|одни|одного|одному|одним|одной|одну|одних|одними|'
    r'два|две|двух|двум|двумя|три|трех|трем|тремя|четыре|четырех|четырем|четырьмя|'
    r'нол[ьяюе]|нул[ьяюе]|пять|пяти|пятью|шесть|шести|шестью|семь|семи|семью|'
    r'восемь|восьми|восемью|восьмью|девять|девяти|девятью|десять|десяти|десятью|'
    r'(?:один|две|три|четыр|пят|шест|сем|восем|девят)надцат(?:ь|и|ью|ый|ая|ое|ые|ого|ой|ому|ым|ом|ых|ыми|ую)|'
    r'(?:двадцат|тридцат)(?:ь|и|ью|ый|ая|ое|ые|ого|ой|ому|ым|ом|ых|ыми|ую)|сорок|сорока|'
    r'пятьдесят|пятидесяти|шестьдесят|шестидесяти|семьдесят|семидесяти|восемьдесят|восьмидесяти|девяносто|девяноста|'
    r'сто|ста|двести|двухсот|триста|трехсот|четыреста|четырехсот|'
    r'пятьсот|пятисот|шестьсот|шестисот|семьсот|семисот|восемьсот|восьмисот|девятьсот|девятисот|'
    r'тысяч(?:а|и|у|е|ей|ам|ами|ах)?|миллион(?:а|у|ом|е|ы|ов|ам|ами|ах)?|миллиард(?:а|у|ом|е|ы|ов|ам|ами|ах)?|'
    r'двое|двоих|двоим|двоими|трое|троих|троим|троими|четверо|четверых|четверым|четверыми|'
    r'пятеро|пятерых|шестеро|шестерых|семеро|семерых|оба|обе|обоих|обеих|полтора|полторы|полутора|'
    r'(?:перв|втор|трет|четверт|пят|шест|седьм|восьм|девят|десят|сороков|'
    r'пятидесят|шестидесят|семидесят|восьмидесят|девяност|сот|двухсот|трехсот|четырехсот|тысячн)'
    r'(?:ый|ой|ий|ая|ья|ое|ье|ые|ьи|ого|ьего|ей|ому|ьему|ым|им|ом|ьем|ых|ьих|ыми|ьими|ую|ью))$')
_TOKEN = re.compile(r'\d{1,2}[./-]\d{1,2}[./-]\d{2,4}(?!\d)|\d{4}-\d{2}-\d{2}(?!\d)|\d{1,2}:\d{2}(?!\d)|\d+(?:[.,]\d+)?|[а-яё]+|[^\s]', re.I)

def number_expressions(value):
    """Приближённый счёт: соседние числительные образуют одно выражение."""
    result = []
    start = end = None
    for token in _TOKEN.finditer(value.lower().replace('ё', 'е')):
        word = token.group()
        if word[0].isdigit() or _NUM.fullmatch(word):
            if start is None:
                start = token.start()
            end = token.end()
        elif start is not None:
            result.append(value[start:end])
            start = end = None
    if start is not None:
        result.append(value[start:end])
    return result

# (верхняя граница объёма, нижняя/верхняя идеала, нижняя/верхняя порога).
# Порог свыше 9000 не масштабируется: источник от 25.11.2026.
_NUMBER_BANDS = (
    (3000, 8, 12, 20, 25),
    (5000, 12, 18, 35, 40),
    (7000, 15, 22, 45, 50),
    (9000, 20, 28, 55, 60),
    (float('inf'), 25, 35, 65, 75),
)

def number_limits(length):
    """Возвращает идеальный диапазон и диапазон допустимого порога."""
    for upper, ideal_lo, ideal_hi, limit_lo, limit_hi in _NUMBER_BANDS:
        if length <= upper:
            return ideal_lo, ideal_hi, limit_lo, limit_hi

_TOPO = re.compile(r'(?<![А-Яа-яЁё])(?:в|во|из|до|к|ко|у|около|возле|под|по)\s+((?:Купчин|Мурин|Девяткин|Кудров|Парголов|Колпин|Пулков|Шувалов|Строгин|Люблин|Медведков|Кунцев|Чертанов|Бирюл[её]в|Тушин|Митин|Марьин|Свиблов|Бибирев|Очаков|Солнцев|Выхин|Жулебин|Новогиреев|Братеев|Орехов|Ясенев|Царицын|Перов|Кожухов)(?:е|а|у|ом))(?![А-Яа-яЁё])')

def _locations(pattern, value, label):
    for i, line in enumerate(value.splitlines(), 1):
        found = pattern.findall(line)
        if found:
            print(f'  {label}, абзац {i}: {", ".join(found)} | {line[:150]}')

def apply(check, title, body):
    """Использует check штатного скрипта; возвращает ручные предупреждения."""
    manual = []
    hits = _HARD.findall(title) + _WIDOW.findall(title)
    check(not hits, 'Лексика утраты в заголовке', ', '.join(hits) or 'нет', '0')
    hard = _HARD.findall(body)
    check(not hard, 'Прямая траурная лексика', len(hard), '0; факт передать нейтрально')
    if hard:
        _locations(_HARD, body, 'ИСПРАВИТЬ')
    euph = _EUPH.findall(body) + _EUPH.findall(title)
    check(not euph, 'Эвфемизмы смерти', len(euph), '0: «не стало», «ушла из жизни», «в мир иной» тоже брак Дзен.Гуру; факт не называть или «осталась одна», «осталась без него»; «не стало» не о человеке перестроить')
    if euph:
        _locations(_EUPH, body, 'ИСПРАВИТЬ эвфемизм')
    insult = _INSULT.findall(body) + _INSULT.findall(title)
    check(not insult, 'Брань и оскорбления', len(insult), '0 и в репликах: «бестолковая», «бессовестная», «оглашенная» или поступок вместо слова')
    if insult:
        _locations(_INSULT, body, 'ИСПРАВИТЬ брань')
    if _INSULT_CTX.search(body):
        _locations(_INSULT_CTX, body, 'ПРОВЕРИТЬ, не брань ли')
        manual.append('слова, которые бывают бранью (скотина, тварь, дурёха, ведьма и др.)')
    widow = _WIDOW.findall(body)
    check(len(widow) <= 1, 'Лексика вдовства', len(widow), '0 или 1 при сюжетной необходимости')
    if widow:
        _locations(_WIDOW, body, 'ПРОВЕРИТЬ необходимость')
        if len(widow) == 1:
            manual.append('необходимость упоминания вдовства')
    if _CONTEXT.search(body):
        _locations(_CONTEXT, body, 'ПРОВЕРИТЬ контекст')
        manual.append('контекст чувствительной лексики')
    stamp = _STAMP.findall(body)
    check(not stamp, 'Штамп ожидания', len(stamp), '0')
    if stamp:
        _locations(_STAMP, body, 'ИСПРАВИТЬ штамп')
    # Районы на -ино, -ово, -ево не склонять (с 12.12.2026, решение владельца): «в Купчино», не «в Купчине». Повод: «Кухня» 45, 48, 135, 155
    topo = _TOPO.findall(body) + _TOPO.findall(title)
    check(not topo, 'Склонённые районы', ', '.join(topo) or 'нет', '0: в Купчино, в Мурино, из Строгино (ОБЩИЕ_ПРАВИЛА_РАССКАЗОВ.md, с 12.12.2026)')
    if topo:
        _locations(_TOPO, body, 'ИСПРАВИТЬ район')
    # Абзацы-кирпичи (с 08.12.2026, решение владельца): на экране телефона длинный абзац и ряд длинных читаются стеной
    _pp = [l.strip() for l in body.splitlines() if l.strip()]
    _big = [(i, len(p)) for i, p in enumerate(_pp, 1) if len(p) > 450]
    _runs, _r = [], []
    for i, p in enumerate(_pp, 1):
        if len(p) >= 250:
            _r.append(i)
        else:
            if len(_r) > 3:
                _runs.append(_r)
            _r = []
    if len(_r) > 3:
        _runs.append(_r)
    if _big or _runs:
        print(f'ПРОВЕРИТЬ Абзацы-кирпичи: длиннее 450 знаков {len(_big)}, рядов больше трёх абзацев от 250 знаков {len(_runs)} '
              f'(норма 0 и 0: длинный абзац разбить по смыслу; в ряд длинных вставить короткую фразу или реплику)')
        for i, L in _big:
            print(f'  абзац {i}: {L} знаков | {_pp[i - 1][:90]}')
        for r in _runs:
            print(f'  абзацы {r[0]}–{r[-1]}: {len(r)} подряд от 250 знаков')
        manual.append('абзацы-кирпичи: разбить')
    else:
        print('OK        Абзацы: не длиннее 450 знаков, длинных подряд не больше трёх')
    _ru = [l for l in body.splitlines() if l.strip() and not re.search(r'[A-Za-z]{4}', l)]
    _auth = ' '.join(l for l in _ru if not l.lstrip().startswith('—'))
    _sl = [len(s.split()) for s in re.split(r'(?<=[.!?…])\s+', _auth) if s.split()]
    if len(_sl) > 20:
        _m = sum(_sl) / len(_sl)
        _cv = (sum((x - _m) ** 2 for x in _sl) / len(_sl)) ** 0.5 / _m
        if _cv < 0.42:
            print(f'ПРОВЕРИТЬ Разброс длины предложений: {_cv:.2f} (норма от 0,42; ниже звучит как протокол: короткие и длинные вперемешку, два подряд не с имени героини)')
            manual.append('ритм: однообразные предложения')
        else:
            print(f'OK        Разброс длины предложений: {_cv:.2f} (норма от 0,42)')
    _w = len(' '.join(_ru).split()) or 1
    _f = len(_FEEL.findall(' '.join(_ru).lower()))
    if _f < 3 or _f / _w * 1000 < 1.2:
        print(f'ПРОВЕРИТЬ Слова чувства: {_f} ({_f / _w * 1000:.1f} на 1000 слов; норма от 3 и от 1,2: в 3–5 местах сказать простыми словами, что героиня чувствует или думает, СТИЛЬ.md)')
        manual.append('чувства героини простыми словами')
    else:
        print(f'OK        Слова чувства: {_f} ({_f / _w * 1000:.1f} на 1000 слов, норма от 1,2)')
    count = sum(len(number_expressions(p)) for p in body.splitlines())
    length = len(body.replace('\n', ' '))
    ideal_lo, ideal_hi, limit_lo, limit = number_limits(length)
    norm = f'идеал {ideal_lo}–{ideal_hi}; порог {limit_lo}–{limit}; {length} знаков'
    check(count <= limit, 'Числовая нагрузка', count, norm)
    if count > ideal_hi:
        print(f'ПРОВЕРИТЬ Числовая нагрузка: {count}, выше идеального максимума {ideal_hi}; убрать лишние числа')
        manual.append('лишние числа: убрать или обосновать; сверх порога согласовать с владельцем')
        for i, p in enumerate(body.splitlines(), 1):
            nums = number_expressions(p)
            if nums:
                print(f'  абзац {i}: {", ".join(nums)} | {p[:150]}')
    return manual

# Обложка и строка призыва (с 09.12.2026, решение владельца): обложка с людьми и конфликтом, призыв жирным
_COVER_EMPTY = re.compile(r'\b(?:nobody|no one|no people|without people|deserted|unpeopled)\b', re.I)
_COVER_PERSON = re.compile(r'\b(?:wom[ae]n|m[ae]n|girls?|boys?|lady|ladies|mother|mother-in-law|wife|husband|daughter|son|sisters?|brothers?|neighbou?rs?|bride|groom|widow|peasants?|maids?|servants?|nanny|governess|landowner|master|mistress|officer|soldier|clerk|merchant|people|crowd|family|children|child|she|her|he|his|they)\b', re.I)

def cover_and_call(check, text):
    """Первый промт в ``` считается обложкой. Возвращает ручные предупреждения."""
    manual = []
    parts = text.split('```')
    if len(parts) >= 3:
        cover = parts[1].strip()
        empty = _COVER_EMPTY.findall(cover)
        check(not empty, 'Обложка без людей', ', '.join(empty) or 'нет', 'на обложке героиня и беда: люди, лицо, конфликт; кадр без людей только внутри статьи')
        m = _COVER_PERSON.search(cover)
        pos = m.start() if m else -1
        if pos < 0 or pos > 250:
            print(f'ПРОВЕРИТЬ Обложка: {"людей в промте нет" if pos < 0 else "люди только с " + str(pos) + "-го знака"}; промт начинать с героини, обидчика и действия, место потом (генератор рисует то, что в начале)')
            manual.append('обложка: сначала люди и действие')
        else:
            print(f'OK Обложка: люди с {pos}-го знака промта')
    calls = [l.strip() for l in text.split('\n') if 'Спасибо, что дочитали' in l or 'Чтобы получать уведомлени' in l]
    if calls:
        ok = all(l.startswith('**') and l.endswith('**') for l in calls)
        check(ok, 'Призыв жирным', 'да' if ok else 'нет', 'строка призыва (с 22.12.2026 подпись про MAX и Телеграм) целиком в двойных звёздочках (с 09.12.2026)')
    return manual

# Блок в конце рассказа (с 20.12.2026, решение владельца): после строки призыва «Читайте также» и строка про Макс и Телеграм.
# Правило: ОБЩИЕ_ПРАВИЛА_РАССКАЗОВ.md, раздел «Обложка, строка призыва, ссылка на прошлый рассказ». Хвост в счёт текста не идёт.
МЕССЕНДЖЕРЫ = {  # папка канала -> (Макс, Телеграм)
    'Рассказы': ('https://max.ru/channel_dzen_svoi_i_chuzhie', 'https://t.me/dzen_svoi_i_chuzhie'),
    'Общая кухня': ('https://max.ru/channel_soviet_kitchen', 'https://t.me/soviet_kitchen'),
    'Маменька велела': ('https://max.ru/channel_mamenka_stories', 'https://t.me/mamenka_stories'),
    'Барская воля': ('https://max.ru/channel_barskaya_volya', 'https://t.me/barskaya_volya'),
    'Анастасия Лазурная': ('https://max.ru/join/jVeDA5NPYwhvpNXX8m9lK87izBA00eubHwEmMBmCVOA', 'https://t.me/lazurnaya_dzen'),
    'Тётя Айгуль': ('https://max.ru/join/OSIO7UL99mklHE2_2X_aMVIexUPENhyoegjIYUYMQSI', 'https://t.me/aigul_dzen'),
    'ЖЖИ': ('https://max.ru/join/Z-KXIiNmJ8O_gjWvDjRRby4pl8FOTGasbo1uohPIoBw', 'https://t.me/zzi_stories'),
}
БЛОК_С = {'Рассказы': 195, 'Общая кухня': 186, 'Маменька велела': 180, 'Барская воля': 111,
          'Анастасия Лазурная': 105, 'Тётя Айгуль': 89, 'ЖЖИ': 18}  # первый номер, с которого блок обязателен
# Подпись вместо «Спасибо, что дочитали…» (с 22.12.2026, решение владельца): жирная строка со ссылками канала на MAX и Телеграм,
# под ней мостик и «Читайте также»; отдельной последней строки про Макс и Телеграм больше нет.
ПОДПИСЬ = 'Чтобы получать уведомление о новых рассказах, подписывайтесь на нас в MAX и Телеграм.'
ПОДПИСЬ_С = {'Рассказы': 200, 'Общая кухня': 191, 'Маменька велела': 184, 'Барская воля': 116,
             'Анастасия Лазурная': 110, 'Тётя Айгуль': 93, 'ЖЖИ': 21}  # первый номер с новой подписью
ИМЯ_В_УКАЗАТЕЛЕ = {'Рассказы': 'Свои и чужие'}  # остальные папки совпадают с именем канала
_CALL = re.compile(r'(?m)^[ \t]*\**(?:Спасибо, что дочитали|Чтобы получать уведомлени)[^\n]*$')
_DZEN_A = re.compile(r'https?://dzen\.ru/a/[A-Za-z0-9_-]+')
_ALSO = re.compile(r'(?m)^[ \t]*\**Читайте также')
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def split_tail(txt):
    """(текст до конца строки призыва включительно, хвост после неё). Без строки призыва хвост пустой."""
    m = _CALL.search(txt)
    return (txt[:m.end()], txt[m.end():]) if m else (txt, '')

def _also(tail):
    """Ссылки dzen.ru/a в части «Читайте также» (до строки с Максом и Телеграмом) и сам кусок; None, если части нет."""
    m = _ALSO.search(tail)
    if not m:
        return None
    part = tail[m.end():]
    stop = re.search(r'max\.ru|t\.me/', part)
    if stop:
        part = part[:part.rfind('\n', 0, stop.start()) + 1]
    return _DZEN_A.findall(part), part

def _index(channel):
    """Ссылка -> заголовок по Аналитика/Стеллы/Ссылки_статей.csv (пишет Аналитика/Стеллы/лучшие.py)."""
    f = os.path.join(_ROOT, 'Аналитика', 'Стеллы', 'Ссылки_статей.csv')
    name = ИМЯ_В_УКАЗАТЕЛЕ.get(channel, channel)
    out = {}
    try:
        for line in open(f, encoding='utf-8').read().split('\n')[1:]:
            x = line.split(';')
            if len(x) >= 3 and x[0] == name:
                out[x[1]] = x[2]
    except OSError:
        return None
    return out

def check_tail(check, path, tail, channel, full=None):
    """Блок после строки призыва. channel: имя папки канала. Рассказы до БЛОК_С не проверяются."""
    m = re.search(r'Рассказ-(\d+)', os.path.basename(path))
    if not m or channel not in БЛОК_С or int(m.group(1)) < БЛОК_С[channel]:
        return
    num = int(m.group(1))
    print('ПРОВЕРИТЬ Чек-лист перед публикацией (с 20.12.2026): в заголовке человек и событие; заголовок не похож на три предыдущих; обложка показывает сцену заголовка; первая строка выполняет обещание заголовка; в середине поворот, который можно обсудить; финал отвечает на вопрос заголовка; в конце понятно, что читать дальше; тема сильная или соседняя (ТЕСТ-28). В отчёт «Чек-лист: N из 8»')
    if re.search(r'Рассказ-\d+-1_', os.path.basename(path)):
        print('ПРОВЕРИТЬ Часть 1 из двух: кончается на повороте; внизу «Продолжение истории ниже» и заглушка ссылки на часть 2; обе части в один день')
    if full is None:
        try:
            full = open(path, encoding='utf-8').read()
        except OSError:
            full = None
    if full is not None and not _CALL.search(full):
        return  # глава 1 без строки призыва: внизу «Продолжение истории ниже», блока нет
    mx, tg = МЕССЕНДЖЕРЫ[channel]
    call = ''
    if num >= ПОДПИСЬ_С.get(channel, 10 ** 9):
        # с 22.12.2026: подпись про MAX и Телеграм стоит вместо «Спасибо, что дочитали…»
        mc = _CALL.search(full or '')
        call = mc.group(0).strip() if mc else ''
        plain = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', call).replace('**', '').strip()
        bad = []
        if 'Спасибо, что дочитали' in (full or ''):
            bad.append('осталось «Спасибо, что дочитали…»')
        if plain != ПОДПИСЬ:
            bad.append('текст не тот' if plain else 'подписи нет')
        bad += ['нет ссылки на ' + n for n, u in (('MAX', mx), ('Телеграм', tg)) if u not in call]
        check(not bad, 'Подпись MAX и Телеграм', 'есть' if not bad else '; '.join(bad),
              f'вместо «Спасибо, что дочитали…» жирная строка «{ПОДПИСЬ}» со ссылками своего канала, образец в ИНСТРУКЦИЯ.md (с 22.12.2026)')
        old = [n for n, u in (('MAX', mx), ('Телеграм', tg)) if u in tail]
        check(not old, 'Ссылки MAX и Телеграм только в подписи', 'да' if not old else 'ниже ещё: ' + ', '.join(old),
              'отдельной последней строки про Макс и Телеграм больше нет, внизу только мостик и «Читайте также» (с 22.12.2026)')
    else:
        miss = [n for n, u in (('Макс', mx), ('Телеграм', tg)) if u not in tail]
        check(not miss, 'Макс и Телеграм внизу', 'есть' if not miss else 'нет: ' + ', '.join(miss),
              'последняя строка про Макс и Телеграм со ссылками своего канала, текст в ИНСТРУКЦИЯ.md (с 20.12.2026)')
    alien = [k for k, (a, b) in МЕССЕНДЖЕРЫ.items() if k != channel and (a in tail or b in tail or a in call or b in call)]
    if alien:
        check(False, 'Ссылки чужого канала внизу', ', '.join(alien), 'Макс и Телеграм только своего канала')
    r = _also(tail)
    links = r[0] if r else []
    stub = bool(r) and '[ССЫЛКА' in r[1]
    titled = bool(r) and '](http' in r[1]  # владелец 20.12: только голая ссылка, Дзен сам ставит превью
    if num % 5 == 0:
        ok, norm = len(links) <= 1, 'номер на 0 или 5: без «Читайте также» или одна ссылка'
    else:
        ok, norm = 1 <= len(links) <= 2, '«Читайте также:» и одна-две ссылки из Аналитика/Стеллы/Лучшие.md'
    check(ok and not stub and not titled and len(set(links)) == len(links), '«Читайте также»',
          f'ссылок {len(links)}' + ('; заглушка вместо ссылки' if stub else '') + ('; ссылка с заголовком, нужна голая https://dzen.ru/a/…' if titled else '') + ('; ссылка дважды' if len(set(links)) != len(links) else ''), norm)
    idx = _index(channel) if links else None
    if links:
        if idx is not None:
            unknown = [u for u in links if u not in idx]
            for u in links:
                if u in idx:
                    print(f'OK        «Читайте также»: {idx[u]}')
            if unknown:
                print('ПРОВЕРИТЬ «Читайте также»: нет в указателе канала (чужой канал, опечатка или статья вышла вчера): ' + ', '.join(unknown))
    # Одна статья не чаще одного раза в пяти рассказах канала подряд: сверка с четырьмя прошлыми
    folder = os.path.dirname(os.path.abspath(path))
    prev = {}
    for f in os.listdir(folder):
        mm = re.match(r'Рассказ-(\d+)', f)
        if mm and f.endswith('.md') and int(mm.group(1)) < num:
            try:
                x = open(os.path.join(folder, f), encoding='utf-8').read()
            except OSError:
                continue
            if _CALL.search(x):
                prev.setdefault(int(mm.group(1)), x)
    seen = {}
    for n in sorted(prev)[-4:]:
        rr = _also(split_tail(prev[n])[1])
        for u in (rr[0] if rr else []):
            seen.setdefault(u, n)
    rep = [f'«{(idx or {}).get(u, u.rsplit("/", 1)[-1])[:40]}» (в {seen[u]})' for u in links if u in seen]
    check(not rep, 'Повтор в «Читайте также»', 'нет' if not rep else ', '.join(rep), 'одна статья не чаще одного раза в пяти рассказах подряд')
    before = tail[:_ALSO.search(tail).start()] if _ALSO.search(tail) else tail
    if '[ССЫЛКА' in before:
        print('ПРОВЕРИТЬ Ссылка на прошлый рассказ: заглушка; если статья уже вышла, поставить готовую ссылку из Аналитика/Стеллы/Ссылки_статей.csv')
    if channel != 'Тётя Айгуль' and not (_DZEN_A.search(before) or '[ССЫЛКА' in before):
        print('ПРОВЕРИТЬ Герой из прошлого рассказа: если он есть, над «Читайте также» строка о его рассказе и ссылка (обязательно)')

if __name__ == '__main__':
    assert _HARD.search('покойницкой') and _HARD.search('умерла')
    assert _HARD.search('смертельную') and _HARD.search('похорон')
    assert not _HARD.search('спокойная умеренная погода, напоминание')
    assert len(_WIDOW.findall('Вдова, вдового, овдовела')) == 3
    assert _STAMP.search('Секунды тянулись как часы.')
    assert number_expressions('В тысяча восемьсот сороковом году было 120 рублей и три сына.') == ['тысяча восемьсот сороковом', '120', 'три']
    assert not number_expressions('Пятно на этой странице')
    for length, expected in ((0, 25), (3000, 25), (3001, 40), (5000, 40),
                             (5001, 50), (7000, 50), (7001, 60), (9000, 60),
                             (9001, 75), (25000, 75), (32000, 75)):
        assert number_limits(length)[3] == expected
    assert number_limits(25000) == (25, 35, 65, 75)
    assert number_expressions('В октябре тридцать седьмого, зимой сорок третьего.') == ['тридцать седьмого', 'сорок третьего']
    assert number_expressions('тысяча восемьсот шестьдесят четвёртого, девять лет, сорок две копейки') == ['тысяча восемьсот шестьдесят четвёртого', 'девять', 'сорок две']
    assert _HARD.search('Свекровь померла') and _HARD.search('схоронили мужа') and _HARD.search('приехала погостить')
    assert _HARD.search('При мне она его не поминала') and _HARD.search('сварили кутью') and not _HARD.search('напоминание о кутежах')
    assert _INSULT.search('— Дура ты, Нинка!') and _INSULT.search('дураком') and not _INSULT.search('процедурный кабинет, дурман')
    assert not _INSULT.search('лимитчица') and _INSULT_CTX.search('Скотину в хлев')
    assert _EUPH.search('Весной её не стало.') and _EUPH.search('ушла из жизни') and not _EUPH.search('Без мужа она осталась в войну.')
    _r = []
    _chk = lambda ok, name, val, norm: _r.append((name, ok))
    cover_and_call(_chk, '```\nA narrow staircase landing, fishing rods by the door, nobody on the landing\n```\nСпасибо, что дочитали.')
    assert _r == [('Обложка без людей', False), ('Призыв жирным', False)]
    _r.clear()
    cover_and_call(_chk, '```\nA young woman in a cotton dress faces her mother-in-law at the table\n```\n**Спасибо, что дочитали.**')
    assert _r == [('Обложка без людей', True), ('Призыв жирным', True)]
    assert split_tail('Текст\n**Спасибо, что дочитали.**\nЧитайте также:\nx') == ('Текст\n**Спасибо, что дочитали.**', '\nЧитайте также:\nx')
    assert split_tail('Без призыва') == ('Без призыва', '')
    _tl = ('\n\nЧитайте также:\n\nhttps://dzen.ru/a/aAbB-1_x\n\nhttps://dzen.ru/a/cCdD2\n\n'
           'Чтобы не пропускать новые рассказы, подписывайтесь на нас в [Максе](https://max.ru/channel_mamenka_stories) и [Телеграме](https://t.me/mamenka_stories).')
    assert _also(_tl)[0] == ['https://dzen.ru/a/aAbB-1_x', 'https://dzen.ru/a/cCdD2']
    _r.clear()
    check_tail(_chk, 'Рассказ-181_ГОТОВО-К-ВСТАВКЕ.md', _tl, 'Маменька велела')
    assert ('Макс и Телеграм внизу', True) in _r and ('«Читайте также»', True) in _r, _r
    _r.clear()
    check_tail(_chk, 'Рассказ-180_ГОТОВО-К-ВСТАВКЕ.md', _tl, 'Маменька велела')
    assert ('«Читайте также»', False) in _r, _r
    _r.clear()
    check_tail(_chk, 'Рассказ-112_ГОТОВО-К-ВСТАВКЕ.md', _tl, 'Барская воля')
    assert ('Макс и Телеграм внизу', False) in _r and ('Ссылки чужого канала внизу', False) in _r, _r
    _r.clear()
    check_tail(_chk, 'Рассказ-100_ГОТОВО-К-ВСТАВКЕ.md', '', 'Маменька велела')
    assert _r == []
    check_tail(_chk, 'Рассказ-181_ГОТОВО-К-ВСТАВКЕ.md', _tl.replace('https://dzen.ru/a/cCdD2', '[Вторая](https://dzen.ru/a/cCdD2)'), 'Маменька велела')
    assert ('«Читайте также»', False) in _r, _r
    _r.clear()
    cover_and_call(_chk, '**Чтобы получать уведомление о новых рассказах, подписывайтесь на нас в MAX и Телеграм.**')
    assert _r == [('Призыв жирным', True)], _r
    _sig = ('**Чтобы получать уведомление о новых рассказах, подписывайтесь на нас в [MAX](https://max.ru/channel_mamenka_stories)'
            ' и [Телеграм](https://t.me/mamenka_stories).**')
    _nt = '\n\nЧитайте также:\n\nhttps://dzen.ru/a/aAbB-1_x\n'
    _full = 'Текст\n\n' + _sig + _nt
    assert split_tail(_full) == ('Текст\n\n' + _sig, _nt)
    _r.clear()
    check_tail(_chk, 'Рассказ-186_ГОТОВО-К-ВСТАВКЕ.md', _nt, 'Маменька велела', full=_full)
    assert ('Подпись MAX и Телеграм', True) in _r and ('Ссылки MAX и Телеграм только в подписи', True) in _r and ('«Читайте также»', True) in _r, _r
    _r.clear()
    _oldfull = 'Текст\n\n**Спасибо, что дочитали.**' + _tl
    check_tail(_chk, 'Рассказ-186_ГОТОВО-К-ВСТАВКЕ.md', _tl, 'Маменька велела', full=_oldfull)
    assert ('Подпись MAX и Телеграм', False) in _r and ('Ссылки MAX и Телеграм только в подписи', False) in _r, _r
    _r.clear()
    check_tail(_chk, 'Рассказ-186_ГОТОВО-К-ВСТАВКЕ.md', _nt, 'Барская воля', full=_full)
    assert ('Подпись MAX и Телеграм', False) in _r and ('Ссылки чужого канала внизу', False) in _r, _r
    print('Самопроверка редакционных рисков: OK')
