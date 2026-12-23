"""Рассказы со строками места и времени против соседей: дочитывания за семь дней. Для проверки года цифрами."""
from base import *
med=lambda x: st.median(list(x)) if x else float('nan')
stamp=re.compile(r'^\*[^*\n]{4,70}\*$',re.M); YR=re.compile(r'(год|(сорок|пятьдесят|шестьдесят|семьдесят|восемьдесят|тридцать|двадцать|девян)[а-я]* [а-я]+(ого|его|ом|ем)|\d{4})')
rows=[]
for c,folder in FOLD.items():
    T=table(c); nums=[n for n in T]
    M,low=match(c,nums,'2026-10-25')
    for n,k in M.items():
        fs=glob.glob(f'{R}/{folder}/Рассказ-{n}_ГОТОВО-К-ВСТАВКЕ.md') or glob.glob(f'{R}/{folder}/Рассказ-{n}.md')
        if not fs: continue
        t=open(fs[0],encoding='utf-8').read(); L=len(re.sub(r'```.*?```','',t,flags=re.S))
        s=[x for x in stamp.findall(t) if YR.search(x.lower()) and 'Изображ' not in x]
        w=win(k,0,6)
        if w[1]>=200: rows.append((c,n,L,len(s),100*w[2]/w[1],w[1],'перебивк' in T[n][1].lower(),'хроник' in T[n][1].lower(),bool(re.search(r'\bлинии|две линии',T[n][1].lower())),k,мета[k][0].date(),w[3]))
print('рассказов',len(rows))
def cmp(nm,f):
    d=[]
    for r in rows:
        if f(r):
            q=[x[4] for x in rows if x[0]==r[0] and not f(x) and x[3]==0 and abs(x[2]-r[2])<=0.25*r[2] and abs((x[10]-r[10]).days)<=12]
            if len(q)>=3: d.append((r[4]-med(q),r[0][:7],r[1],r[2],r[3],round(r[4]),round(med(q)),len(q),r[5]))
    print(nm,'n',len(d),'медиана разницы дочитываний, п.: %.1f'%med([x[0] for x in d]),'хуже соседей:',sum(x[0]<0 for x in d))
    return d
a=cmp('строки места и времени (2+)',lambda r:r[3]>=2)
cmp('форма перебивка',lambda r:r[6]); cmp('форма хроника',lambda r:r[7]); cmp('форма линии',lambda r:r[8]); cmp('длина 15000+ без строк',lambda r:r[2]>=15000 and r[3]==0)
for x in sorted(a)[:25]: print('  %+.0f %s %d знаков %d строк %d дочитали %d соседи %d (n %d) откр %d'%x)
print('=====')
dg={}
for c,folder in FOLD.items():
    for x in a:
        if x[1]==c[:7]:
            t=open((glob.glob(f'{R}/{folder}/Рассказ-{x[2]}_ГОТОВО-К-ВСТАВКЕ.md') or glob.glob(f'{R}/{folder}/Рассказ-{x[2]}.md'))[0],encoding='utf-8').read()
            s=[y for y in stamp.findall(t) if YR.search(y.lower())]
            dg[(x[1],x[2])]=(sum(bool(re.search(r'\d{4}',y)) for y in s),s[:3])
D=[x for x in a if dg[(x[1],x[2])][0]>=1]; W=[x for x in a if dg[(x[1],x[2])][0]==0]
print('год цифрами n',len(D),'медиана %.1f'%med([x[0] for x in D]),'| словами n',len(W),'медиана %.1f'%med([x[0] for x in W]))
for x in D: print('  цифры',x[1],x[2],'%+.0f'%x[0],dg[(x[1],x[2])])
for lo,hi in ((2,3),(4,5),(6,20)):
    q=[x[0] for x in a if lo<=x[4]<=hi]; print(f'строк {lo}–{hi}: n {len(q)} медиана {med(q):.1f}')
o=[x[0] for x in a if x[8]>=2000]; print('с 2000+ открытий n',len(o),'медиана %.1f'%med(o))
