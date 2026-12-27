# Проверка рассказа канала «Общая кухня» по числам из ИНСТРУКЦИЯ.md и Формы_рассказов.md.
# Запуск: python3 проверка_рассказа.py Рассказ-40_ГОТОВО-К-ВСТАВКЕ.md [--форма повесть] [--глава]
import re, sys

if len(sys.argv) < 2:
    print('Укажите файл рассказа'); sys.exit(1)
path = sys.argv[1]
chapter = '--глава' in sys.argv

# Формы рассказа (с 30.10.2026): правила в Формы_рассказов.md. Без --форма проверяется классический рассказ.
# Запуск: python3 проверка_рассказа.py Рассказ-50_ГОТОВО-К-ВСТАВКЕ.md --форма повесть [--глава]
FORMS = {
    'рассказ':   dict(name='классический рассказ', lo=9000,  hi=12000, paras=(55, 80),  dia=(0.30, 0.50), first=False),
    'повесть':   dict(name='повесть в одной статье', lo=15000, hi=20000, paras=(90, 135), dia=(0.30, 0.50), first=False),
    'линии':     dict(name='две линии',            lo=15000, hi=25000, paras=(90, 165), dia=(0.30, 0.50), first=False),
    'хроника':   dict(name='тогда и сейчас: хроника', lo=9000, hi=18000, paras=(45, 120), dia=(0.15, 0.50), first=False),
    'перебивка': dict(name='тогда и сейчас: перебивка', lo=15000, hi=25000, paras=(90, 165), dia=(0.30, 0.50), first=False),
    'исповедь':  dict(name='исповедь, первое лицо', lo=15000, hi=20000, paras=(90, 135), dia=(0.30, 0.50), first=True),
    'глаза':     dict(name='глазами другого (разовый тест)', lo=12000, hi=18000, paras=(70, 120), dia=(0.30, 0.50), first=True),
    'ошиблась':  dict(name='ошиблась в человеке (разовый тест)', lo=9000, hi=20000, paras=(55, 135), dia=(0.30, 0.50), first=False),
    'длинная':   dict(name='длинная повесть (тест с 07.11.2026)', lo=24000, hi=32000, paras=(145, 215), dia=(0.30, 0.50), first=False),
}
form = 'рассказ'
for _i, _a in enumerate(sys.argv):
    if _a.startswith('--форма='):
        form = _a.split('=', 1)[1]
    elif _a == '--форма' and _i + 1 < len(sys.argv):
        form = sys.argv[_i + 1]
form = form.strip().lower()
if form not in FORMS:
    print('Неизвестная форма:', form, '| есть:', ', '.join(FORMS)); sys.exit(1)
P = FORMS[form]
print(f'Форма: {form} ({P["name"]})' + ('; глава' if chapter else ''))
t = open(path, encoding='utf-8').read()
# Блок в конце (с 20.12.2026, решение владельца): всё после строки призыва («Читайте также», Макс и Телеграм) в счёт текста не идёт, его проверяет check_tail
_mcall = re.search(r'(?m)^[ \t]*\**(?:Спасибо, что дочитали|Чтобы получать уведомлени)[^\n]*$', t)
t, _хвост = (t[:_mcall.end()], t[_mcall.end():]) if _mcall else (t, '')
# Разделитель частей (с 06.11.2026): в файле пишется \*\*\*, чтобы при копировании из просмотра Markdown остались звёздочки
_bare = sum(1 for l in t.split('\n') if l.strip() == '***')
t = '\n'.join('***' if l.strip() == r'\*\*\*' else l for l in t.split('\n'))

t2 = re.sub(r'\*\*\[.*?\]\*\*', '', t)
t2 = re.sub(r'```.*?```', '', t2, flags=re.S)
t2 = re.sub(r'Подпись: Изображение создано ИИ', '', t2)
lines = [l.strip() for l in t2.split('\n') if l.strip()]
service = ('Спасибо, что дочитали', 'Чтобы получать уведомлени', '**Чтобы получать уведомлени', 'Продолжение истории ниже', 'Начало истории здесь')
body = [l for l in lines[1:] if not l.lstrip('*').startswith(service)]
paras = [l for l in body if l not in ('***', 'ЭПИЛОГ')]
text = '\n'.join(paras)

sents = []
for p in paras:
    for x in re.split(r'(?<=[.!?…])\s+(?=[«А-ЯЁ]|— [А-ЯЁ])', p):
        x = x.strip('— ').strip()
        if x:
            sents.append(x)
wc = [len(re.findall(r'[А-Яа-яЁёA-Za-z0-9-]+', s)) for s in sents]

problems = []
def check(ok, label, value, norm):
    mark = 'OK        ' if ok else 'ИСПРАВИТЬ '
    print(f'{mark}{label}: {value} (норма {norm})')
    if not ok:
        problems.append(label)

check(_bare == 0, 'Разделитель частей', 'записан как \\*\\*\\*' if _bare == 0 else f'голых *** строк: {_bare}', 'в файле \\*\\*\\*, иначе при копировании из просмотра звёздочки пропадут')

# Общие редакционные риски (24.11.2026); модуль обязателен.
from pathlib import Path as _RiskPath
sys.path.insert(0, str(_RiskPath(__file__).resolve().parents[2] / 'Инструменты_общие'))
from проверка_редакционных_рисков import apply as _apply_editorial_risks, cover_and_call as _cover_and_call, check_tail as _check_tail, split_tail as _split_tail
_editorial_manual = _apply_editorial_risks(check, lines[0] if lines else '', text)
# Грамотность (с 26.12.2026, решение владельца): частые ошибки и слова не из словаря
from грамотность import проверить as _gramotnost
from пометка_байка import снять as _bez_baiki, проверить as _baika  # «(Байка) » в заголовке файла, владелец стирает её до выпуска
_gramotnost(check, t)

n = len(text)
lo, hi = (10000, 12000) if chapter else (P['lo'], P['hi'])
pl, ph = (55, 80) if chapter else P['paras']
# Объём (с 13.12.2026, решение владельца; все каналы, кроме ЖЖИ): от 10 000 знаков, потолка нет. Писать столько, сколько держит сюжет:
# длиннее лучше (минуты дочитывания), но без воды; дописывать ради объёма нельзя. Глава от своего минимума без потолка; рассказы идущих тестов (ТЕСТ-19/21) держат норму до конца диапазона, дальше правило включается само.
_t_len = bool(globals().get('_t19', False))
if _t_len:
    _lo_hard = 11000
    check(_lo_hard <= n <= hi, 'Знаков', n, f'{lo}–{hi}; от {_lo_hard} можно (норма идущего теста; после диапазона теста потолок снимается сам)')
elif chapter:
    _lo_hard = lo
    hi = max(hi, n)
    check(n >= lo, 'Знаков', n, f'глава от {lo}, потолка нет (с 25.12.2026, было от 8 500)')
else:
    _lo_hard = lo = 10000
    hi = max(hi, n)
    check(n >= 10000, 'Знаков', n, 'от 10 000, потолка нет (с 13.12.2026): длиннее лучше, если сюжет держит; воду не добирать')
if _t_len and _lo_hard <= n < lo:
    print(f'ПРОВЕРИТЬ Объём {n} ниже ориентира {lo}: воду не добирать (описания, пересказ, повтор чувств); дописывать, только если есть новый шаг конфликта, сценой с репликами')
if n < lo:
    pl = int(pl * n / lo)
if not _t_len and n > (12000 if chapter else P['hi']):
    ph = max(ph, int(ph * n / (12000 if chapter else P['hi'])))
check(pl <= len(paras) <= ph, 'Абзацев', len(paras), f'{pl}–{ph}')
dia = [p for p in paras if p.startswith('—')]
share = len(dia) / len(paras) if paras else 0
dl, dh = P['dia']
check(dl <= share <= dh, 'Абзацев-реплик', f'{share:.0%}', f'{dl*100:.0f}–{dh*100:.0f}%')
_FIRST = {'я', 'мне', 'меня', 'мной', 'мною', 'мой', 'моя', 'моё', 'мое', 'мои', 'мою', 'моего', 'моей', 'моих', 'моим', 'моими', 'моему', 'моём', 'моем'}
_nar = [p for p in paras if not p.startswith('—') and not p.startswith(('*', '_'))]
_w = re.findall(r'[а-яё]+', ' '.join(_nar).lower())
fp = sum(1 for x in _w if x in _FIRST) * 100 / max(1, len(_w))
if P['first']:
    check(fp >= 1.5, '«Я» рассказчицы в повествовании', f'{fp:.1f} на 100 слов', 'не меньше 1,5: форма от первого лица')
else:
    check(fp <= 1.0, '«Я» в повествовании', f'{fp:.1f} на 100 слов', 'третье лицо: «я» только в репликах и письмах')
avg = sum(wc) / len(wc) if wc else 0
check(7.5 <= avg <= 9.5, 'Слов в предложении', round(avg, 2), '8–9, допустимо 7,5–9,5')
longs = sum(1 for w in wc if w >= 11) / len(wc) if wc else 0
check(longs <= 0.30, 'Длинных предложений (11+ слов)', f'{longs:.0%}', 'не больше 30%')

runs = []
i = 0
while i < len(wc):
    if wc[i] <= 5:
        j = i
        while j < len(wc) and wc[j] <= 5: j += 1
        if j - i >= 4: runs.append(f'коротких подряд {j-i}: ' + ' | '.join(sents[i:j]))
        i = j
    elif wc[i] >= 11:
        j = i
        while j < len(wc) and wc[j] >= 11: j += 1
        if j - i >= 3: runs.append(f'длинных подряд {j-i}: ' + ' | '.join(s[:50] for s in sents[i:j]))
        i = j
    else:
        i += 1
check(not runs, 'Серии предложений', 'нет' if not runs else len(runs), 'не больше 3 коротких и 2 длинных подряд')
for r in runs: print('    ', r)

dash = [p[:80] for p in paras if not p.startswith('—') and '—' in p]
check(not dash, 'Тире в авторском тексте', 'нет' if not dash else len(dash), 'только в репликах')
for d in dash: print('    ', d)
from строки_времени import проверить as _stroki_god, строка_времени as _stroka_god  # с 23.12.2026: год цифрами в строках места и времени
digits = re.findall(r'\d+', '\n'.join(p for p in paras if not _stroka_god(p)))
check(not digits, 'Цифры в тексте', 'нет' if not digits else digits, 'числа словами, цифры только в документах')
_god, _god_bad = _stroki_god(path, paras)
if _god: check(not _god_bad, 'Год в строках места и времени', 'цифрами или старый рассказ' if not _god_bad else '; '.join(_god_bad), 'четырьмя цифрами: «*Охта, сентябрь 1967 года*»')
check('"' not in text, 'Прямые кавычки', 'нет' if '"' not in text else 'есть', 'только «ёлочки»')

stamps = ['однако', 'является', 'данный', 'стоит отметить', 'ком в горле', 'время словно остановилось',
          'сердце', 'слеза', 'слёзы', 'повисла тишина', 'мир рухнул', 'внутри всё оборвалось', 'с замиранием']
found = [w for w in stamps if w in text.lower()]
if re.search(r'(?<![а-яё])затем(?![а-яё])', text.lower()): found.append('затем')
# ИИ-жест «открыл рот и закрыл» (с 07.11.2026): читатели узнают по нему текст ИИ, комментарий к «Своим», 88
if re.search(r'(?<![а-яё])(открыл[аи]?|раскрыл[аи]?|разинул[аи]?|открыв)\s+рот', text.lower()): found.append('открыл рот')
check(not found, 'Штампы', 'нет' if not found else ', '.join(found), 'заменить действием или деталью')
# Немые реакции (с 07.11.2026): «долго молчал», «ничего не ответила», «поджала губы» и т. п. не больше двух на рассказ
# (в формах от двадцати тысяч знаков трёх), одна и та же не дважды; остальные заменить действием или деталью
_SILENT = {'долго молчал': r'долго молчал', 'помолчал': r'(?<![а-яё])помолчал', 'ничего не ответил': r'ничего не ответил',
           'ничего не сказал': r'ничего не сказал', 'поджал губы': r'поджал[аи]? губы', 'не поднимая глаз': r'не поднимая глаз'}
_sl = {k: len(re.findall(v, text.lower())) for k, v in _SILENT.items()}
_sl = {k: v for k, v in _sl.items() if v}
_slmax = 3 if len(text) > 20000 else 2
check(sum(_sl.values()) <= _slmax and all(v == 1 for v in _sl.values()), 'Немые реакции',
      ', '.join(f'{k} {v}' for k, v in _sl.items()) or 'нет',
      f'не больше {_slmax} на рассказ, одна фраза не дважды; остальные заменить действием или деталью')

need = ['Подпись: Изображение создано ИИ', 'wide 16:9 aspect ratio']
first_chapter = chapter and '. Глава 2' not in t.split('\n')[0]
if first_chapter:
    need.append('Продолжение истории ниже')
else:
    if 'Чтобы получать уведомлени' not in t:  # с 22.12.2026 вместо призыва подпись про MAX и Телеграм, её проверяет check_tail
        need.append('Спасибо, что дочитали. Если история тронула, поставьте лайк и подпишитесь на канал: здесь каждый день новые истории нашей кухни.')
plain = t.replace('**', '')
miss = [x[:40] for x in need if x not in plain]
check(not miss, 'Обязательные строки', 'все на месте' if not miss else miss, 'подписи к картинкам; строка призыва, а в главе 1 строка «Продолжение истории ниже»')
_cover_and_call(check, t)
_check_tail(check, path, _хвост, _RiskPath(__file__).resolve().parents[1].name)
check(t.count('```') == 4, 'Промтов к картинкам', t.count('```') // 2, '2 (с 27.11.2026: обложка и одна иллюстрация)')


# Против шаблона (с 26.10.2026): строка ЭПИЛОГ (с 31.10.2026 не чаще одного из трёх), зачин «Было это…», финал-реликвия в сравнении с тремя прошлыми рассказами папки
import os, glob
def _num(fn):
    m = re.search(r'Рассказ-(\d+)(?:-(\d))?_', os.path.basename(fn))
    return (int(m.group(1)), int(m.group(2) or 0)) if m else None
def _paras(txt):
    x = re.sub(r'\*\*\[.*?\]\*\*', '', _split_tail(txt)[0])
    x = re.sub(r'```.*?```', '', x, flags=re.S)
    x = x.replace('Подпись: Изображение создано ИИ', '').replace('**', '')
    ls = [l.strip() for l in x.split('\n') if l.strip()]
    return [l for l in ls[1:] if not l.startswith(service) and l not in ('***', r'\*\*\*', 'ЭПИЛОГ')]
_RELIC = re.compile(r'до сих пор|так и (висит|висят|лежит|лежат|стоит|хранится)|хранит|хранится|берегла|бережёт|висит у|висят у|лежит у|лежат у|под стеклом|в рамке', re.I)
def _bylo(p): return bool(re.search(r'(^|[\s«])Было это', ' '.join(p[:8])))
def _relic(p): return bool(p) and bool(_RELIC.search(p[-1]))
cur = _num(path)
_epi = lambda txt: 'ЭПИЛОГ' in [l.strip().strip('*').strip() for l in txt.split('\n')]
if cur:
    folder = os.path.dirname(os.path.abspath(path))
    files = {}
    for f in glob.glob(os.path.join(folder, 'Рассказ-*_ГОТОВО-К-ВСТАВКЕ.md')):
        n = _num(f)
        if n and n[0] < cur[0]:
            files.setdefault(n[0], {})[n[1]] = f
    prev = sorted(files)[-3:]
    def _get(num, kind):
        d = files[num]
        f = d.get(0) or (d.get(1) if kind == 'zachin' else d.get(2))
        return _paras(open(f, encoding='utf-8').read()) if f else None
    mine = _paras(t)
    if cur[1] != 2:
        prev2 = [_get(n, 'zachin') for n in prev[-2:]]
        bad = _bylo(mine) and any(p and _bylo(p) for p in prev2)
        check(not bad, 'Зачин «Было это…»', 'повтор' if bad else 'нет повтора', 'не чаще одного рассказа из трёх')
    if cur[1] != 1:  # строка «ЭПИЛОГ» (с 31.10.2026): можно, но не чаще одного рассказа из трёх
        prevE = []
        for n in prev[-2:]:
            f = files[n].get(0) or files[n].get(2)
            if f: prevE.append(open(f, encoding='utf-8').read())
        bad = _epi(t) and any(_epi(x) for x in prevE)
        check(not bad, 'Строка «ЭПИЛОГ»', 'повтор' if bad else ('есть' if _epi(t) else 'нет'), 'можно, но не чаще одного рассказа из трёх (с 31.10.2026)')
    if cur[1] != 1:
        prev3 = [_get(n, 'final') for n in prev]
        bad = _relic(mine) and any(p and _relic(p) for p in prev3)
        check(not bad, 'Финал-вещь', 'повтор' if bad else 'нет повтора', 'вещь-реликвия в последнем абзаце не чаще одного рассказа из четырёх')

# Л14 (с 30.10.2026): второстепенный герой мелькнул и вернулся через 5 000+ знаков. Скрипт только подсказывает,
# где проверить: если в той же фразе не напомнено, кто он, и напоминание уместно, добавить одну-две приметы.
_GAP = 5000
_END = ('ыми', 'ими', 'ами', 'ями', 'ому', 'ему', 'ого', 'его', 'ой', 'ей', 'ым', 'им', 'ом', 'ем', 'ам', 'ям', 'ах', 'ях', 'ых', 'их',
        'у', 'ю', 'а', 'я', 'ы', 'и', 'е')
def _stem(w):
    w = w.lower().replace('ё', 'е')
    for e in _END:
        if w.endswith(e) and len(w) - len(e) >= 2:
            w = w[:-len(e)]; break
    return w.rstrip('ьй')
_NOTNAME = ('бог', 'господ', 'христ', 'богородиц', 'пасх', 'рождеств', 'крещен', 'троиц', 'покров', 'маслен', 'велик', 'пост', 'светл', 'красн', 'горк',
            'спас', 'восьм', 'петров', 'ильин', 'никол', 'благовещ', 'вознесен', 'успен', 'новый', 'нового', 'новом', 'первомай', 'октябр', 'побед',
            'ключ', 'заречь', 'ольхов', 'ольшанк', 'покровск', 'москв', 'ленинград', 'росси', 'волг', 'сибир', 'урал', 'кавказ', 'крым', 'петербург',
            'киев', 'казан', 'саратов', 'пенз', 'берлин', 'германи', 'ведомост', 'губернск', 'правд', 'известия', 'советск', 'союз', 'ссср', 'родин')
_ROLE = re.compile(r'(майор|дяд|тет|нян|предводител|председател|судь|старост|свекров|свекр|золовк|девер|невестк|снох|сосед|бригадир|учител|фельдшер|доктор|врач|'
                   r'батюшк|поп|барин|барын|барышн|купец|купц|купчих|приказчик|исправник|управляющ|инспектор|директор|парторг|агроном|почтальон|кум|крестн|'
                   r'внук|внучк|брат|сестр|отец|отц|мать|матер|муж|жен|вдов|шофер|тракторист|кладовщик|счетовод|продавщиц|завмаг|лесник|пастух|кузнец|мельник|конюх|'
                   r'повитух|сын|доч|зят|тест|тещ|племянни|падчериц|пасын|мачех|отчим|мельничих|стар|помещиц|полковниц|генеральш|дворнич|портних|почтмейстер|ротмистр|штабс|кухарк|горничн|ключниц|экономк|гувернантк|сват|кучер|'
                   r'бабк|бабушк|дед|товарищ|друг|подруг|заседател|офицер|полковник|генерал|капитан|поручик|денщик|солдат|унтер|писар|урядник|лавочник|'
                   r'мастер|начальник|комендант|вахтер|дворник|секретар|милиционер|участков|следовател|адвокат|нотариус|паренек|девк|девушк|парн|мальчишк|старик|старух)')
_REMIND = re.compile(r'тот самый|та самая|того самого|той самой|тому самому|те самые|тех самых|та, что|тот, что|той, что|того, что|тому, что|которого|которая|который|которой|которую', re.I)
_ent = {}
_places = set()
_PLACE_PREP = {'в', 'во', 'из', 'под', 'через', 'до', 'по', 'за'}
_PLACE_NEXT = ('проспект', 'улиц', 'переул', 'бульвар', 'площад', 'шоссе', 'район', 'завод', 'фабрик', 'речк', 'рек', 'вокзал', 'мост', 'остров', 'лини', 'набережн', 'базар', 'ярмарк', 'рын', 'монастыр', 'церк', 'собор', 'станци', 'пристан', 'слобод', 'январ', 'феврал', 'март', 'апрел', 'мая', 'июн', 'июл', 'август', 'сентябр', 'октябр', 'ноябр', 'декабр', 'губерни', 'уезд', 'волост', 'област', 'край', 'кра', 'дорог')
def _find(s):
    while _ent.get(s, s) != s: s = _ent[s]
    return s
_toks = []
_pos = 0
for p in paras:
    italic = p.startswith(('*', '_'))
    for m in re.finditer(r'[А-ЯЁ][а-яё]{2,}', p):
        w = m.group()
        if w.lower().replace('ё', 'е').startswith(_NOTNAME):
            continue
        before = p[:m.start()].rstrip(' *_')
        initial = not before or before[-1] in '.!?…—«(:'
        quoted = italic or p[:m.start()].count('«') > p[:m.start()].count('»')
        prev2 = re.findall(r'[А-Яа-яЁё]+', p[:m.start()])[-1:]
        nxt = re.match(r'\s+([а-яё]+)', p[m.end():])
        place = (bool(prev2) and (prev2[0] in _PLACE_PREP or (prev2[0] == 'на' and re.search(r'(е|ой|ом|ах|ях)$', w))))
        place = place or bool(nxt and nxt.group(1).startswith(_PLACE_NEXT))
        if place:
            _places.add(_stem(w)); continue
        vocative = p.startswith('—') and bool(re.match(r'[,!?]', p[m.end():m.end() + 1])) and before[-1:] in (',', '—', '')
        _toks.append(dict(s=_stem(w), at=_pos + m.start(), initial=initial, skip=quoted or vocative, p=p, a=m.start(), b=m.end()))
    _pos += len(p) + 1
_names = {t['s'] for t in _toks if not t['initial']}
_toks = [t for t in _toks if t['s'] in _names or any(t['s'].endswith(x) and t['s'][:-2] in _names for x in ('ин', 'ын', 'ов', 'ев'))]
for t in _toks:  # притяжательные: Катин, Олиной, Фёдоров → Катя, Оля, Фёдор
    for suf in ('ин', 'ын', 'ов', 'ев'):
        if t['s'].endswith(suf) and t['s'][:-2] in _names:
            t['s'] = t['s'][:-2]
for x, y in zip(_toks, _toks[1:]):  # Матрёна Ивановна, Виктор Андреевич Мерцалов: один человек
    if x['p'] is y['p'] and re.fullmatch(r'\s+', x['p'][x['b']:y['a']]):
        _ent[_find(y['s'])] = _find(x['s'])
_toks = [t for t in _toks if t['s'] not in _places]
_st = sorted({t['s'] for t in _toks}, key=len)
for i, x in enumerate(_st):
    for y in _st[i + 1:]:
        if len(x) >= 4 and y.startswith(x):
            _ent[_find(y)] = _find(x)
_occ = {}
_last = None
for t in _toks:  # имя, отчество и фамилия подряд считаются одним упоминанием
    e = _find(t['s'])
    if not (_last and _last['p'] is t['p'] and _find(_last['s']) == e and re.fullmatch(r'\s+', t['p'][_last['b']:t['a']])):
        _occ.setdefault(e, []).append(t)
    _last = t
_late = []
for s, occ in _occ.items():
    if all(o['initial'] for o in occ) and s not in _names:
        continue
    for k in range(1, min(len(occ), 3)):
        cur_t, prev_t = occ[k], occ[k - 1]
        if cur_t['at'] - prev_t['at'] < _GAP or cur_t['skip'] or cur_t['p'].startswith('—'):
            continue
        p, a, b = cur_t['p'], cur_t['a'], cur_t['b']
        sent_a = max(p.rfind('. ', 0, a), p.rfind('! ', 0, a), p.rfind('? ', 0, a), p.rfind('— ', 0, a)) + 1
        ends = [x for x in (p.find('. ', b), p.find('! ', b), p.find('? ', b)) if x >= 0]
        sent = p[sent_a:(min(ends) + 1 if ends else len(p))].strip(' —')
        prev_w = re.findall(r'[А-Яа-яЁё]+', p[:a])[-1:]
        if prev_w and prev_w[0][0].isupper() and _stem(prev_w[0]) not in _names:  # «Бабка Липа», «Купчиха Сысоева»
            prev_w = [prev_w[0].lower()]
        tail = re.match(r'(\s+[А-ЯЁ][а-яё]+)*', p[b:]).group()
        reminded = (bool(re.match(r',\s*[А-Яа-яЁё]', p[b + len(tail):])) or bool(prev_w and _ROLE.match(prev_w[0].lower().replace('ё', 'е')))
                    or bool(_REMIND.search(sent)))
        if not reminded:
            _late.append(f'{p[a:b]}{tail} (перерыв {(cur_t["at"] - prev_t["at"]) // 1000} тыс. знаков): {sent[:110]}')
        break
_mark = 'OK        ' if not _late else 'ПРОВЕРИТЬ '
print(f'{_mark}Напоминание о вернувшемся герое (Л14): {"нет пропусков" if not _late else len(_late)} '
      f'(норма второстепенный герой через 5 000+ знаков: в той же фразе кто он, «Мерцалову, папенькиному товарищу»; если уместно)')
for x in _late: print('    ', x)

# Имена (с 30.10.2026, СТИЛЬ.md «Имена по эпохе»): тяжёлых имён нет, редких не больше RARE_MAX на рассказ
HEAVY = ('Клеопатра Пульхерия Олимпиада Евлампия Фелицата Евпраксия Агафоклея Секлетинья Секлетея Евлалия Соломонида Юлиания Ксаверия Агапея '
         'Манефа Феврония Голиндуха Епистимия Платонида Евстолия Конкордия Сосипатра Мелитина Даздраперма '
         'Пафнутий Евсевий Савватий Маврикий Виссарион Нифонт Мефодий Ипатий Евстратий Варсонофий Ферапонт Феоктист Дормидонт Мардарий '
         'Евтихий Акакий Зосима Онуфрий Варлаам Агапит Мисаил Иоанникий Пантелеймон').split()
RARE = ('Калерия Изольда Нинель Элеонора Вилен Владлен Марлен Октябрина Сталина Ревмира Эра Ираида Серафима Ангелина Аглая Агриппина Ефросинья Евсей Федора Феодосия Капитолина Василиса Эмма Эльза Леокадия Виринея Харитина Стефанида Улита Лукерья Августа Иветта Модест Венедикт Гурий Харитон Васса Ядвига Эвелина Марианна Ванда Илона Домника Домна Феликс Назар Елисей Ерофей Аким Никифор Евграф Аристарх Поликсена Ариадна Антонида Нонна').split()
RARE_MAX = 1
def _forms(n):
    if n.endswith('ия'): return n[:-2], r'(?:ия|ии|ию|ией|иею)'
    if n.endswith(('а', 'я')): return n[:-1], r'(?:а|я|ы|и|е|у|ю|ой|ою|ей|ею)'
    if n.endswith(('й', 'ь')): return n[:-1], r'(?:й|ь|я|ю|ем|е|и)'
    return n, r'(?:|а|у|ом|е|ы)'
def _found(names, patronymic=False):
    out = []
    for n in names:
        st, end = _forms(n)
        pat = st + end
        if patronymic:
            pat = '(?:' + pat + '|' + st + r'(?:ович|овна|евич|евна|ьевич|ьевна|ич|ична))'
        if re.search(r'(?<![А-Яа-яЁё])' + pat + r'(?![а-яё])', text):
            out.append(n)
    return out
_heavy = _found(HEAVY, patronymic=True)
check(not _heavy, 'Тяжёлые имена', 'нет' if not _heavy else ', '.join(_heavy), 'заменить простым именем поколения: СТИЛЬ.md, «Имена по эпохе»')
# Сниженная лексика Дзена (с 20.11.2026, решение владельца): имя «Параша» и «параша» в тексте ограничивают показ
_parasha = re.findall(r'(?<![А-Яа-яЁё])[Пп]араш(?!ют)[а-яё]*', text)
check(not _parasha, 'Имя «Параша»', 'нет' if not _parasha else f'{len(_parasha)} раз', 'не брать: Дзен ставит «Сниженная лексика» и показывает только подписчикам; полное «Прасковья» или другое имя')
_rare = _found(RARE)
check(len(_rare) <= RARE_MAX, 'Редких имён', f'{len(_rare)}' + (f' ({", ".join(_rare)})' if _rare else ''), f'не больше {RARE_MAX} на рассказ')

# Одно место на картинках (с 31.10.2026): если две картинки в одном помещении, паспорт места повторяется дословно
import difflib
_pr = [re.sub(r'\s+', ' ', x).strip() for x in re.findall(r'```(.*?)```', open(path, encoding='utf-8').read(), flags=re.S)]
_pr = [x.replace('wide 16:9 aspect ratio', '').strip() for x in _pr]
if len(_pr) >= 2:
    _suf = os.path.commonprefix([x[::-1] for x in _pr])[::-1]
    _core = [x[:len(x) - len(_suf)] for x in _pr]
    _ROOM = ('kitchen', 'izba', 'hut', 'room', 'parlour', 'parlor', 'chamber', 'corridor', 'hallway', 'courtyard', 'dormitory', 'barrack', 'office')
    _same = []
    for i in range(len(_core)):
        for j in range(i + 1, len(_core)):
            a, b = _core[i].lower(), _core[j].lower()
            if any(w in a and w in b for w in _ROOM):
                m = difflib.SequenceMatcher(None, a, b, autojunk=False).find_longest_match(0, len(a), 0, len(b))
                if m.size < 60:
                    _same.append(f'картинки {i + 1} и {j + 1}: общее место, а общего описания нет')
    _mark = 'OK        ' if not _same else 'ПРОВЕРИТЬ '
    print(f'{_mark}Одно место на картинках: {"паспорт места повторён или места разные" if not _same else len(_same)} (норма если место одно, его описание дословно одинаково во всех промтах)')
    for x in _same: print('    ', x)

# ТЕСТ-26 «историческая карточка» (с 17.12.2026, решение владельца, бриф ТЕСТ-26_Историческая-карточка_2026-12-17.md):
# с рассказа 180 обложка и иллюстрация старой цветной фотографией в сепии вместо живописи и ТЕСТ-25,
# текст на обложке (реплика 2–4 слова и год) у номеров с остатком 1 или 2 от деления на 4 (уточнено 17.12); заголовок короткий с приметой эпохи, год у нечётных
TEST26_FROM = 180
# С рассказа 190 картинки снова спокойной живописью без текста (с 23.12.2026, решение владельца); от ТЕСТ-26 остался заголовок
PAINT_FROM = 190
# ТЕСТ-29 «Темы Гуру» (с 22.12.2026, решение владельца, бриф ТЕСТ-29_Темы-Гуру_2026-12-22.md): рассказы 194–213 парами в один день.
# У рассказов Гуру заголовок дословно отсюда, правила ТЕСТ-26 о заголовке на них не действуют; None: тема ещё не пришла.
TEST29_GURU = {
    194: 'Как я забрала чемодан с фотографиями у сестры мужа, которая говорила, что его выбросили',
    197: 'Почему в семье из Костромы сберкнижку отдавали только старшей дочери',
    198: 'Свекровь Антонина снова приехала с мешком картошки и новым планом на мою кухню',
    201: 'Ночной разговор на лестничной клетке, после которого муж впервые назвал тёщу по имени',
    202: 'Бабушка Нина снова открыла свой ящик с крышками и нашла счёт от 1978 года',
    205: 'Записала, сколько раз свекровь за месяц заходила в нашу комнату без стука',
    206: 'Фотоаппарат «Зенит», который муж унёс из дома и не вернул за двадцать лет',
    209: 'Один разговор в коридоре, после которого отчим признал чужую дочь своей при соседях',
    210: 'Записи о том, кто из родни на самом деле отдавал долги за свадьбу в семьдесят пятом',
    213: 'Что я делала, когда деверь заложил мамины часы в ломбарде в 1978 году',
}
TEST29_PAIR = (195, 196, 199, 200, 203, 204, 207, 208, 211, 212)
def _cover_text(n): return n % 4 in (1, 2)  # реплика и год на обложке, только 180–189
def _cover_note(n): return 'живопись' if n >= PAINT_FROM else 'сепия, ' + ('реплика и год' if _cover_text(n) else 'без текста')
_n26 = _num(path)
_t26 = bool(_n26) and _n26[0] >= TEST26_FROM
_low = ' '.join(_pr).lower()
_YR = r'the year "?1[89]\d\d"?'
if _t26 and _n26[0] >= PAINT_FROM:
    _ok = bool(_pr) and all('soviet genre painting' in x.lower() and 'oil on canvas' in x.lower() for x in _pr)
    check(_ok, 'Живопись в промтах', 'во всех промтах' if _ok else 'не во всех промтах', 'с рассказа 190 строка стиля из СТИЛЬ.md: Soviet genre painting of the …, oil on canvas, visible brushwork, muted … palette, no text')
    _sep = [w for w in ('sepia', 'colour photograph', 'color photograph', 'film grain', 'worn edges') if w in _low]
    check(not _sep, 'Сепия и фотография в промтах', 'нет' if not _sep else ', '.join(_sep), 'с рассказа 190 живопись, сепия закрыта 23.12.2026')
    _calm = bool(_pr) and all(re.search(r'\bmuted\b[^,]*\bpalette\b', x.lower()) for x in _pr) and 'bright vivid' not in _low
    check(_calm, 'Спокойная палитра', 'во всех промтах' if _calm else 'нет', 'muted … palette, без bright vivid')
    _txt = [i + 1 for i, x in enumerate(_pr) if re.search(_YR, x) or re.search(r'"[А-ЯЁа-яё][^"]*"', x) or 'no text' not in x.lower()]
    check(not _txt, 'Текст на картинках', 'нет' if not _txt else f'промты {_txt}', 'ни реплики, ни года, в строке стиля no text')
elif _t26:
    _photo = bool(_pr) and all('sepia' in x.lower() and 'photograph' in x.lower() for x in _pr)
    check(_photo, 'Сепия-фото (ТЕСТ-26)', 'во всех промтах' if _photo else 'не во всех промтах', 'строка стиля из брифа ТЕСТ-26: old Soviet colour photograph ..., sepia toned')
    _paint = [w for w in ('oil on canvas', 'genre painting', 'brushwork') if w in _low]
    check(not _paint, 'Живопись в промтах (ТЕСТ-26)', 'нет' if not _paint else ', '.join(_paint), 'с рассказа 180 фотография, не живопись')
    _bw = 'black and white' in _low.replace('not black and white', '')
    check(not _bw, 'Чёрно-белое (ТЕСТ-26)', 'да' if _bw else 'нет', 'сепия, не чёрно-белая')
    if _pr:
        _QT = r'"([А-ЯЁа-яё][^"]{0,40})"'
        _txt_need = _cover_text(_n26[0])
        _yr_cov = bool(re.search(_YR, _pr[0]))
        _q = re.findall(_QT, _pr[0])
        check(_yr_cov == _txt_need, 'Год на обложке (ТЕСТ-26)', 'есть' if _yr_cov else 'нет',
              'нужен вместе с репликой (номер с остатком 1 или 2 от деления на 4)' if _txt_need else 'не нужен, на обложке no text')
        check(bool(_q) == _txt_need, 'Реплика на обложке (ТЕСТ-26)', '«' + _q[0] + '»' if _q else 'нет',
              'нужна: 2–4 слова из рассказа, the words "…" in large bold white serif letters' if _txt_need else 'не нужна, на обложке no text')
        if _q:
            _qw = len(re.findall(r'[А-Яа-яЁё-]+', _q[0]))
            check(1 <= _qw <= 4, 'Слов в реплике на обложке', _qw, '2–4 (одно, если клеймо)')
            print(f'ПРОВЕРИТЬ ТЕСТ-26: реплика «{_q[0]}» сказана в рассказе вслух и не повторяет заголовок; на готовой обложке буквы без ошибок')
        _yr_in = [i + 2 for i, x in enumerate(_pr[1:]) if re.search(_YR, x) or re.search(_QT, x)]
        check(not _yr_in, 'Текст на иллюстрации (ТЕСТ-26)', 'нет' if not _yr_in else _yr_in, 'текст только на обложке')
else:
    # Яркие картинки (ТЕСТ-25, с 15.12.2026, решение владельца): в промтах нет тусклых слов
    _dull = [w for w in ('muted', 'faded', 'gloomy', 'dull ', 'dim light', 'dimly', 'overcast', 'grey palette', 'gray palette') if w in _low]
    check(not _dull, 'Яркие картинки', 'тусклых слов нет' if not _dull else ', '.join(w.strip() for w in _dull), 'ТЕСТ-25: строка стиля и палитры из СТИЛЬ.md, «Изображения»')

# Дословный повтор заголовка (с 07.11.2026, решение владельца 06.11): заголовок не должен совпадать
# с заголовком любого рассказа во всех папках каналов. Похожие слова в соседних каналах можно.
def _tnorm(s):
    s = re.sub(r'\.\s*Глава\s*\d+\s*$', '', s.replace('**', '').strip().lstrip('#').strip())
    return ' '.join(re.findall(r'[а-яa-z0-9]+', s.lower().replace('ё', 'е')))
GURU_MARK = '(Гуру) '  # ТЕСТ-29, решение владельца 22.12.2026: пометка в начале заголовка файла, владелец стирает её перед выпуском
def _ttitle(fn):
    try:
        return _bez_baiki(open(fn, encoding='utf-8').readline().replace('**', '').strip().lstrip('#').strip()).removeprefix(GURU_MARK)
    except OSError:
        return ''
_title = _bez_baiki(open(path, encoding='utf-8').readline().replace('**', '').strip().lstrip('#').strip())
_baika(check, path)
_gmark = _title.startswith(GURU_MARK)
_title = _title.removeprefix(GURU_MARK)
_me = os.path.abspath(path)
_mynum = _num(path)
# ТЕСТ-17 длинные заголовки (с 04.12.2026, решение владельца 03.12, бриф ТЕСТ-17_Длинные-заголовки_2026-12-03.md):
# с рассказа TEST17_FROM чётный номер получает длинный заголовок 12–15 слов, нечётный обычный по Карте заголовков.
TEST17_FROM, TEST17_TO = 151, 163  # в «Кухне» остановлен 10.12.2026 (решение владельца), дальше ТЕСТ-21
# ТЕСТ-21 «расплата при свидетелях» (с 10.12.2026, решение владельца, бриф ТЕСТ-21_Расплата-при-свидетелях_2026-12-10.md):
# с рассказа 164 каждый рассказ: развязка «по делам» при свидетелях и длинный заголовок по формату «Вилки»
TEST21_FROM, TEST21_TO = 164, 179  # закрыт 17.12.2026 (решение владельца), с 180 ТЕСТ-26
_t21 = bool(_mynum) and TEST21_FROM <= _mynum[0] <= TEST21_TO
_long = bool(_mynum) and ((TEST17_FROM <= _mynum[0] <= TEST17_TO and _mynum[0] % 2 == 0) or _t21)
def _t17w(s): return len(re.findall(r'[А-Яа-яЁё-]+', re.sub(r'\.\s*Глава\s*\d+\s*$', '', s)))
_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_dups = []
for _f in glob.glob(os.path.join(_root, '*', 'Рассказ-*_ГОТОВО-К-ВСТАВКЕ.md')):
    _f = os.path.abspath(_f)
    if _f == _me:
        continue
    if os.path.dirname(_f) == os.path.dirname(_me) and _mynum and _num(_f) and _num(_f)[0] == _mynum[0]:
        continue  # другая глава той же истории
    if _tnorm(_ttitle(_f)) == _tnorm(_title):
        _dups.append(f'{os.path.basename(os.path.dirname(_f))}, {os.path.basename(_f).split("_")[0]}')
check(not _dups, 'Заголовок уже был', 'нет' if not _dups else '; '.join(_dups), 'дословно не повторять ни в одном нашем канале')

# Заголовки внутри канала и ТЕСТ-11 (с 07.11.2026, Карта-заголовков.md, раздел 0).
TITLE_KINDS = ['действие', 'ситуация', 'срок', 'поговорка']
TITLE_PER_KIND = 3
TITLE_TEST_FROM = 85
_tkind = None
for _i, _a in enumerate(sys.argv):
    if _a.startswith('--заголовок='):
        _tkind = _a.split('=', 1)[1].strip().lower()
    elif _a == '--заголовок' and _i + 1 < len(sys.argv):
        _tkind = sys.argv[_i + 1].strip().lower()
if _tkind and _tkind not in TITLE_KINDS:
    print('Неизвестный вид заголовка:', _tkind, '| есть:', ', '.join(TITLE_KINDS)); sys.exit(1)
_TEND = ('ами', 'ями', 'ого', 'его', 'ому', 'ему', 'ыми', 'ими', 'ья', 'ье', 'ьи', 'ью', 'ая', 'яя', 'ое', 'ее', 'ые', 'ие',
         'ый', 'ий', 'ой', 'ей', 'ом', 'ем', 'ах', 'ях', 'ам', 'ям', 'ов', 'ев', 'ую', 'юю',
         'а', 'я', 'ы', 'и', 'у', 'ю', 'е', 'о', 'ь', 'й')
_TSTOP = {'через', 'после', 'перед', 'между', 'около', 'возле', 'вместо', 'кроме', 'среди', 'против', 'чтобы', 'когда', 'тоже', 'себя', 'свой', 'своя', 'свою', 'своей'}
# «Невеста» поднимает CTR (октябрь: Маменька 1,59, Свои 1,33, Кухня 1,29 медианы канала): можно один заголовок из трёх.
_TFREE = {'невес'}
_TSYN = {'мат': 'мать', 'матер': 'мать', 'доч': 'дочь', 'дочер': 'дочь', 'дочк': 'дочь', 'дочен': 'дочь'}
def _tname(s): return bool(re.match(r'^[А-ЯЁ][а-яё]+\.\s', s))
def _tstems(s):
    s = re.sub(r'\.\s*Глава\s*\d+\s*$', '', s)
    m = re.match(r'^[А-ЯЁ][а-яё]+\.\s+', s)
    if m: s = s[m.end():]
    out = {}
    for w0 in re.findall(r'[а-яё]+', s.lower().replace('ё', 'е')):
        if len(w0) < 4 or w0 in _TSTOP: continue
        w = w0
        for e in _TEND:
            if w.endswith(e) and len(w) - len(e) >= 3:
                w = w[:-len(e)]; break
        w = w[:5]
        out[_TSYN.get(w, w)] = w0
    return out
_TDEF = re.compile(r'хром|(^|\s)нем(ая|ой|ую|ого|ые)(\s|$)|глух|слеп|калек|безрук|безног|(^|\s)кос(ая|ой|ую)(\s|$)|(^|\s)крив(ая|ой|ую)(\s|$)'
                   r'|горбат|горбун|(^|\s)ряб(ая|ой|ую)(\s|$)|поводыр|глазлив|увеч|одноглаз|косоглаз|заик|убог')
def _tdef(s): return bool(_TDEF.search(s.lower().replace('ё', 'е')))
_tsoft = []
if _mynum:
    _prevt = {}
    for _f in glob.glob(os.path.join(os.path.dirname(_me), 'Рассказ-*_ГОТОВО-К-ВСТАВКЕ.md')):
        _n = _num(_f)
        if _n and _n[0] < _mynum[0] and (_n[0] not in _prevt or _n[1] < _prevt[_n[0]][0]):
            _prevt[_n[0]] = (_n[1], _ttitle(_f))
    _prev = [_prevt[k][1] for k in sorted(_prevt)][-14:]
    _mine = _tstems(_title)
    _hit = []
    for _j, _p in enumerate(_prev[-6:]):
        if _tnorm(_p) in [_tnorm(x) for x in TEST29_GURU.values() if x]: continue  # ТЕСТ-29: заголовки Гуру обычным не мешают
        if not _long and _t17w(_p) >= 10: continue  # ТЕСТ-17: слова длинных заголовков обычным не мешают
        _near = _j >= len(_prev[-6:]) - 2
        _same = sorted(_mine[k] for k in set(_mine) & set(_tstems(_p)) if _near or k not in _TFREE)
        if _same: _hit.append(f'«{", ".join(_same)}» было в «{_p}»')
    if _mynum[0] in TEST29_GURU:
        pass  # ТЕСТ-29: заголовок Гуру дословно, слова не сверяются
    elif _long and _hit:
        print('ПРОВЕРИТЬ Слово заголовка в шести прошлых (ТЕСТ-17, длинный): ' + '; '.join(_hit) + ' (норма: не начинать с той же роли и того же действия, что прошлый длинный)')
    else:
        check(not _hit, 'Слово заголовка в шести прошлых', 'нет' if not _hit else '; '.join(_hit), 'главное слово не чаще одного заголовка из семи')
    _bad = _tname(_title) and any(_tname(x) for x in _prev[-7:])
    check(not _bad, '«Имя. Суть»', 'повтор' if _bad else ('есть' if _tname(_title) else 'нет'), 'не чаще одного заголовка из восьми')
    _bad = _tdef(_title) and any(_tdef(x) for x in _prev[-14:])
    check(not _bad, 'Увечье в заголовке', 'повтор' if _bad else ('есть' if _tdef(_title) else 'нет'), 'не чаще одного заголовка из пятнадцати')
_tw = len(re.findall(r'[А-Яа-яЁё-]+', re.sub(r'\.\s*Глава\s*\d+\s*$', '', _title)))
_lo, _hi = (4, 7) if _tkind == 'действие' else ((2, 5) if _tkind else (1, 5))
if not _long and not _t26:
    check(_lo <= _tw <= _hi, 'Слов в заголовке', _tw, f'{_lo}–{_hi}' + (f' (тест: {_tkind})' if _tkind else ''))
# ТЕСТ-11: тестовый заголовок у рассказа, если у двух прошлых в таблице нет «тест:». Вид по очереди TITLE_KINDS.
# ТЕСТ-11 закрыт 25.11.2026 (разбор 25.11): очередь тестовых заголовков не проверяется, флаг --заголовок только для длины вида «действие» и «срок»
if False and _mynum and _mynum[0] >= TITLE_TEST_FROM and _mynum[1] != 2:
    _tt, _col = {}, None
    _tab = os.path.join(os.path.dirname(_me), '00_НАЧНИ-ОТСЮДА.md')
    if os.path.exists(_tab):
        for _line in open(_tab, encoding='utf-8'):
            if not _line.startswith('|'): continue
            _c = [x.strip() for x in _line.strip().strip('|').split('|')]
            if 'Тип заголовка' in _c: _col = _c.index('Тип заголовка'); continue
            if _c and _c[0] == '№': _col = None; continue
            if _col is not None and re.fullmatch(r'\d+', _c[0]) and len(_c) > _col:
                _tt[int(_c[0])] = _c[_col]
    _done = [_tt[k] for k in sorted(_tt) if TITLE_TEST_FROM <= k < _mynum[0] and 'тест:' in _tt[k]]
    _last2 = [_tt[k] for k in sorted(k for k in _tt if k < _mynum[0])][-2:]
    _due = not any('тест:' in x for x in _last2)
    if len(_done) >= len(TITLE_KINDS) * TITLE_PER_KIND:
        print(f'OK        ТЕСТ-11: набран ({len(_done)} заголовков), ждём итога, обычные заголовки')
        if _tkind: check(False, 'ТЕСТ-11', 'тест уже набран', 'вид заголовка не указывать')
    else:
        _next = TITLE_KINDS[len(_done) % len(TITLE_KINDS)]
        if _tkind and form == 'длинная':
            check(False, 'ТЕСТ-11', 'тестовый заголовок на длинной повести', 'одна проверка на статью: тест переносится на следующий рассказ')
        elif form == 'длинная':
            print('OK        ТЕСТ-11: длинная повесть, тестовый заголовок переносится на следующий рассказ')
        elif _tkind:
            check(_tkind == _next, 'Вид тестового заголовка', _tkind, f'по очереди сейчас «{_next}»')
            check(_due, 'Тестовый заголовок по очереди', 'да' if _due else 'тест был в одном из двух прошлых', 'один рассказ из трёх')
        elif _mynum[1] == 1:
            print('OK        ТЕСТ-11: две главы, тестовый заголовок переносится на следующий рассказ')
        elif _due:
            print(f'ПРОВЕРИТЬ ТЕСТ-11: этот рассказ тестовый, вид «{_next}», запуск с --заголовок {_next}. '
                  'Если рассказ в другом тесте (ТЕСТ-10, продолжение С-04), тест переносится на следующий.')
            _tsoft.append(f'тестовый заголовок «{_next}» (ТЕСТ-11)')

# ТЕСТ-21 (с 10.12.2026): заголовок одним предложением «[кто из своих что сделал], а [героиня по имени] [поступок]»
if _t21:
    _t21t = re.sub(r'\.\s*Глава\s*\d+\s*$', '', _title)
    print('OK        ТЕСТ-21: развязка «по делам» при свидетелях, зеркально вине, по брифу ТЕСТ-21; в «Формат» дописать «ТЕСТ-21»')
    check(12 <= _t17w(_title) <= 16, 'Слов в заголовке', _t17w(_title), '12–16 (ТЕСТ-21, формат «Вилки»)')
    check(not re.search(r'[«»"“”„:?!0-9]', _t21t), 'Знаки в заголовке ТЕСТ-21', _t21t, 'без цифр, кавычек, двоеточия, вопроса и восклицания')
    check(not re.search(r'[.…]\s+\S', _t21t), 'Предложений в заголовке ТЕСТ-21', 'больше одного' if re.search(r'[.…]\s+\S', _t21t) else 'одно', 'одно предложение')
    if not re.search(r',\s+(а|и|но)\s', _t21t):
        print('ПРОВЕРИТЬ ТЕСТ-21: в заголовке нет второй части после «, а» (кто из своих что сделал, а героиня по имени что сделала)')
    print('ПРОВЕРИТЬ ТЕСТ-21: заголовок называет подлость и поступок героини, но не говорит, чем кончилось; героиня по имени')

# ТЕСТ-29 «Темы Гуру» (с 22.12.2026): заголовок Гуру дословно; у пары обычный рассказ по ТЕСТ-26
if _gmark or (_mynum and _mynum[0] in TEST29_GURU):
    _gneed = bool(_mynum) and _mynum[0] in TEST29_GURU
    check(_gmark == _gneed, 'Пометка «(Гуру)» в начале заголовка', 'есть' if _gmark else 'нет', 'нужна, первая строка файла «(Гуру) Заголовок»' if _gneed else 'не нужна, рассказ не по теме Гуру')
if _mynum and _mynum[0] in TEST29_GURU:
    _g = TEST29_GURU[_mynum[0]]
    if _g:
        check(_tnorm(_title) == _tnorm(_g), 'Заголовок Гуру (ТЕСТ-29)', _title, f'дословно: «{_g}»')
    else:
        print('ПРОВЕРИТЬ ТЕСТ-29: тема этого номера в бриф ещё не вписана, спросить владельца')
    print('ПРОВЕРИТЬ ТЕСТ-29 Гуру: это рассказ, не статья; обещанное заголовком есть в тексте, первый шаг к нему в первой трети; отличия от прошлых рассказов по брифу; сверка повторов сделана. В «Формат» «; ТЕСТ-29 Гуру», в «Тип заголовка» «ТЕСТ-29: Гуру», в «Обложка» «; ' + _cover_note(_mynum[0]) + '»')
elif _mynum and _mynum[0] in TEST29_PAIR:
    print('ПРОВЕРИТЬ ТЕСТ-29 пара: обычный рассказ, заголовок по ТЕСТ-26, форма и обидчик не как у рассказа Гуру того же дня; в «Формат» «; ТЕСТ-29 пара»')

# ТЕСТ-26 (с 17.12.2026): заголовок 2–8 слов, до 55 знаков, примета эпохи; нечётный номер с годом цифрами, чётный без года
if _t26 and _mynum[0] not in TEST29_GURU:
    _t26t = re.sub(r'\.\s*Глава\s*\d+\s*$', '', _title)
    _w26 = len(re.findall(r'[А-Яа-яЁё-]+', _t26t))
    check(2 <= _w26 <= 8, 'Слов в заголовке', _w26, '2–8, год не считается (ТЕСТ-26)')
    check(len(_t26t) <= 55, 'Знаков в заголовке', len(_t26t), 'не больше 55 с пробелами (ТЕСТ-26)')
    check(not re.search(r',\s+а\s', _t26t), 'Формула «…, а …» в заголовке', 'есть' if re.search(r',\s+а\s', _t26t) else 'нет', 'не брать (ТЕСТ-26)')
    check(not re.search(r'[?!]', _t26t), 'Вопрос или восклицание в заголовке', 'есть' if re.search(r'[?!]', _t26t) else 'нет', 'нет (ТЕСТ-26)')
    _yr = re.findall(r'(?<!\d)1[89]\d\d(?!\d)', _t26t)
    _need = _mynum[0] % 2 == 1
    check(bool(_yr) == _need, 'Год в заголовке (ТЕСТ-26)', _yr[0] if _yr else 'нет', 'нечётный номер с годом цифрами, чётный без года')
    if _yr:
        print(f'ПРОВЕРИТЬ ТЕСТ-26: год {_yr[0]} есть в тексте словами и совпадает с годом на обложке, если он там есть')
    else:
        print('ПРОВЕРИТЬ ТЕСТ-26: эпоха видна по слову заголовка (коммуналка, барак, исполком, целина, лимитчица…), беда героини видна')
    print('OK        ТЕСТ-26: в таблицу «Тип заголовка» «ТЕСТ-26: ' + ('год' if _yr else 'без года') + '», в «Обложка» дописать «; ' + _cover_note(_mynum[0]) + '»')

# ТЕСТ-27 «Буст подписоты» (с 20.12.2026, решение владельца): пары в один день, бриф ТЕСТ-27_Буст-подписоты_2026-12-20.md
# С 22.12.2026 на паузе после 193: пары 5–20 сдвинуты на 20 номеров (194 стал 214), между ними ТЕСТ-29
# С 25.12.2026 шесть пар без меры (ТЕСТ-33, ТЕСТ-34 и истории в двух частях), добавлены пары 246–247, 249–250, 252–253
TEST27_TEST = (186, 188, 191, 193, 214, 216, 219, 221, 222, 224, 227, 229, 230, 232, 235, 237, 238, 240, 243, 245, 246, 249, 252)
TEST27_PAIR = (187, 189, 190, 192, 215, 217, 218, 220, 223, 225, 226, 228, 231, 233, 234, 236, 239, 241, 242, 244, 247, 250, 253)
TEST27_OFF = (214, 215, 228, 230, 236, 240)  # пары без меры с 25.12.2026
# ТЕСТ-33 «Другой финал» (с 25.12.2026, решение владельца; ТЕСТ-32 отменён), бриф ../Аналитика/ТЕСТ-33_Другой-финал_2026-12-25.md
TEST33 = {218: 'горький', 229: 'неожиданный', 237: 'горький', 248: 'неожиданный', 265: 'горький'}
# ТЕСТ-34 «Байка» (с 25.12.2026, решение владельца), бриф ../Аналитика/ТЕСТ-34_Байка_2026-12-25.md
TEST34 = (219, 231, 241, 251, 268)
if _mynum and _mynum[0] in TEST34:
    print('ПРОВЕРИТЬ ТЕСТ-34, байка: обида и ставка настоящие; путаница растёт не меньше трёх ступеней; обидчик сам остался в дураках; заголовок и обложка про обиду, без шутки. В «Формат» «байка да; ТЕСТ-34; ТЕСТ-27 без меры»')
elif _mynum and _mynum[0] in TEST33:
    print(f'ПРОВЕРИТЬ ТЕСТ-33: финал {TEST33[_mynum[0]]} по брифу; история закончена, смерти и вопроса читательнице нет. В «Формат» «развязка {"горькая" if TEST33[_mynum[0]] == "горький" else "неожиданная"}; ТЕСТ-33; ТЕСТ-27 без меры»')
elif _mynum and _mynum[0] in TEST27_OFF:
    print('ПРОВЕРИТЬ ТЕСТ-27: пара без меры, рассказ по своей карточке; в «Формат» «; ТЕСТ-27 без меры»')
elif _mynum and _mynum[0] in TEST27_TEST:
    print('ПРОВЕРИТЬ ТЕСТ-27 тест: её вслух считают никчёмной в первой трети; её умение видно в деле в первой трети; беду решает её умение, ход её; в финале дело подняло её или того, кто рядом, и это признали при людях. В «Формат» «; ТЕСТ-27 тест», в отчёт пункты 1, 2 и 4 одной строкой')
elif _mynum and _mynum[0] in TEST27_PAIR:
    print('ПРОВЕРИТЬ ТЕСТ-27 пара: двигатель обычный, без связки «её держат за никчёмную, а её умение решает беду»; в «Формат» «; ТЕСТ-27 пара»; выходит в один день со своей тестовой')

# Начало рассказа (с 10.12.2026, решение владельца): рассказы 164–173 не начинаются с реплики; дальше с реплики не чаще одного из трёх
def _first_para(_f):
    try:
        _x = open(_f, encoding='utf-8').read()
    except OSError:
        return ''
    _x = re.sub(r'\*\*\[.*?\]\*\*', '', _x)
    _x = re.sub(r'```.*?```', '', _x, flags=re.S).replace('Подпись: Изображение создано ИИ', '')
    _ls = [l.strip() for l in _x.split('\n') if l.strip()]
    return _ls[1] if len(_ls) > 1 else ''
if _mynum and _mynum[0] >= 164 and paras:
    _rep0 = paras[0].startswith(('—', '–'))
    if _mynum[0] <= 173:
        check(not _rep0, 'Начало с реплики', 'да' if _rep0 else 'нет', 'рассказы 164–173 начинать не с реплики: картина, действие, предмет (с 10.12.2026)')
    else:
        _prev2 = []
        for _k in (1, 2):
            _pf = glob.glob(os.path.join(os.path.dirname(_me), f'Рассказ-{_mynum[0] - _k}_ГОТОВО-К-ВСТАВКЕ.md'))
            if _pf:
                _prev2.append(_first_para(_pf[0]).startswith(('—', '–')))
        _nrep = sum(_prev2) + int(_rep0)
        check(not _rep0 or _nrep <= 1, 'Начало с реплики, из трёх последних', _nrep, 'не больше одного (с 10.12.2026)')

# ТЕСТ-17: длинный заголовок у чётного номера (с 04.12.2026; в «Кухне» по 163)
if _mynum and TEST17_FROM <= _mynum[0] <= TEST17_TO:
    if _long:
        print('OK        ТЕСТ-17: чётный номер, заголовок ДЛИННЫЙ (12–15 слов, одно предложение из двух частей)')
        check(12 <= _t17w(_title) <= 15, 'Слов в заголовке', _t17w(_title), '12–15 (ТЕСТ-17, длинный)')
        check(not re.search(r'[«»"“”„:?!0-9]', re.sub(r'\.\s*Глава\s*\d+\s*$', '', _title)), 'Знаки в длинном заголовке', _title, 'без кавычек, двоеточия, вопроса, восклицания и цифр (ТЕСТ-17)')
        if not re.search(r',\s+(а|но|и|пока|когда)\s', _title):
            print('ПРОВЕРИТЬ ТЕСТ-17: в длинном заголовке не видно второй части (после «, а» или «, но»): кто из своих что сделал, и что сделала героиня')
    else:
        print('OK        ТЕСТ-17: нечётный номер, заголовок обычный (по Карте заголовков)')

# Числа (с 06.11.2026, Логика_повествования.md, Л20): модуль проверка_чисел.py рядом с этим скриптом
_chisla = []
try:
    import importlib.util as _ilu
    _sp = _ilu.spec_from_file_location('proverka_chisel', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'проверка_чисел.py'))
    _cm = _ilu.module_from_spec(_sp); _sp.loader.exec_module(_cm)
    _ch, _chisla = _cm.report(paras)
    check(not _ch, 'Числа (Л20)', '; '.join(_ch) if _ch else 'строк на сверку: ' + str(len(_chisla)), 'скрипт текст не меняет: каждую строку ПРОВЕРИТЬ сверить; если число верно по сюжету или это другой человек, оставить')
    for _x in _chisla:
        print('ПРОВЕРИТЬ Числа (Л20):', _x)
except FileNotFoundError:
    print('ПРОВЕРИТЬ Числа (Л20): нет файла проверка_чисел.py рядом со скриптом')

# Разделители частей (с 07.11.2026, решение владельца): только настоящие швы, по минимуму.
_sl, _inb = [], False
for _l in _split_tail(open(path, encoding='utf-8').read())[0].replace(r'\*\*\*', '***').split('\n'):
    if _l.strip().startswith('```'):
        _inb = not _inb
        continue
    if _inb or not _l.strip():
        continue
    _sl.append(_l.strip())
_sb = [x for x in _sl[1:] if not x.startswith(('**[', 'Подпись:', 'Спасибо, что дочитали', 'Чтобы получать уведомлени', '**Чтобы получать уведомлени', 'Продолжение истории', 'Начало истории', 'А рецепт', 'Это первая'))]
_stot = sum(len(x) for x in _sb if x != '***')
_sk = sum(1 for x in _sb if x == '***')
_scap = 1 if _stot < 12000 else 2 if _stot < 15000 else 3 if _stot < 25000 else 4
if form in ('линии', 'перебивка', 'хроника'):
    _scap = min(4, _scap + 1)
check(_sk == 0, 'Разделителей частей', _sk, '0 (с 25.11.2026, ОБЩИЕ_ПРАВИЛА_РАССКАЗОВ.md): \\*\\*\\* не ставить, сцены соединять переходом; большой скачок времени через картинку на шве или фразу-веху')
_sp, _sc = [], 0
for x in _sb:
    if x == '***':
        _sp.append(_sc); _sc = 0
    else:
        _sc += len(x)
_sp.append(_sc)
_sshort = [p for p in _sp[:-1] if p < 3000] + ([_sp[-1]] if len(_sp) > 1 and _sp[-1] < 800 else [])
check(not _sshort, 'Кусок между разделителями', 'от 3 000 знаков' if not _sshort else f'короткие: {_sshort}', 'от 3 000 знаков, последний кусок «через годы» от 800')
if _stot < 12000 and _sk == 1 and _sp[-1] > 3500:
    print('ПРОВЕРИТЬ Разделитель в коротком рассказе: допустим только перед финалом «через годы»')

# Роль в заголовке (с 07.11.2026, Л10): «Падчерица пасечника» значит, что пасечник ей отчим. Повод: «Маменька», 81; «Свои», 66
_role = re.search(r'(?<![а-яё])(падчериц[аеуы]|пасын(?:ок|ка|ку)|мачех[аеиу]|отчим[ауе]?)\s+([а-яё]+)', _title.lower())
if (_role and _role.group(2) not in ('с', 'со', 'из', 'в', 'во', 'на', 'у', 'от', 'для', 'по', 'и', 'без', 'при')
        and re.search(r'(а|я|ы|и|ого|его|ей|ов|ев|ой)$', _role.group(2))
        and not re.search(r'(ся|сь|ят|ат|ет|ит|ут|ют|ла|ло|ли)$', _role.group(2))):  # дальше слово в родительном, не глагол
    print(f'ПРОВЕРИТЬ Роль в заголовке (Л10): «{_title}»: роль считается от слова «{_role.group(2)}». '
          'Он или она героине отчим или мачеха? Если родной отец или мать, нужно «дочь», «сын» или «падчерица с …»')
else:
    _role = None

print()
print('ИТОГ:', ('всё в норме' if not problems else 'исправить: ' + ', '.join(problems))
      + ('; проверить: ' + '; '.join(_editorial_manual) if _editorial_manual else '')
      + ('; проверить: роль в заголовке (Л10)' if _role else '')
      + ((f'; проверить: числа (Л20), строк выше: {len(_chisla)}' + (', одна похожа на ошибку' if any(x.startswith('ПОХОЖЕ') for x in _chisla) else '')) if _chisla else '')
      + ('; проверить: напоминание о вернувшемся герое (Л14)' if _late else '')
      + (('; проверить: ' + ', '.join(_tsoft)) if _tsoft else ''))
