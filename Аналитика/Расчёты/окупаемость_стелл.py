"""Окупаемость стелл (24.12.2026): что даёт одна оплаченная стелла, ROI по каналам, порог отдачи для повтора.

Запуск: python3 -B окупаемость_стелл.py (около 15 секунд). Только читает. Доход по статьям: Аналитика/Выгрузки_доход/<канал>/ (колонка «За стеллы»: 5 ₽ за каждую).
Доход за чтение = минуты листа «Дзен» × RATE; ставку проверить по новой выгрузке дохода: «За время просмотра» / минуты.
Даты вписаны на 23.12.2026: подтверждённые дни стелл 17, 18, 21.12; окна 15.11–23.12.
"""
import numpy as np
# база: дни по платформам, доход, журнал
import openpyxl,glob,re,os,datetime as dt,collections,csv,pickle,statistics as st,warnings

warnings.filterwarnings('ignore')
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(f):
    wb=openpyxl.load_workbook(f,read_only=True); out=[]
    head=None
    for sh in wb.sheetnames:
        ws=wb[sh]; ws.reset_dimensions(); rows=list(ws.iter_rows(values_only=True))
        if not rows or not rows[0] or not rows[0][0]: continue
        m=re.search(r'канала "(.+?)".*?период (\S+) - (\S+)',str(rows[0][0]))
        if not m: continue
        head=(m[1],m[2],m[3])
        for r in rows[4:]:
            if r and isinstance(r[0],dt.datetime) and r[2]=='Статья' and r[4]:
                out.append((sh,r[4],r[0],r[3],tuple((x or 0) for x in r[5:12])))
    return f,head,out
def build():
    fs=glob.glob(R+'/Выгрузки/*/*.xlsx')
    res=[load(f) for f in fs]
    best={}
    for f,h,o in res:
        if not h or h[1]!=h[2]: continue
        tot=sum(x[4][0] for x in o if x[0]=='Статистика')
        k=(h[0].split(' | ')[0],h[1])
        if k not in best or tot>best[k][0]: best[k]=(tot,o)
    D=collections.defaultdict(dict); M={}
    for (c,d),(t,o) in best.items():
        for sh,u,pub,ti,v in o:
            D[(c,u,sh)][d]=v; M[(c,u)]=(pub,ti)
    days=collections.defaultdict(set)
    for (c,d) in best: days[c].add(d)
    inc={}
    for f in sorted(glob.glob(R+'/Выгрузки_доход/*/*.xlsx')):
        ws=openpyxl.load_workbook(f,data_only=True).worksheets[0]
        rows=[r for r in ws.iter_rows(values_only=True)]
        c=re.search(r'Доход "(.+?)" ',rows[0][0])[1].split(' | ')[0]
        for r in rows[4:]:
            if r[0]: inc[(c,r[1])]=dict(t=r[4],w=r[7] or 0,s=r[8] or 0,o=r[9] or 0,title=r[0],pub=r[2])
    J=list(csv.DictReader(open(R+'/Стеллы/Журнал_стелл.csv',encoding='utf-8'),delimiter=';'))
    for x in J: x['c']=x['канал'].split(' | ')[0]
    return dict(D),M,dict(days),inc,J
D,M,days,inc,J=build()
def boostdays(k):
    z=D.get((k[0],k[1],'Дзен'),{}); p0=M[k][0].date(); out=set()
    a=[z[str(p0+dt.timedelta(i))] for i in (0,1) if str(p0+dt.timedelta(i)) in z]
    P=sum(v[0] for v in a);O=sum(v[1] for v in a); c0=O/P if P>=100 else None
    thr=min(.10,c0/2) if c0 else .07
    thr=max(thr,.07)
    for d,v in z.items():
        if d>str(p0) and v[0]>=1000 and v[1]/v[0]<thr: out.add(d)
    return out
B={k:boostdays(k) for k in M}
def G(k,sh,x): return D.get((k[0],k[1],sh),{}).get(x)
def epis(k):
    """прибавка каждого дня буста к медиане соседних обычных дней (±4) той же статьи"""
    out=[]; p0=str(M[k][0].date())
    for x in B[k]:
        nb=[]
        for i in range(-4,5):
            y=str(dt.date.fromisoformat(x)+dt.timedelta(i))
            if i and y>p0 and y not in B[k] and y in days[k[0]]: nb.append(y)
        f=lambda y:(list(G(k,'Дзен',y) or (0,0,0,0))[:4]+[(G(k,'Статистика',y) or (0,)*7)[5]])
        a=f(x)
        if nb:
            N=[f(y) for y in nb]; base=[st.median(n[j] for n in N) for j in range(4)]+[sum(n[4] for n in N)/len(N)]
        else: base=[0]*5
        out.append((x,[a[j]-base[j] for j in range(5)],a))
    return out
E=[(k,)+e for k in M for e in epis(k)]

# === 1. ROI одной оплаченной стеллы ===
def dd(s,i): return str(dt.date.fromisoformat(s)+dt.timedelta(i))
# 0. возврат по 4 и по 5 ₽: когда вышла статья
print('остаток возврата от деления на 5 по месяцу выхода:',{m:dict(collections.Counter(int(v['s'])%5 for k,v in inc.items() if v['pub'][3:5]==m and v['s'])) for m in ('09','10','11','12')})
# 1. сколько показов даёт одна оплаченная стелла: подтверждённые возвратом дни 17, 18, 21.12 (данные по 23.12)
jd=collections.defaultdict(set)
for x in J: jd[(x['c'],x['ссылка'])].add(x['дата_стеллы'])
jd=dict(jd)
def base(k,day):
    v=[(G(k,'Дзен',dd(day,-i)) or (0,)*4)[0] for i in (0,1,2) if dd(day,-i)>str(M[k][0].date()) and dd(day,-i) not in B[k]]
    return st.median(v) if v else 0
allg=[]
for day in ('2026-12-17','2026-12-18','2026-12-21'):
    g=[]
    for k,s in jd.items():
        if day not in s or k not in M: continue
        nx=[x for x in s if x>day and x!='2026-12-19']; n=min([3]+[(dt.date.fromisoformat(x)-dt.date.fromisoformat(day)).days for x in nx])
        b=base(k,day); t=0
        for i in range(1,n+1):
            x=dd(day,i)
            if x>'2026-12-23': continue
            v=G(k,'Дзен',x) or (0,)*4
            if x in B[k]: t+=max(0,v[0]-b)
        g.append(t)
    allg+=g; print(day,'n',len(g),'показов на стеллу ср %.0f мед %.0f, нулевых %d'%(np.mean(g),np.median(g),sum(x<500 for x in g)))
SH=np.mean(allg); print('в среднем на оплаченную стеллу показов: %.0f (n=%d)'%(SH,len(allg)))
bs=[np.mean(np.random.default_rng(i).choice(allg,len(allg))) for i in range(1000)]; print('  90%% интервал %.0f..%.0f'%tuple(np.percentile(bs,[5,95])))
# 2. что дают 1000 прибавочных показов по каналам (возраст от 6 дней, с 15.11 по 23.12; минуты 22-23.12 через дочитывания)
print()
OUT={}
for c in ['Свои и чужие','Общая кухня','Маменька велела','Барская воля','ЖЖИ','Анастасия Лазурная','Тётя Айгуль']:
    L=[e for e in E if e[0][0]==c and '2026-11-15'<=e[1]<='2026-12-23']
    r=sum(e[3][2] for e in L if e[1]<='2026-12-21'); m=sum(e[3][3] for e in L if e[1]<='2026-12-21'); mpr=m/r
    old=[e for e in L if (dt.date.fromisoformat(e[1])-M[e[0]][0].date()).days>=(6 if c!='ЖЖИ' else 1)]
    A=np.array([[e[2][0],e[2][1],e[2][2],(e[2][3] if e[1]<='2026-12-21' and e[3][3]>0 else e[2][2]*mpr)] for e in old],float)
    S=np.array([[e[2][0],e[2][4]] for e in L],float)
    f=lambda A:(A[:,1].sum()/A[:,0].sum(),A[:,2].sum()/A[:,0].sum(),A[:,3].sum()/A[:,0].sum())
    o,d,mi=f(A); sub=S[:,1].sum()/S[:,0].sum()
    # группировка по статьям в бутстрепе
    ks=[e[0] for e in old]; u=sorted(set(ks)); idx={q:[i for i,z in enumerate(ks) if z==q] for q in u}
    rg=np.random.default_rng(3); bb=[]
    for i in range(800):
        ii=[j for q in rg.choice(len(u),len(u)) for j in idx[u[q]]]; bb.append(f(A[ii])[2]*rg.choice(bs)*.0465)
    inc1=mi*SH*.0465; lo,hi=np.percentile(bb,[5,95])
    OUT[c]=(o*SH,d*SH,mi*SH,inc1,sub*SH)
    print(f'{c[:14]:14} n={len(old)} статей {len(u)} | просмотров {o*SH:.0f} дочит {d*SH:.0f} мин {mi*SH:.0f} | ₽/1000 просмотров {1000*mi/o*.0465:.0f} | заработала {inc1:.1f} ₽ ({lo:.1f}..{hi:.1f}) | прибыль при 5 ₽ {inc1-5:+.1f} ROI {100*(inc1-5)/5:+.0f}% ({100*(lo-5)/5:+.0f}..{100*(hi-5)/5:+.0f}) | подписок {sub*SH:.2f}')

# === 2. Порог отдачи для повторной стеллы ===
RATE=.0465; SH=3.46
def day(s): return dt.date.fromisoformat(s)
# эпизоды: подряд идущие дни буста статьи = одна стелла
MPR={}
for c in days:
    r=sum(e[3][2] for e in E if e[0][0]==c and '2026-11-15'<=e[1]<='2026-12-21'); m=sum(e[3][3] for e in E if e[0][0]==c and '2026-11-15'<=e[1]<='2026-12-21'); MPR[c]=m/max(1,r)
by=collections.defaultdict(list)
for e in E: by[e[0]].append(e)
EP=[]
for k,l in by.items():
    l.sort(key=lambda e:e[1]); cur=None
    for e in l:
        a=e[3]; mi=a[3] if a[3]>0 else a[2]*MPR[k[0]]; im=e[2][3] if a[3]>0 else e[2][2]*MPR[k[0]]
        if cur and (day(e[1])-day(cur['b'])).days==1 and len(cur['d'])<2: cur['b']=e[1]; cur['d'].append(e[1])
        else:
            cur=dict(k=k,c=k[0],a=e[1],b=e[1],d=[e[1]],sh=0,m=0,ish=0,im=0,sub=0); EP.append(cur)
        cur['sh']+=a[0];cur['m']+=mi;cur['ish']+=e[2][0];cur['im']+=im;cur['sub']+=e[2][4]
for e in EP: e['age']=(day(e['a'])-M[e['k']][0].date()).days
G2=collections.defaultdict(list)
for e in EP: G2[e['k']].append(e)
MEAN={c:sum(e['m'] for e in EP if e['c']==c and e['a']>='2026-11-15')/sum(e['sh'] for e in EP if e['c']==c and e['a']>='2026-11-15')*1000 for c in days}
BE=5/(SH*RATE); print('точка нуля: %.1f прибавочных минут на 1000 прибавочных показов'%BE)
P=[]
for k,l in G2.items():
    l.sort(key=lambda e:e['a'])
    for i,e in enumerate(l):
        if not i or not '2026-11-12'<=e['a']<='2026-12-23' or e['age']<5 or e['ish']<=0: continue
        q=l[:i]; s=sum(x['sh'] for x in q); m=sum(x['m'] for x in q)
        P.append((k[0],(m+3000*MEAN[k[0]]/1000)/(s+3000)*1000,e['ish'],e['im'],k))
RET=['Свои и чужие','Общая кухня','Маменька велела','Барская воля']
print('\nполосы, четыре канала с доходом: ROI внутри полосы')
for lo,hi in ((0,30),(30,35),(35,40),(40,45),(45,50),(50,60),(60,75),(75,300)):
    r=[]
    for cs in (RET,['Маменька велела','Барская воля'],['Свои и чужие','Общая кухня']):
        z=[p for p in P if p[0] in cs and lo<=p[1]<hi]
        r.append(f'n={len(z):3} {100*(sum(p[3] for p in z)/sum(p[2] for p in z)*1000/BE-1):+4.0f}%' if len(z)>3 else f'n={len(z):3}   -  ')
    print(f'  {lo}-{hi}: все {r[0]} | Маменька+Барская {r[1]} | Свои+Кухня {r[2]}')
z=[p for p in P if p[0] in RET]; X=np.array([[1,p[1]] for p in z]);y=np.array([p[3]/p[2]*1000 for p in z]);w=np.array([p[2] for p in z],float)
co=np.linalg.solve((X*w[:,None]).T@X,(X*w[:,None]).T@y); print('  линия: след = %.1f + %.2f × прошлая; ноль при прошлой %.0f'%(co[0],co[1],(BE-co[0])/co[1]))
rg=np.random.default_rng(1); u=sorted({p[4] for p in z}); ix={q:[i for i,p in enumerate(z) if p[4]==q] for q in u}; T=[]
for _ in range(500):
    ii=[j for q in rg.choice(len(u),len(u)) for j in ix[u[q]]]; a=np.linalg.solve((X[ii]*w[ii][:,None]).T@X[ii],(X[ii]*w[ii][:,None]).T@y[ii]); T.append((BE-a[0])/a[1])
print('  90%% интервал порога %.0f..%.0f'%tuple(np.percentile(T,[5,95])))
# правило: прошлая >= max(среднее канала, порог)
print()
for TH in (40,42,45):
  print('правило max(среднее канала,%d):'%TH,end=' ')
  for c in RET:
    a=[p for p in P if p[0]==c]; b=[p for p in a if p[1]>=max(TH,MEAN[c])]
    f=lambda z:100*(sum(p[3] for p in z)/sum(p[2] for p in z)*1000/BE-1)
    print(f'{c[:8]} {f(a):+.0f}% -> {f(b):+.0f}% (остаётся {len(b)} из {len(a)})',end=' | ')
  print()
