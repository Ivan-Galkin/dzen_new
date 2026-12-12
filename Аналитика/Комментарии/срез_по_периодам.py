import json,re,sys
M={'января':1,'февраля':2,'марта':3,'апреля':4,'мая':5,'июня':6,'июля':7,'августа':8,'сентября':9,'октября':10,'ноября':11,'декабря':12}
def d(day):
    if day=='Сегодня': return (12,12)
    if day=='Вчера': return (12,11)
    m=re.match(r'(\d+) (\w+)',day); return (M[m.group(2)],int(m.group(1)))
CAT={
 'повтор':r'одно и то же|одно и тоже|под копирк|из рассказа в рассказ|во всех рассказах|все рассказы|шаблон|имена (другие|меняются)|уже читал|не первый (раз|рассказ)|очередн|опять|снова|в который раз|повторя',
 'ИИ':r'\bИИ\b|нейросет|программ[аы]? для',
 'терпила':r'терпил|тряпк|бессловесн|ценить|себя (надо|нужно)|я бы ушла|зачем такой муж|прощает|простила|блаженн|бесхребет',
 'эпоха':r'совк|царе Горохе|средневеков|брехн|очерн|такого не было|не могло быть|в \d\d[- ]?(х|м|ом)? год|\d{4} год|бред',
 'молва':r'поверил[иа]? |отвернул|сплетн|гадюшник|при всех|на всю (деревню|кухню|квартиру)|флюгер',
 'тепло':r'до сл[её]з|душевн|добрый рассказ|светл|т[её]пл|плакал|прослез|обревел|реву',
}
chans=sys.argv[1:]
print('канал       период     ст  комм '+' '.join(f'{k:>8}' for k in CAT))
for c in chans:
    r=json.load(open(c+'.json'))
    first={}
    for x in r:
        dt=d(x['day']); first[x['title']]=min(first.get(x['title'],(13,0)),dt)
    def per(t):
        m,dd=first[t]
        if (m,dd)<(11,1): return '1 до 31.10'
        if (m,dd)<(11,16): return '2 01-15.11'
        return '3 с 16.11'
    groups={}
    for x in r:
        if x['reply']: continue
        groups.setdefault(per(x['title']),[]).append(x)
    for p in sorted(groups):
        g=groups[p]; n=len(g); st=len(set(x['title'] for x in g))
        cells=[]
        for k,rx in CAT.items():
            hit=[x for x in g if re.search(rx,x['text'],re.I)]
            cells.append(f"{100*len(hit)/n:4.0f}%{sum(x['likes'] for x in hit):>4}")
        print(f'{c:10} {p:10} {st:3} {n:4} '+' '.join(f'{x:>8}' for x in cells))
