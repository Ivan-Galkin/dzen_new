"""Байки «Барской» против обычных рассказов того же месяца (02–24.11.2026) с таким же числом открытий.

Каждой байке берутся 8 обычных ноябрьских рассказов, ближайших по открытиям за всё время; 4000 случайных наборов дают разброс.
Запуск: python3 -B Аналитика/Расчёты/байки.py
"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from юмор import *
import random,math
if __name__=='__main__':
    random.seed(3); c='Барская воля'; окно=lambda x: dt.date(2026,11,1)<=x['d']<=dt.date(2026,11,25)
    B=[x for x in X if x['c']==c and x['v']=='байка' and окно(x)]; O=[x for x in X if x['c']==c and x['v'] not in('байка','ирония') and окно(x) and x['all'][1]>=80]
    near={x['n']:sorted(O,key=lambda y:abs(math.log(y['all'][1]/x['all'][1])))[:8] for x in B}
    print('баек',len(B),'обычных',len(O),'открытия, медиана:',st.median(x['all'][1] for x in B),st.median(x['all'][1] for x in O))
    for nm,j in (('дочитали',2),('комментарии',3),('подписки',4),('лайки',5)):
        f=sum(x['all'][j] for x in B); e=sum(x['all'][1]*sum(y['all'][j] for y in near[x['n']])/sum(y['all'][1] for y in near[x['n']]) for x in B)
        v=sorted(sum(x['all'][1]*y['all'][j]/y['all'][1] for x in B for y in [random.choice(near[x['n']])]) for _ in range(4000))
        print(f"{nm}: факт {f}, ожидаемо {e:.0f} (x{f/e:.2f}), обычный разброс {v[200]:.0f}-{v[3800]:.0f}; в среднем на рассказ {f/len(B):.1f} против {sum(x['all'][j] for x in O)/len(O):.1f}")
