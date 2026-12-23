"""ТЕСТ-31: заголовок от «я» против соседей своего канала не дальше четырёх дней, без советов и вопросов. Рассказы Гуру ЖЖИ 34–43 перед итогом убрать."""
from base import *
med=lambda a: round(st.median(a),1) if a else None
def ya(t):
    s=re.sub(r'«[^»]*»|"[^"]*"',' ',t)
    return bool(re.search(r'\b(я|мне|меня|мной|мой|моя|моё|мое|мою|моей|моего|моему|мои|моих|моим|моем|моём|нас|нам|наш|наша|наши|нашу|нашей)\b',s.lower()))
def allt(k,lo=300):
    p=o=r=0
    for v in ряд[k].values(): p+=v[0];o+=v[1];r+=v[2]
    return p,o,r
lab=re.compile(r'^(почему|отчего|зачем|подборка|миф|отвеча|ответ|дневник|что было|как было|\d+ |пять |записи|мне \d)',re.I)
M=['Анастасия Лазурная','Тётя Айгуль','ЖЖИ | Жизненные женские истории']
def cmpnear(c,days,metric,cases=True):
    ks=[k for k in мета if k[0]==c and not (cases and lab.match(мета[k][1]))]
    d=[]
    for k in ks:
        if not ya(мета[k][1]): continue
        near=[j for j in ks if not ya(мета[j][1]) and abs((мета[j][0].date()-мета[k][0].date()).days)<=days]
        a=metric(k); b=[metric(j) for j in near]; b=[x for x in b if x is not None]
        if a is None or len(b)<2: continue
        d.append(a-st.median(b))
    return len(d),sum(x>0 for x in d),med(d)
ctr_all=lambda k: 100*allt(k)[1]/allt(k)[0] if allt(k)[0]>=500 else None
def ctr2(k):
    w=win(k,0,1); return 100*w[1]/w[0] if w[3]==0 and w[0]>=50 else None
def ratio_op(k): return allt(k)[1]
def doch(k): return 100*allt(k)[2]/allt(k)[1] if allt(k)[1]>=50 else None
for c in M:
    ks=[k for k in мета if k[0]==c]
    print('==',c,'заголовков от я:',sum(ya(мета[k][1]) for k in ks),'из',len(ks))
    for nm,f in (('CTR всё',ctr_all),('CTR 2 дня',ctr2),('открытия',ratio_op),('дочит',doch)):
        print('  ',nm,'n, выше соседей, медиана разницы',cmpnear(c,4,f))
for c in M[:2]:
    print('--',c)
    for k in sorted((k for k in мета if k[0]==c and ya(мета[k][1])),key=lambda k:мета[k][0]):
        a=allt(k); print(str(мета[k][0].date())[5:],a[0],a[1],f'{100*a[1]/max(a[0],1):.1f}%',f'{100*a[2]/max(a[1],1):.0f}%',мета[k][1][:90])
