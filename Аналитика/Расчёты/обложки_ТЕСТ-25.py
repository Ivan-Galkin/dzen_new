"""ТЕСТ-25 «Яркие обложки»: CTR за двое суток до и после, «Барская» с контролем. «Анастасию» с 112 и «Айгуль» с 97 не брать (крупные лица)."""
from base import *
med=lambda x: st.median(x) if x else float('nan')
pct=lambda a,b: a/b*100 if b else float('nan')
# канал: первый номер с яркой обложкой, для контроля граница по дате
first={'ЖЖИ | Жизненные женские истории':10,'Анастасия Лазурная':96,'Тётя Айгуль':80,'Барская воля':103}
res={}
for c,n0 in first.items():
    T=table(c); M,low=match(c,[n for n in T if n>=n0-30],'2026-11-25')
    def grp(ns,lim):
        v=[]
        for n in ns:
            if n in M:
                p,o,r,m=win(M[n],0,1)
                if p>=150 and m==0: v.append((n,pct(o,p),p,pct(r,o)))
        return v
    new=grp([n for n in sorted(M) if n>=n0],0)[:20]; old=grp([n for n in sorted(M) if n<n0],0)[-14:]
    print(c,'новых',len(new),'CTR',round(med([x[1] for x in new]),1),'пок',med([x[2] for x in new]),'доч',round(med([x[3] for x in new])),'| старых',len(old),'CTR',round(med([x[1] for x in old]),1),'пок',med([x[2] for x in old]),'доч',round(med([x[3] for x in old])))
    if new and old:
        res[c]=med([x[1] for x in new])-med([x[1] for x in old])
        rng=(min(мета[M[x[0]]][0].date() for x in new),max(мета[M[x[0]]][0].date() for x in new),min(мета[M[x[0]]][0].date() for x in old),max(мета[M[x[0]]][0].date() for x in old)); print('   дни',*map(str,rng),'прирост',round(res[c],1),'номера',[x[0] for x in new])
        if c=='Барская воля':
            for cc in ('Свои и чужие','Маменька велела'):
                f=lambda a,b:[pct(*win(k,0,1)[1::-1]) for k in мета if k[0]==cc and a<=мета[k][0].date()<=b and win(k,0,1)[0]>=150 and win(k,0,1)[3]==0]
                a=f(rng[0],rng[1]);b=f(rng[2],rng[3]); print('   контроль',cc,len(a),round(med(a),1),len(b),round(med(b),1),'прирост',round(med(a)-med(b),1))
