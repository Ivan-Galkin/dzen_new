"""Оценка агента dinamika против дочитываний ЖЖИ. Верхний номер поправить."""
from base import *
c='ЖЖИ | Жизненные женские истории'; T=table(c); M,_=match(c,list(range(1,23)),'2026-12-09'); v=[]
for n in range(1,23):
    m=re.search(r'динамика\s*:?\s*(\d+)',T[n][1],re.I) if n in T else None
    o=win(M[n],0,30) if n in M else None
    print(n,'динамика',m[1] if m else None, (f'открытий {o[1]} дочитали {o[2]/o[1]*100:.0f}%' if o and o[1] else 'не вышел'))
    if m and o and o[1]>=80: v.append((int(m[1]),o[2]/o[1]*100,o[1]))
print('от 80 открытий:',len(v))
for g in sorted({x[0] for x in v}): q=[x[1] for x in v if x[0]==g]; print('  оценка',g,'n',len(q),'медиана дочит',round(st.median(q)),[round(z) for z in q])
def rk(a): s=sorted(a); return [ (s.index(x)+len(s)-1-s[::-1].index(x))/2 for x in a]
a,b=rk([x[0] for x in v]),rk([x[1] for x in v]); print('ранговая связь',round(st.correlation(a,b),2))
# устойчивость ТЕСТ-25 Барская: отдельно по длинным/обычным заголовкам
