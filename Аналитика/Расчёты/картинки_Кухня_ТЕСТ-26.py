"""ТЕСТ-26: сепия 180–189 против живописи в «Кухне» и фон других каналов. С 190 снова живопись: группы поправить."""
from base import *
med=lambda x: st.median(list(x)) if x else float('nan'); pct=lambda a,b: a/b*100 if b else float('nan')
c='Общая кухня'; M,low=match(c,list(range(140,195)),'2026-11-20'); print('неточные',low)
rows={}
for n,k in sorted(M.items()):
    a=win(k,0,0); b=win(k,0,1); rows[n]=(мета[k][0],a,b,k)
    if n>=160: print(n,f'{мета[k][0]:%d.%m}','день1 пок %d CTR %.0f откр %d | 2 дня пок %d CTR %.0f откр %d%s'%(a[0],pct(a[1],a[0]),a[1],b[0],pct(b[1],b[0]),b[1],' (неполн)' if b[3] else ''),'доч %.0f'%pct(b[2],b[1]),мета[k][1][:45],'стелла '+stel(k) if stel(k) else '')
def g(nm,ns,full=True):
    q=[rows[n] for n in ns if n in rows and (not full or rows[n][2][3]==0)]
    print(f'{nm}: n={len(q)} 2 дня: пок {med([x[2][0] for x in q]):.0f} CTR {med([pct(x[2][1],x[2][0]) for x in q]):.1f} (сумма {pct(sum(x[2][1] for x in q),sum(x[2][0] for x in q)):.1f}) откр {med([x[2][1] for x in q]):.0f} | день 1: пок {med([x[1][0] for x in q]):.0f} CTR {med([pct(x[1][1],x[1][0]) for x in q]):.1f} откр {med([x[1][1] for x in q]):.0f} доч {med([pct(x[2][2],x[2][1]) for x in q]):.0f}')
g('живопись, короткие 151–163',range(151,164)); g('живопись 164–173',range(164,174)); g('живопись 174–179',range(174,180)); g('сепия 180+ полные 2 дня',range(180,195)); 
q=[n for n in rows if n>=180]; print('день 1, все сепии:',len(q),'CTR %.1f откр %.0f'%(med([pct(rows[n][1][1],rows[n][1][0]) for n in q]),med([rows[n][1][1] for n in q])))
T=lambda n:n%4 in(1,2)
g('сепия с текстом',[n for n in rows if n>=180 and T(n)]); g('сепия без текста',[n for n in rows if n>=180 and not T(n)])
g('сепия год',[n for n in rows if n>=180 and n%2]); g('сепия без года',[n for n in rows if n>=180 and not n%2])
print('фон: медиана 2 дня')
for cc in ('Маменька велела','Барская воля','Свои и чужие','Общая кухня'):
    for a,b in (('2026-12-10','2026-12-14'),('2026-12-15','2026-12-17'),('2026-12-18','2026-12-21')):
        r=[win(k,0,1) for k in мета if k[0]==cc and a<=str(мета[k][0].date())<=b]; r=[x for x in r if x[0]>=150]
        if r: print('  ',cc[:8],a[5:],b[5:],'n',len(r),'пок %.0f CTR %.1f откр %.0f'%(med([x[0] for x in r]),med([pct(x[1],x[0]) for x in r]),med([x[1] for x in r])))
