"""ЖЖИ: показы, открытия, CTR и дочитывания наших рассказов за двое суток и за семь дней (ТЕСТ-30). Даты конца выгрузок поправить."""
from base import *
C='ЖЖИ | Жизненные женские истории'
med=lambda a: round(st.median(a),1) if a else 0
T=table(C); m,_=match(C,sorted(T),'2026-12-09')
a2=[];a7=[]
for n,k in sorted(m.items()):
    d0=мета[k][0].date(); 
    def w(N):
        p=o=r=0
        for x,v in ряд[k].items():
            if len(x)==10 and 0<=(dt.date.fromisoformat(x)-d0).days<N: p+=v[0];o+=v[1];r+=v[2]
        return p,o,r
    age=(dt.date(2026,12,22)-d0).days
    if age>=1: a2.append((n,)+w(2))
    if age>=6: a7.append((n,)+w(7))
c=[100*o/p for n,p,o,r in a2 if p>=50]
print('2 дня n',len(a2),'показы',med([x[1] for x in a2]),'откр',med([x[2] for x in a2]),'CTR>=50 n',len(c),med(c))
print('7 дней n',len(a7),[x[0] for x in a7],'показы',med([x[1] for x in a7]),'откр',med([x[2] for x in a7]),'дочит мед',med([100*x[3]/x[2] for x in a7 if x[2]]))
print([(x[0],x[1],x[2],x[3],round(100*x[3]/x[2])) for x in a7])
print('общ',round(100*sum(x[3] for x in a7)/sum(x[2] for x in a7),1))
for lim in (50,100): 
    q=[100*x[3]/x[2] for x in a7 if x[2]>=lim]; print(lim,len(q),med(q))
