"""Третий рассказ в день: открытия за двое суток в дни с 3–4 рассказами против дней с двумя (соседи ±4 дня), четыре ретро-канала.

Запуск: python3 -B Аналитика/Расчёты/третий_рассказ.py
"""
import sys,os,random; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from base import *
C=[next(x for x in FOLD if FOLD[x]==f) for f in ('Рассказы','Общая кухня','Маменька велела','Барская воля')]
for lo,hi in (('2026-12-05','2026-12-24'),('2026-11-08','2026-12-24')):
    A={2:[],3:[]}; T3=[]
    for c in C:
        D=collections.defaultdict(list)
        for k in мета:
            if k[0]==c and lo<=str(мета[k][0].date())<=hi: D[мета[k][0].date()].append(win(k,0,1)[1])
        for d,v in D.items():
            nb=[(e,x) for e in D for x in D[e] if 0<abs((e-d).days)<=4 and len(D[e])==2]
            if len(nb)<6 or len(v) not in (2,3,4): continue
            r=st.median(v)/max(st.median(x for _,x in nb),1); s=sum(v)/max(st.median(sum(D[e]) for e in {e for e,_ in nb}),1)
            A[2 if len(v)==2 else 3].append((r,s))
    random.seed(3); a2=[x[0] for x in A[2]]; a3=[x[0] for x in A[3]]; n=len(a3)
    z=sorted(st.median(random.sample(a2,n)) for _ in range(6000)) if len(a2)>n else None
    print(lo,hi,'| дней по 2:',len(a2),'медиана на рассказ x%.2f, за день x%.2f'%(st.median(a2),st.median(x[1] for x in A[2])),'| дней по 3–4:',n,'на рассказ x%.2f, за день x%.2f'%(st.median(a3),st.median(x[1] for x in A[3])),'| случайно на рассказ 5–95%%: x%.2f–x%.2f, доля не выше: %.1f%%'%(z[300],z[5700],100*sum(x<=st.median(a3) for x in z)/6000))
