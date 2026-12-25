"""Команда «список юмора»: вышедшие рассказы с метками «байка да» (ТЕСТ-34, все каналы), «ирония да», «юмор да» и старые байки «Барской», показатели и сравнение с соседями канала.

Окно 7 дней (у свежих столько дней, сколько есть, у соседей столько же). Соседи: рассказы того же канала с выходом ±4 дня, без баек, иронии и ТЕСТ-33. В итоге байки ТЕСТ-34 отдельно от старых и ещё строкой по всем каналам вместе.
Комментарии, подписки, лайки: сумма рассказа к ожидаемой по доле соседей (на открытие).
Запуск: python3 -B Аналитика/Расчёты/юмор.py
"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from base import *
import base,openpyxl
full=collections.defaultdict(dict); seen={}
for f in base._f:
    try: wb=openpyxl.load_workbook(f,read_only=True); ws=wb['Статистика']
    except Exception: continue
    ws.reset_dimensions(); rows=list(ws.iter_rows(values_only=True))
    m=re.search(r'канала "(.+?)".*?период (\S+) - (\S+)',str(rows[0][0]))
    if not m or m[2]!=m[3] or len(rows)<4 or len(rows[2])<12: continue
    tot=rows[3][5] or 0
    if seen.get((m[1],m[2]),-1)>=tot: continue
    seen[(m[1],m[2])]=tot
    for r in rows[4:]:
        if r and isinstance(r[0],dt.datetime) and r[1]=='Все платформы' and r[2]=='Статья': full[r[4]][m[2]]=tuple(x or 0 for x in (r[5],r[6],r[7],r[9],r[10],r[11]))
def agg(k,b):
    s=[0]*6
    for i in range(b+1):
        v=full.get(k[1],{}).get(str(мета[k][0].date()+dt.timedelta(i)))
        if v: s=[x+y for x,y in zip(s,v)]
    return s
def всего(k): return [sum(v[j] for v in full.get(k[1],{}).values()) for j in range(6)]
РУЧНЫЕ={177:('Общая кухня','Свадьба в коммуналке. Чужие бусы')}  # владелец сменил заголовок
БАЙКИ={4,9,14,19,24,30,34,40,45,50,55}
def вид(c,n,t):
    if 'байка да' in t or 'ТЕСТ-34' in t: return 'байка'
    if c=='Барская воля' and (n in БАЙКИ or 'Р10' in t): return 'байка'
    if re.search(r'ирония да|сквозное[^;|]*ирония',t) or (c=='Тётя Айгуль' and n==78): return 'ирония'
    if 'юмор да' in t: return 'юмор'
X=[]
for c in FOLD:
    T=table(c); m,low=match(c,sorted(T),'2026-10-20'); used={}
    for n,q,a,b in low:
        if q<0.85 and not норм(b).startswith(норм(a)): m.pop(n,None)
    for n,(x,nach) in РУЧНЫЕ.items():
        if x==c: m.update({n:k for k in мета if k[0]==c and мета[k][1].startswith(nach)})
    for n,k in m.items():
        if k in used or k[1] not in full: continue
        used[k]=n; X.append(dict(c=c,n=n,k=k,t=T[n][0],d=мета[k][0].date(),v=вид(c,n,T[n][1]),т34='ТЕСТ-34' in T[n][1],т33='ТЕСТ-33' in T[n][1],all=всего(k)))
    for l in low:
        if вид(c,l[0],T[l[0]][1]) in ('ирония','байка'): print('неточное совпадение',c,l)
def сосед(x):
    b=min(6,(dt.date.fromisoformat(посл[x['c']])-x['d']).days)
    if b<0: return None
    v=[agg(y['k'],b) for y in X if y['c']==x['c'] and y is not x and y['v'] not in('ирония','байка') and not y['т33'] and abs((y['d']-x['d']).days)<=4 and (dt.date.fromisoformat(посл[x['c']])-y['d']).days>=b]
    s=agg(x['k'],b); o=sum(a[1] for a in v)
    if len(v)<4: return b,len(v),s,None,None,None
    return b,len(v),s,s[1]/max(st.median(a[1] for a in v),1),[s[1]*sum(a[j] for a in v)/o for j in range(6)],100*sum(a[2] for a in v)/o
if __name__=='__main__':
    G=collections.defaultdict(list)
    for x in sorted(X,key=lambda x:(x['v'] or '',x['c'],x['n'])):
        if not x['v']: continue
        q=сосед(x)
        if not q: continue
        b,nn,s,op,E,D=q; имя=x['v'] if x['v']!='байка' else 'байка ТЕСТ-34' if x['т34'] else 'байка старая'
        G[(имя,'совр' if x['c'][:3] in('ЖЖИ','Ана','Тёт') else 'ретро')].append((x,q))
        if x['т34']: G[(имя,'все каналы')].append((x,q))
        if x['v']=='юмор': continue
        a=x['all']; url='https://dzen.ru/a/'+str(x['k'][1]).rstrip('/').split('/')[-1]
        print(f"{имя} | {x['c'][:10]} {x['n']} | {x['t'][:70]} | {x['d']} | дней {b+1} соседей {nn} | всего: показы {a[0]} откр {a[1]} дочит {a[2]} ({100*a[2]/max(a[1],1):.0f}%) комм {a[3]} подп {a[4]} лайк {a[5]} | 7дн откр {s[1]}"+(f" x{op:.2f}; дочит {100*s[2]/max(s[1],1):.0f}% против {D:.0f}%; комм {s[3]}/{E[3]:.1f} подп {s[4]}/{E[4]:.1f} лайк {s[5]}/{E[5]:.1f}" if E else ' соседей мало')+f" | {url}")
    for g,v in sorted(G.items()):
        v=[(x,q) for x,q in v if q[4]]
        if not v: continue
        S7=[sum(q[2][j] for _,q in v) for j in range(6)]; EE=[sum(q[4][j] for _,q in v) for j in range(6)]
        print('ИТОГ',g,'n',len(v),'открытия к соседям: медиана x%.2f, выше соседей %d'%(st.median(q[3] for _,q in v),sum(q[3]>=1 for _,q in v)),'| к ожидаемому: '+', '.join(f'{nm} x{S7[j]/max(EE[j],.1):.2f} ({S7[j]}/{EE[j]:.0f})' for nm,j in (('дочит',2),('комм',3),('подп',4),('лайк',5))))
