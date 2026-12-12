"""Развязка и молва против цифр первых 7 дней, 12.12.2026. Каналы: папки аргументами (по умолчанию Рассказы и «Общая кухня»), флаги -p, -v.
Разметка из колонки «Формат» (развязка …) и «Двигатель» таблицы 00_НАЧНИ-ОТСЮДА.md; молва по словам в двигателе и заголовке."""
import openpyxl, glob, re, os, datetime as dt, statistics as st, warnings, sys
warnings.filterwarnings("ignore")
МОЛВА = r"ослав|обвин|оговор|наговор|оклевет|клевет|слух|сплетн|донос|назвал[аи]? .{0,25}(воровк|гулящ|пьяниц|заразн|нянькой|злой|клоповниц|кукушк)|выдал[аи]? за|записал[аи]? в (пьяниц|воровк)|сказал[аи]? .{0,20}(цеху|селу|всем|родне)|объявил[аи]? .{0,20}что"
def norm(s): return re.sub(r"[^а-яёa-z0-9 ]", "", s.lower().replace("ё", "е")).strip()
def загрузить(папка):
    дни = {}
    for f in glob.glob("Аналитика/Выгрузки/*/*.xlsx") + glob.glob("Аналитика/Выгрузки/*/*/*.xlsx"):
        ws = openpyxl.load_workbook(f, read_only=True)["Статистика"]; ws.reset_dimensions()
        rows = list(ws.iter_rows(values_only=True))
        m = re.search(r'канала "(.+?)".*?период (\S+) - (\S+)', str(rows[0][0]))
        if not m or m.group(1) != папка or m.group(2) != m.group(3): continue
        m = re.search(r"период (\S+) - (\S+)", str(rows[0][0]))
        итого = (rows[3][5] or 0) if len(rows) > 3 else 0
        if m.group(1) not in дни or итого > дни[m.group(1)][0]:
            дни[m.group(1)] = (итого, [r for r in rows[4:] if r and isinstance(r[0], dt.datetime) and r[1] == "Все платформы" and r[2] == "Статья"])
    ряд = {}
    for день, (_, статьи) in дни.items():
        for r in статьи:
            s = ряд.setdefault(r[4], {"вых": r[0].date(), "заг": r[3], "д": {}})
            s["д"][dt.date.fromisoformat(день)] = [x or 0 for x in (r[5], r[6], r[7], r[10], r[11])]
    return ряд, max(dt.date.fromisoformat(d) for d in дни)
def таблица(папка):
    t = {}
    for l in open(f"{папка}/00_НАЧНИ-ОТСЮДА.md", encoding="utf-8"):
        c = [x.strip() for x in l.split("|")]
        if len(c) > 8 and c[1].isdigit():
            m = re.search(r"развязка ([а-яё ]+?)\s*[;,.)(|]", l)
            t[c[1]] = dict(заг=c[2], двиг=c[5], разв=m.group(1).strip() if m else None, строка=l)
    return t
def номер(заг, t, файлы):
    n = norm(заг)
    for k, v in t.items():
        if norm(v["заг"]) == n: return k
    for k, h in файлы.items():
        if n[:40] and n[:40] in h: return k
def файлы(папка):
    out = {}
    for f in glob.glob(f"{папка}/**/*ГОТОВО*.md", recursive=True):
        m = re.search(r"(\d+)", os.path.basename(f))
        if m: out[str(int(m.group(1)))] = norm(open(f, encoding="utf-8").read(3000))
    return out
ПАПКИ = [a for a in sys.argv[1:] if not a.startswith("-")] or ["Рассказы", "Общая кухня"]
КАНАЛЫ = [("Свои и чужие" if п == "Рассказы" else п) for п in ПАПКИ]
итог = []
for папка, кан in zip(ПАПКИ, КАНАЛЫ):
    t = таблица(папка); fl = файлы(папка); ряд, послед = загрузить(кан)
    for ссылка, s in ряд.items():
        if s["вых"] < dt.date(2026, 11, 5) or s["вых"] + dt.timedelta(6) > послед: continue
        k = номер(s["заг"], t, fl)
        if not k or k not in t or not t[k]["разв"]: continue
        сум = [sum(s["д"].get(s["вых"] + dt.timedelta(i), [0]*5)[j] for i in range(7)) for j in range(5)]
        if сум[1] < 50: continue
        молва = bool(re.search(МОЛВА, (t[k]["двиг"] + " " + s["заг"]).lower()))
        итог.append(dict(кан=кан, n=int(k), разв=t[k]["разв"], молва=молва, пок=сум[0], отк=сум[1], доч=сум[2], подп=сум[3], лайк=сум[4], вых=s["вых"]))
def строка(имя, g):
    if not g: return
    md = lambda f: st.median([f(x) for x in g])
    print(f"{имя:34} {len(g):3} {md(lambda x:x['отк']):8.0f} {md(lambda x:100*x['отк']/x['пок']):6.1f} {md(lambda x:100*x['доч']/x['отк']):6.1f} {md(lambda x:1000*x['подп']/x['отк']):6.2f} {md(lambda x:1000*x['лайк']/x['отк']):6.1f}")
print(f"{'группа':34} {'n':>3} {'откр7':>8} {'CTR%':>6} {'доч%':>6} {'подп‰':>6} {'лайк‰':>6}")
for кан in КАНАЛЫ:
    g = [x for x in итог if x["кан"] == кан]
    if not g: print("---", кан, ": нет данных"); continue
    print(f"--- {кан}: рассказы {min(x['n'] for x in g)}–{max(x['n'] for x in g)}, выход {min(x['вых'] for x in g)}…{max(x['вых'] for x in g)}")
    строка("все", g)
    for р in sorted(set(x["разв"] for x in g)): строка("развязка " + р, [x for x in g if x["разв"] == р])
    строка("молва есть", [x for x in g if x["молва"]]); строка("молвы нет", [x for x in g if not x["молва"]])
    строка("молва есть, развязка правда", [x for x in g if x["молва"] and x["разв"] == "правда"])
    строка("тихая победа, без молвы", [x for x in g if not x["молва"] and x["разв"] == "тихая победа"])
if "-v" in sys.argv:
    for x in sorted(итог, key=lambda x: (x["кан"], x["n"])): print(x["кан"][:4], x["n"], x["разв"], "М" if x["молва"] else "-", x["отк"], round(100*x["доч"]/x["отк"]), x["подп"])
if "-p" in sys.argv:
    print("\nдоля рассказов выше медианы канала по открытиям за 7 дней; средняя дата выхода")
    for кан in КАНАЛЫ:
        g = [x for x in итог if x["кан"] == кан]
        if not g: continue
        med = st.median([x["отк"] for x in g])
        for р in sorted(set(x["разв"] for x in g)):
            h = [x for x in g if x["разв"] == р]
            ср = dt.date.fromordinal(int(st.mean([x["вых"].toordinal() for x in h])))
            print(f"{кан[:5]} {р:14} n={len(h):2} выше медианы {sum(x['отк']>med for x in h)}/{len(h)}  ср.выход {ср:%d.%m}  открытия {sorted(x['отк'] for x in h)}")
