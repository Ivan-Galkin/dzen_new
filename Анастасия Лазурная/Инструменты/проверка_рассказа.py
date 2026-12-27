# Проверка рассказа канала «Анастасия Лазурная» по числам из ИНСТРУКЦИЯ.md (объём и лицо канала) и Формы_рассказов.md (05.11.2026, на основе проверки «Барской воли»).
# Запуск: python3 проверка_рассказа.py Рассказ-05_ГОТОВО-К-ВСТАВКЕ.md --форма повесть --лицо я
# Лицо: я (по умолчанию), я-свидетель, она.
import re, sys

if len(sys.argv) < 2:
    print('Укажите файл рассказа'); sys.exit(1)
path = sys.argv[1]
chapter = '--глава' in sys.argv

# Формы рассказа (с 30.10.2026): правила в Формы_рассказов.md. Без --форма проверяется классический рассказ.
# Запуск: python3 проверка_рассказа.py Рассказ-50_ГОТОВО-К-ВСТАВКЕ.md --форма повесть [--глава]
FORMS = {
    'рассказ':   dict(name='классический рассказ', lo=14000, hi=17000, paras=(95, 150),  dia=(0.30, 0.55), parts=(2, 3)),
    'повесть':   dict(name='повесть в одной статье', lo=20000, hi=25000, paras=(130, 210), dia=(0.30, 0.55), parts=(3, 3)),
    'исповедь':  dict(name='исповедь, первое лицо', lo=20000, hi=25000, paras=(130, 210), dia=(0.25, 0.55), parts=(3, 3)),
    'линии':     dict(name='две линии',            lo=20000, hi=26000, paras=(130, 220), dia=(0.30, 0.55), parts=(3, 4)),
    'перебивка': dict(name='тогда и сейчас: перебивка', lo=20000, hi=26000, paras=(130, 220), dia=(0.30, 0.55), parts=(3, 4)),
    'хроника':   dict(name='тогда и сейчас: хроника', lo=16000, hi=22000, paras=(100, 180), dia=(0.15, 0.55), parts=(3, 4)),
    'ошиблась':  dict(name='ошиблась в человеке (тест по команде владельца)', lo=16000, hi=24000, paras=(100, 200), dia=(0.30, 0.55), parts=(3, 3)),
}
form = 'рассказ'
for _i, _a in enumerate(sys.argv):
    if _a.startswith('--форма='):
        form = _a.split('=', 1)[1]
    elif _a == '--форма' and _i + 1 < len(sys.argv):
        form = sys.argv[_i + 1]
form = form.strip().lower()
face = 'я'
for _i, _a in enumerate(sys.argv):
    if _a.startswith('--лицо='):
        face = _a.split('=', 1)[1]
    elif _a == '--лицо' and _i + 1 < len(sys.argv):
        face = sys.argv[_i + 1]
face = face.strip().lower()
if face not in ('я', 'я-свидетель', 'она'):
    print('Неизвестное лицо:', face, '| есть: я, я-свидетель, она'); sys.exit(1)
if form == 'исповедь' and face == 'она':
    print('Исповедь всегда от первого лица: --лицо я'); sys.exit(1)
if form not in FORMS:
    print('Неизвестная форма:', form, '| есть:', ', '.join(FORMS)); sys.exit(1)
P = FORMS[form]
print(f'Форма: {form} ({P["name"]}); лицо: {face}' + ('; глава' if chapter else ''))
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

# Общие редакционные риски (24.11.2026); модуль обязателен.
from pathlib import Path as _RiskPath
sys.path.insert(0, str(_RiskPath(__file__).resolve().parents[2] / 'Инструменты_общие'))
from проверка_редакционных_рисков import apply as _apply_editorial_risks, cover_and_call as _cover_and_call, check_tail as _check_tail, split_tail as _split_tail
_editorial_manual = _apply_editorial_risks(check, lines[0] if lines else '', text)
# Грамотность (с 26.12.2026, решение владельца): частые ошибки и слова не из словаря
from грамотность import проверить as _gramotnost
from пометка_байка import снять as _bez_baiki, проверить as _baika  # «(Байка) » в заголовке файла, владелец стирает её до выпуска
_gramotnost(check, t)
# Начало с реплики не чаще одного рассказа из трёх (с 10.12.2026, решение владельца; с рассказа 88)
from начало_рассказа import проверить as _nachalo
if not chapter:
    _nachalo(check, path, paras[0] if paras else '', 88)

n = len(text)
lo, hi = (12000, 16000) if chapter else (P['lo'], P['hi'])
pl, ph = (80, 140) if chapter else P['paras']
# ТЕСТ-19 «короче» (с 08.12.2026, решение владельца, бриф ТЕСТ-19_Короче_2026-12-08.md): рассказы 86–95 по 12 000–15 000 знаков
# ТЕСТ-21 «расплата при свидетелях» (с 10.12.2026, решение владельца, бриф ТЕСТ-21_Расплата-при-свидетелях_2026-12-10.md):
# с 88 чётный номер ТЕСТ-21, нечётный прежний ход (ТЕСТ-19 до 103, потом 105 и 107 пара); 86–107 все 12 000–15 000 знаков
TEST19_FROM, TEST19_TO = 86, 107
_m19 = re.search(r'Рассказ-0*(\d+)', path.replace('\\', '/').rsplit('/', 1)[-1])
_t19 = bool(not chapter and _m19 and TEST19_FROM <= int(_m19.group(1)) <= TEST19_TO)
_t21 = bool(_t19 and int(_m19.group(1)) >= 88 and int(_m19.group(1)) % 2 == 0)
if _t19:
    lo, hi, pl, ph = 12000, 15000, 75, 145
    _n19 = int(_m19.group(1))
    if _t21:
        print(f'OK        ТЕСТ-21: рассказ {(_n19 - 86) // 2} из 10, развязка «по делам» при свидетелях, зеркально вине, по брифу ТЕСТ-21; норма 12 000–15 000 знаков; в «Формат» дописать «ТЕСТ-21»')
    elif _n19 <= 103:
        print('OK        ТЕСТ-19: рассказ теста «короче», норма 12 000–15 000 знаков; развязка любая, кроме «по делам» (пара к ТЕСТ-21); в таблице в «Формат» дописать «ТЕСТ-19»')
    else:
        print('OK        Пара к ТЕСТ-21: прежний ход, развязка любая, кроме «по делам»; норма 12 000–15 000 знаков; в «Формат» дописать «пара ТЕСТ-21»')
# Объём (с 13.12.2026, решение владельца; все каналы, кроме ЖЖИ): от 10 000 знаков, потолка нет. Писать столько, сколько держит сюжет:
# длиннее лучше (минуты дочитывания), но без воды; дописывать ради объёма нельзя. Глава от своего минимума без потолка; рассказы идущих тестов (ТЕСТ-19/21) держат норму до конца диапазона, дальше правило включается само.
_t_len = bool(globals().get('_t19', False))
if _t_len:
    _lo_hard = 11000
    check(_lo_hard <= n <= hi, 'Знаков', n, f'{lo}–{hi}; от {_lo_hard} можно (норма идущего теста; после диапазона теста потолок снимается сам)')
elif chapter:
    _lo_hard = lo
    hi = max(hi, n)
    check(n >= lo, 'Знаков', n, f'глава от {lo}, потолка нет (с 13.12.2026)')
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
if face in ('я', 'я-свидетель'):
    check(fp >= 1.5, '«Я» рассказчицы в повествовании', f'{fp:.1f} на 100 слов', 'не меньше 1,5: рассказ от первого лица')
else:
    check(fp <= 1.0, '«Я» в повествовании', f'{fp:.1f} на 100 слов', 'третье лицо: «я» только в репликах и сообщениях')
_parts = sum(1 for l in lines if l == '***')
check(_bare == 0, 'Разделитель частей', 'записан как \\*\\*\\*' if _bare == 0 else f'голых *** строк: {_bare}', 'в файле \\*\\*\\*, иначе при копировании из просмотра звёздочки пропадут')
_pl, _ph = P['parts']
check(_parts <= (3 if __import__('datetime').date.today() <= __import__('datetime').date(2026, 12, 2) else 0), 'Строк ***', _parts, 'по 02.12.2026 ТЕСТ-16 «Формат Вилки»: до 3 (четыре части, как у «Вилки»); с 03.12 0')
avg = sum(wc) / len(wc) if wc else 0
check(6.5 <= avg <= 9.5, 'Слов в предложении', round(avg, 2), '7–9, допустимо 6,5–9,5 (у Градова около 8)')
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
          'сердце', 'слеза', 'слёзы', 'повисла тишина', 'мир рухнул', 'внутри всё оборвалось', 'с замиранием',
          'сползла по стене', 'токсичн', 'абьюз', 'газлайт', 'личные границы', 'ресурс', 'кринж']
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

_BRANDS = ['сбербанк', 'тинькоф', 'т-банк', 'втб', 'альфа-банк', 'альфабанк', 'озон', 'ozon', 'вайлдберри', 'wildberries', 'авито', 'яндекс', 'ватсап', 'whatsapp', 'телеграм', 'telegram', 'вконтакте', 'пятёрочк', 'пятерочк', 'перекрёст', 'перекрест', 'ашан', 'макдоналдс', 'вкусно и точка', 'мвидео', 'эльдорадо', 'айфон', 'iphone', 'самсунг', 'тойот', 'хендай', 'хёндай']
_tl = text.lower()
_br = sorted({b for b in _BRANDS if re.search(r'(?<![а-яёa-z])' + re.escape(b), _tl)})
check(not _br, 'Бренды', 'нет' if not _br else ', '.join(_br), 'без названий банков, магазинов, сервисов, марок: «приложение банка», «маркетплейс», «мессенджер» (Госуслуги, МФЦ, Росреестр можно)')

need = ['Подпись: Изображение создано ИИ', 'wide 16:9 aspect ratio']
first_chapter = chapter and '. Глава 2' not in t.split('\n')[0]
if first_chapter:
    need.append('Продолжение истории ниже')
else:
    if 'Чтобы получать уведомлени' not in t:  # с 22.12.2026 вместо призыва подпись про MAX и Телеграм, её проверяет check_tail
        need.append('Спасибо, что дочитали. Если история тронула, поставьте лайк и подпишитесь на канал.')
plain = t.replace('**', '')
miss = [x[:40] for x in need if x not in plain]
check(not miss, 'Обязательные строки', 'все на месте' if not miss else miss, 'подписи к картинкам; строка призыва, а в главе 1 строка «Продолжение истории ниже»')
_cover_and_call(check, t)
_check_tail(check, path, _хвост, _RiskPath(__file__).resolve().parents[1].name)
check(t.count('```') == 2, 'Промтов к картинкам', t.count('```') // 2, '1: только обложка (решение владельца 06.11.2026)')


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
            'ключ', 'заречь', 'ольхов', 'ольшанк', 'покровск', 'кочетовк', 'осиновк', 'сокольц', 'ивиц', 'гусев', 'тепл', 'хомутовк', 'москв', 'ленинград', 'росси', 'волг', 'сибир', 'урал', 'кавказ', 'крым', 'петербург',
            'киев', 'казан', 'саратов', 'пенз', 'берлин', 'германи', 'ведомост', 'губернск', 'правд', 'известия', 'советск', 'союз', 'ссср', 'родин')
_ROLE = re.compile(r'(майор|дяд|тет|нян|предводител|председател|судь|старост|свекров|свекр|золовк|девер|невестк|снох|сосед|бригадир|учител|фельдшер|доктор|врач|'
                   r'батюшк|поп|барин|барын|барышн|купец|купц|купчих|приказчик|исправник|управляющ|инспектор|директор|парторг|агроном|почтальон|кум|крестн|'
                   r'внук|внучк|брат|сестр|отец|отц|мать|матер|муж|жен|вдов|шофер|тракторист|кладовщик|счетовод|продавщиц|завмаг|лесник|пастух|кузнец|мельник|конюх|'
                   r'повитух|сын|доч|зят|тест|тещ|племянни|падчериц|пасын|мачех|отчим|мельничих|стар|помещиц|полковниц|генеральш|дворнич|портних|почтмейстер|ротмистр|штабс|кухарк|горничн|ключниц|экономк|гувернантк|сват|кучер|'
                   r'бабк|бабушк|дед|товарищ|друг|подруг|заседател|офицер|полковник|генерал|капитан|поручик|денщик|солдат|унтер|писар|урядник|лавочник|'
                   r'мастер|начальник|комендант|вахтер|дворник|секретар|милиционер|участков|следовател|адвокат|нотариус|паренек|девк|девушк|парн|мальчишк|старик|старух|'
                   r'риелтор|риэлтор|юрист|администратор|кассир|коллектор|управляющ|охранник|фотограф|ведущ|официант|медсестр|фельдшер|подруг|коллег|клиентк|регистратор|инженер)')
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
HEAVY = ('Клеопатра Пульхерия Олимпиада Евлампия Фелицата Евпраксия Агафоклея Секлетея Евлалия Соломонида Манефа Феврония Даздраперма '
         'Евдокия Лукерья Пелагея Агафья Прасковья Матрёна Ефросинья Фёкла Акулина Аграфена Устинья Феодосия Василиса Капитолина Серафима Ираида '
         'Пафнутий Евсевий Савватий Мефодий Ипатий Ферапонт Феоктист Дормидонт Акакий Онуфрий Варлаам Пантелеймон Никифор Евграф Капитон Агафон').split()
RARE = ('Ангелина Эвелина Снежана Милана Виолетта Анжелика Регина Стелла Эльвира Римма Аделина Злата Ярослава Мирослава Станислава Эмилия Каролина Илона '
        'Эдуард Ростислав Святослав Эмиль Ярополк Всеволод').split()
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
_author = re.findall(r'(?<![А-Яа-яЁё])(Анастаси[яиюей]|Наст[яиюеёй]|Настен[ьк]\w*)', text)
check(not _author, 'Имя автора канала у героини', 'нет' if not _author else ', '.join(sorted(set(_author))), 'Анастасией и Настей героинь не называть: так зовут автора канала')
_heavy = _found(HEAVY, patronymic=True)
check(not _heavy, 'Тяжёлые имена', 'нет' if not _heavy else ', '.join(_heavy), 'заменить простым именем года рождения: СТИЛЬ.md, «Имена по поколениям»')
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
    _ROOM = ('kitchen', 'room', 'corridor', 'hallway', 'courtyard', 'dormitory', 'office', 'apartment', 'cafe', 'restaurant', 'dacha', 'garden', 'balcony', 'shop', 'studio')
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

# Яркие картинки (ТЕСТ-25, с 15.12.2026, решение владельца): в промтах нет тусклых слов
_low = ' '.join(_pr).lower()
_dull = [w for w in ('muted', 'faded', 'gloomy', 'dull ', 'dim light', 'dimly', 'overcast', 'grey palette', 'gray palette') if w in _low]
check(not _dull, 'Яркие картинки', 'тусклых слов нет' if not _dull else ', '.join(w.strip() for w in _dull), 'ТЕСТ-25: строка стиля и палитры из СТИЛЬ.md, «Изображения»')

# Обложка: лица крупно (с 22.12.2026, решение владельца; СТИЛЬ.md, «Изображения», «Кадр»). С рассказа CLOSEUP_FROM.
CLOSEUP_FROM = 112
_cn = re.search(r'Рассказ-(\d+)', os.path.basename(path))
if _pr and _cn and int(_cn.group(1)) >= CLOSEUP_FROM:
    _cv = _pr[0]
    check(re.match(r'close-up', _cv, re.I) is not None, 'Обложка: кадр в начале промта', _cv[:40] + '…', 'первые слова «Close-up shot, chest-up, two large faces fill most of the frame:»')
    _far = sorted(set(re.findall(r'full[- ](?:length|body)|(?:wide|long) shot|from afar|in the distance|at (?:his|her|their) feet|\b(?:boots|shoes|slippers|trousers|jeans|skirt|floor)\b', _cv.lower())))
    check(not _far, 'Обложка: слова, которые отдаляют камеру', ', '.join(_far) or 'нет', 'без обуви, брюк, юбки, пола, вещей у ног; лица от груди и выше')
    _ppl = len(re.findall(r'\d+[- ]year[- ]old', _cv))
    check(_ppl <= 3, 'Обложка: людей в промте', _ppl, 'не больше 3: двое крупно, третий за плечом')
    _emo = len(re.findall(r'\beyes?\b|eyebrows?|\blips?\b|\bmouth\b|\bjaw\b|\btears?\b|\bfrown', _cv.lower()))
    check(_emo >= 2, 'Обложка: эмоции чертами лица', _emo, 'не меньше 2: глаза, брови, губы у героини и у обидчика')
    if re.search(r'\bstands?\b|\bstanding\b|\bsits?\b|\bsitting\b', _cv):
        print('ПРОВЕРИТЬ Обложка: в промте stands или sits, генератор может показать человека целиком; лучше leans in, faces, looks straight at')

# Дословный повтор заголовка (с 07.11.2026, решение владельца 06.11): заголовок не должен совпадать
# с заголовком любого рассказа во всех папках каналов. Похожие слова в соседних каналах можно.
def _tnorm(s):
    s = re.sub(r'\.\s*Глава\s*\d+\s*$', '', s.replace('**', '').strip().lstrip('#').strip())
    return ' '.join(re.findall(r'[а-яa-z0-9]+', s.lower().replace('ё', 'е')))
def _ttitle(fn):
    try:
        return _bez_baiki(open(fn, encoding='utf-8').readline().replace('**', '').strip().lstrip('#').strip())
    except OSError:
        return ''
_title = _bez_baiki(open(path, encoding='utf-8').readline().replace('**', '').strip().lstrip('#').strip())
_baika(check, path)
_me = os.path.abspath(path)
_mynum = _num(path)
# ТЕСТ-18 (с 04.12.2026): с рассказа TEST18_FROM нечётный номер получает заголовок ДГ (по Дзен.Гуру), чётный обычный.
TEST18_FROM, TEST18_TO = 79, 85  # остановлен 08.12.2026 (решение владельца), дальше ТЕСТ-19
_dg = (_mynum[0] % 2 == 1) if (_mynum and TEST18_FROM <= _mynum[0] <= TEST18_TO) else None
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
check(_sk <= (3 if __import__('datetime').date.today() <= __import__('datetime').date(2026, 12, 2) else 0), 'Разделителей частей', _sk, 'по 02.12.2026 ТЕСТ-16 «Формат Вилки»: до 3, только на скачках времени между частями; с 03.12 0 (ОБЩИЕ_ПРАВИЛА_РАССКАЗОВ.md)')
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

# ТЕСТ-18 заголовки по Дзен.Гуру (с 04.12.2026, решение владельца 03.12, бриф ТЕСТ-18_Заголовки-ДзенГуру_2026-12-03.md)
if _dg is not None:
    if _dg:
        _t18 = re.sub(r'\.\s*Глава\s*\d+\s*$', '', _title)
        print('OK        ТЕСТ-18: этот рассказ с заголовком ДГ (по Дзен.Гуру); в таблицу «Тип заголовка» писать «ДГ»')
        check(50 <= len(_t18) <= 85, 'Знаков в заголовке ДГ', len(_t18), '50–85 (ТЕСТ-18)')
        check(bool(re.search(r'\d', _t18)), 'Цифра в заголовке ДГ', 'есть' if re.search(r'\d', _t18) else 'нет', 'сумма, срок или годы цифрами, из рассказа (ТЕСТ-18)')
        _cl = re.findall(r'шок|вы не поверите|ужас|сенсаци|тайна раскрыта|все в шоке', _t18.lower())
        check(not _cl, 'Клише в заголовке ДГ', 'нет' if not _cl else ', '.join(_cl), 'без «шок», «вы не поверите», «ужас» (ТЕСТ-18)')
        print('ПРОВЕРИТЬ ТЕСТ-18: в заголовке есть ставка (что теряет), деталь-доказательство (документ, предмет), результат или обещание результата; всё это есть в рассказе; начало не как у прошлого заголовка ДГ')
    else:
        print('OK        ТЕСТ-18: этот рассказ с обычным заголовком по Карте заголовков')

# ТЕСТ-21 заголовок (с 10.12.2026, бриф ТЕСТ-21_Расплата-при-свидетелях_2026-12-10.md): одно предложение «[кто из своих что сделал], а [героиня по имени] [поступок]»
if _t21:
    _t21t = re.sub(r'\.\s*Глава\s*\d+\s*$', '', _title)
    check(not re.search(r'[«»"“”„0-9:?!]', _t21t), 'Знаки в заголовке ТЕСТ-21', _t21t, 'без цифр, кавычек, двоеточия, вопроса и восклицания')
    check(not re.search(r'[.…]\s+\S', _t21t), 'Предложений в заголовке ТЕСТ-21', 'больше одного' if re.search(r'[.…]\s+\S', _t21t) else 'одно', 'одно предложение')
    if not re.search(r',\s+(а|и|но)\s', _t21t):
        print('ПРОВЕРИТЬ ТЕСТ-21: в заголовке нет второй части после «, а» (кто из своих что сделал, а героиня по имени что сделала)')
    print('ПРОВЕРИТЬ ТЕСТ-21: заголовок называет подлость и поступок героини, но не говорит, чем кончилось; героиня в третьем лице по имени')

# ТЕСТ-30 «Темы Гуру» (ЖЖИ) и ТЕСТ-31 «Заголовок от «я»» (с 23.12.2026, решение владельца): общий модуль Инструменты_общие/заголовок_от_я.py
from заголовок_от_я import проверить as _zag_ya
_zag_ya('Анастасия Лазурная', _mynum[0] if _mynum else None, _title, False, face, check)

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
      + ('; проверить: напоминание о вернувшемся герое (Л14)' if _late else ''))
