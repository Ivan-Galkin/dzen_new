"""Нужны ли пары одного дня и какая разница между группами случайна (27.12.2026, вопрос владельца).

1. Разброс открытий за двое суток: внутри одного дня против соседних дней (±4) того же канала.
2. Случайный разброс отношения медиан, если рассказы канала поделить на две группы наугад.
Рассказы с 20.11, без вторых глав, двое суток полные. Запуск: python3 -B шум_групп.py
"""
from base import *
import random,math
random.seed(1)
for c in ['Свои и чужие','Общая кухня','Маменька велела','Барская воля','ЖЖИ | Жизненные женские истории','Анастасия Лазурная','Тётя Айгуль']:
    A=[]
    for k in мета:
        if k[0]!=c or str(мета[k][0].date())<'2026-11-20' or re.search(r'(глава|часть)\s*2',мета[k][1].lower()): continue
        p,o,r,m=win(k,0,1)
        if m or p<50: continue
        A.append((мета[k][0].date(),math.log(o+1),o,p))
    same=[abs(a[1]-b[1]) for i,a in enumerate(A) for b in A[i+1:] if a[0]==b[0]]
    near=[abs(a[1]-b[1]) for i,a in enumerate(A) for b in A[i+1:] if 1<=abs((a[0]-b[0]).days)<=4]
    f=lambda x: math.exp(st.median(x)) if x else float('nan')
    print(f'{c[:20]:20} n={len(A)} | типичная разница двух рассказов: в один день x{f(same):.2f} (пар {len(same)}), через 1-4 дня x{f(near):.2f} (пар {len(near)})')
    D=[a for a in A if str(a[0])>='2026-12-08'] if len([a for a in A if str(a[0])>='2026-12-08'])>=14 else A
    for n in (6,10):
        if len(D)<2*n: continue
        q=[]
        for _ in range(4000):
            s=random.sample(D,2*n); q.append(st.median(x[2] for x in s[:n])/max(1,st.median(x[2] for x in s[n:])))
        q.sort(); w=[]
        for _ in range(4000):
            s=random.sample(D,2*n); f2=lambda z: 100*st.median(x[2]/x[3] for x in z); w.append(f2(s[:n])-f2(s[n:]))
        w.sort()
        print(f'    группы {n} на {n} (рассказов {len(D)}): открытия случайно x{q[200]:.2f}-{q[3800]:.2f}, CTR случайно {w[200]:+.1f}..{w[3800]:+.1f} пункта')
