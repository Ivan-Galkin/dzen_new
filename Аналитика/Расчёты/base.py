"""Общая основа расчётов аналитика: дневные выгрузки, журнал стелл, таблицы каналов. Подключать: from base import *

ряд[k][день] = (показы, открытия, дочитывания); мета[k] = (дата выхода, заголовок); k = (канал, ссылка Студии).
win(k, 0, 1): двое суток, win(k, 0, 6): семь дней; четвёртое число: скольких дней ещё нет в выгрузке.
match(канал, номера, с_даты): номер рассказа -> k. Кеш выгрузок во временной папке, при новых файлах пересчитывается сам.
"""
import hashlib,tempfile
import importlib.util,sys,re,os,glob,datetime as dt,statistics as st,collections,difflib,warnings,pickle
warnings.filterwarnings('ignore'); sys.dont_write_bytecode=True
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
spec=importlib.util.spec_from_file_location('s',R+'/Аналитика/Стеллы/стеллы.py'); S=importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
_f=sorted(glob.glob(R+'/Аналитика/Выгрузки/**/*.xlsx',recursive=True))
_c=os.path.join(tempfile.gettempdir(),'dzen_дни_'+hashlib.md5(repr([(f,os.path.getsize(f),os.path.getmtime(f)) for f in _f]).encode()).hexdigest()[:12]+'.pkl')
if os.path.exists(_c): дни,=pickle.load(open(_c,'rb'))
else:
    дни=S.читать_выгрузки(); pickle.dump((дни,),open(_c,'wb'))
ряд,мета,посл=S.собрать(дни)
жур=collections.defaultdict(list)
for x in S.читать_журнал(): жур[(x['канал'],x['ссылка'])].append(x)
норм=lambda t: re.sub(r'[^а-яa-z0-9 ]','',str(t).lower().replace('ё','е')).strip()
FOLD={'Свои и чужие':'Рассказы','Общая кухня':'Общая кухня','Маменька велела':'Маменька велела','Барская воля':'Барская воля','Анастасия Лазурная':'Анастасия Лазурная','Тётя Айгуль':'Тётя Айгуль','ЖЖИ | Жизненные женские истории':'ЖЖИ'}
def table(c):
    out={}
    for l in open(f'{R}/{FOLD[c]}/00_НАЧНИ-ОТСЮДА.md',encoding='utf-8'):
        m=re.match(r'\|\s*(\d+)\s*\|([^|]+)\|(.*)',l)
        if m: out[int(m[1])]=(m[2].strip(),m[3])
    return out
def match(c,nums,since):
    """номер -> ключ статьи. Сначала точное совпадение, потом близкое (владелец мог поменять заголовок)."""
    T=table(c); arts=[(k,норм(мета[k][1])) for k in мета if k[0]==c and str(мета[k][0].date())>=since]
    res={}; low=[]
    for n in nums:
        if n not in T: continue
        t=норм(T[n][0].split(' / ')[0])
        ex=[k for k,a in arts if a==t]
        if not ex:
            cand=sorted(((difflib.SequenceMatcher(None,a[:len(t)+15],t).ratio(),k) for k,a in arts),reverse=True)[:1]
            if cand and cand[0][0]>=0.72: ex=[cand[0][1]]; low.append((n,round(cand[0][0],2),T[n][0][:60],мета[cand[0][1]][1][:70]))
        if ex: res[n]=min(ex,key=lambda k:мета[k][0])
    return res,low
def win(k,a,b,noboost=False):
    d0=мета[k][0].date(); бу=S.дни_буста(k,ряд,мета,жур.get(k,[])) if noboost else set()
    p=o=r=0; miss=0
    for i in range(a,b+1):
        x=str(d0+dt.timedelta(i))
        if x>посл[k[0]]: miss+=1; continue
        if x in бу: continue
        v=ряд[k].get(x)
        if v: p+=v[0];o+=v[1];r+=v[2]
    return p,o,r,miss
def stel(k): return ','.join(x['дата_стеллы'][8:] for x in жур.get(k,[]))
