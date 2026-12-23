"""«Свои»: подписки на 250 дочитываний не подписчиков (две папки выгрузок)."""
from base import *
import openpyxl
from concurrent.futures import ProcessPoolExecutor
def rd(f):
    d=re.search(r'(\d{4}-\d\d-\d\d)_(\d{4}-\d\d-\d\d)',f)
    if d[1]!=d[2]: return None
    w=openpyxl.load_workbook(f); out={}
    for sh in ('Статистика','Дзен'):
        rs=list(w[sh].iter_rows(values_only=True)); h=next((i for i,r in enumerate(rs) if r and any('сылк' in str(x) for x in r if x)),None)
        if h is None: continue
        H=[str(x) for x in rs[h]]; u=H.index('Ссылка на публикацию'); ix=[H.index(n) if n in H else None for n in ('Показы','Открытия','Дочитывания и просмотры','Подписки','Комментарии')]
        for r in rs[h+1:]:
            if r[u]: out[(sh,r[u])]=[(r[i] or 0) if i is not None else 0 for i in ix]
    return d[1],out
if __name__=='__main__':
    c='Свои и чужие'
    def load(root): 
        fs=[f for f in glob.glob(f'{R}/Аналитика/{root}/{c}/dzen_stat_*.xlsx') if re.search(r'2026-1[12]-\d\d_',f)]
        with ProcessPoolExecutor(8) as ex: return dict(x for x in ex.map(rd,fs) if x)
    A,P=load('Выгрузки'),load('Выгрузки_подписчики'); print('дней всего',len(A),'подписчики',len(P),min(P),max(P))
    med=lambda x: st.median(list(x)) if x else float('nan'); rows=[]; TS=TR=0
    for k in мета:
        if k[0]!=c: continue
        u=k[1]; d=str(мета[k][0].date())
        if d in A and d in P and ('Дзен',u) in A[d]:
            a=A[d][('Дзен',u)]; s=A[d][('Статистика',u)][3]; p=P[d].get(('Дзен',u),[0]*5); nr=a[2]-p[2]; no=a[1]-p[1]
            if nr>=100: rows.append((s/nr*250,s,nr,no,nr/max(no,1)*100,p[1],p[2]/max(p[1],1)*100,k))
    for d in P:
        if d in A:
            for (sh,u),a in A[d].items():
                if sh=='Дзен': TR+=a[2]-P[d].get(('Дзен',u),[0]*5)[2]
                else: TS+=a[3]
    print('канал всего за',len(P),'дней: подп на 250 доч неподп %.2f'%(TS/TR*250))
    print('день выхода n',len(rows),'сумма: %.2f'%(sum(r[1] for r in rows)/sum(r[2] for r in rows)*250),'медиана %.2f'%med([r[0] for r in rows]),'доч%% неподп медиана %.0f'%med([r[4] for r in rows]))
    big=[r for r in rows if r[2]>=1500]; print('с 1500+ доч неподп n',len(big),'сумма %.2f'%(sum(r[1] for r in big)/sum(r[2] for r in big)*250))
    for r in sorted(big,key=lambda r:-r[0])[:12]: print('  %.2f подп %d доч неподп %d (%.0f%%) %s %s'%(r[0],r[1],r[2],r[4],str(мета[r[7]][0].date())[5:],мета[r[7]][1][:45]))
    for r in rows:
        if 'ждивенк' in мета[r[7]][1] or 'Детдомовской велели' in мета[r[7]][1]: print('>>',мета[r[7]][1][:40],[round(x,2) for x in r[:7]],'место по мере среди 1500+:',1+sum(q[0]>r[0] for q in big),'из',len(big))
