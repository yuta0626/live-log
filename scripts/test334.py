import datetime,json
from index334 import build,hints,merge
def r(artist,date='2024-01-01',when='2'):
    return dict(artist=artist,date=date,searchedAt=when,sources=[])
a,b=r('BUMP'),r('乃木坂')
data=dict(searches=[r('BUMP',when='1'),b],progress331=[a,b])
merge(data,a)
assert data['searches']==[b,a] and data['progress331']==[b]
try:merge(data,r('BUMP',when='0'))
except ValueError:pass
else:raise AssertionError('stale update')
csv='livedate,liveid,starttime,liveseries,stage,region\n2024-01-01,1,12:00,TOUR,DOME,A\n2024-01-01,2,17:00,TOUR,DOME,A'
index=build(data,csv)
assert len(index['schedule'][a['date']])==2
assert hints('乃木坂',a['date'],index) and not hints('BUMP',a['date'],index)
print('334 isolated merge, stale event and date index passed')
from pathlib import Path
from html.parser import HTMLParser
from textwrap import dedent
import re,unicodedata
code=Path('.github/workflows/discover-setlists.yml').read_text()
for first,last in [('class PageText','def official_schedule_rows'),('def extract_explicit_m_blocks','def extract_circled_blocks')]:
    exec(dedent(code[code.index('          '+first):code.index('          '+last)]))
artist='Test'
date=datetime.date(2024,8,3)
fragment='<title>Test</title><h2>Day2</h2>日程: 2024年8月3日<br>'+''.join(f'M{i}. song{i}<br>' for i in range(1,8))+'EN1. end<br>アンコール終了<br>WEN1. song1<h2>Other</h2>M1. other'
meta={}
assert extract_explicit_m_blocks(fragment,meta)[0][-1]=='(EN)song1' and meta['doubleEncoreRawIndex334']==8
assert not extract_explicit_m_blocks(fragment.replace('WEN1','WEN2'))
assert not extract_explicit_m_blocks(fragment.replace('8月3','8月2'))
legacy=r('乃木坂')
del legacy['searchedAt']
updated=r('乃木坂')
assert merge(dict(searches=[legacy,a]),updated)['searches']==[a,updated]
gap={}
assert extract_explicit_m_blocks(fragment.replace('EN1. end','EN2. end'),gap)
assert gap['sequenceGap335']==[(1,2)]
from setlist_discovery import schedule335,defer335
assert not schedule335(Path('data/sakamichi-nsetlist.csv'),'BUMP OF CHICKEN',date)
weak=dict(url='https://site.example/category/music',discoveryOnly=True)
assert defer335(weak,['Test'],date,dict(attempted=20,success=0),False)
assert not defer335(weak,['Test'],date,dict(attempted=20,success=0),True)
