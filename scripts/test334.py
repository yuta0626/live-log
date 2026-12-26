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

from setlist_discovery import dated_list336,year_links336,normalized_rows328,review_ready330,conflict_terms329
exec(dedent(code[code.index('          def dated_song_table'):code.index('          def annual_wiki')]))
scope=lambda title:'Test' in title
rows=['<tr><th>No</th><th>曲名</th></tr>']
for n in range(1,9):
    if n==4:rows.append('<tr><td>-</td><td>MC①</td></tr>')
    if n==7:rows.append('<tr><td>—</td><td>アンコール</td></tr>')
    rows.append(f'<tr><td>{n}</td><td><strong>曲、{n}</strong></td></tr>')
page='<title>Test</title><h2>2024年8月3日(土)</h2><table>'+''.join(rows)+'</table><h2>2024年8月4日</h2>'
assert dated_song_table(page,date,scope)[0][-2:]==['(EN)曲、7','(EN)曲、8']
assert not dated_song_table(page.replace('<td>3</td>','<td>8</td>'),date,scope)
assert not dated_song_table(page.replace('Test','Test フェス'),date,scope)
mid=fragment.replace('M3.','<h2>5期生コーナー</h2>MC<br>スピーチ<br>M3.')
assert extract_explicit_m_blocks(mid)[0][2]=='song3'
assert not extract_explicit_m_blocks(mid+mid)
ol='<title>Test</title><p><strong>2024年08月03日(土)</strong></p><ol>'+''.join(f'<li>曲、{n}</li>' for n in range(6))+'</ol><p>アンコール：a、b、c（EN）</p>'
assert dated_list336(ol,date,scope,['a、b','c'])[0][-3:]==['曲、5','(EN)a、b','(EN)c']
assert not dated_list336(ol,date,scope,['a、b','c','a','b'])
base='https://www.livefans.jp/search/artist/123?year=2024'
cards='<title>Test</title>'+''.join(f'<h3 class="artistName"><a href="/events/{n}">公演</a></h3><p class="date">2024/08/0{n}</p>' for n in (2,3,4))
assert [x['url'] for x in year_links336(cards,base,date,['Test'])]==['https://www.livefans.jp/events/3']
assert not list(year_links336(cards,base,date,['Other']))
items=[dict(url='https://'+h+'.example/',eligibleForOrderComparison=True,songs=['a','b','c','d','e','(EN)f']) for h in 'abc']
items[2]['songs'].append('(EN)a')
assert not review_ready330(items,'Test',list('abcdef'))
assert conflict_terms329(items,'Test',list('abcdef'))==['a']
items[2]['songs']=['a（1・2期生、センター：真夏）','b（浴衣ver.、センター：遠藤）','c','d','e','(EN)f']
assert normalized_rows328(items,'Test',list('abcdef'))[2][1][:2]==['a','b']
print('336 day boundaries, corner continuation, inline punctuation, year cards, repeat and credit safety passed')
group=r('Test',str(date))
group['sources']=[dict(url='https://archive.example/?p=17',eligibleForOrderComparison=True,songs=['test'],articleDates336=[str(date),'2024-08-04'])]
next_day=hints('Test','2024-08-04',build(dict(searches=[group]),''))
assert len(next_day)==1 and 'songs' not in next_day[0]
assert dated_list336('<title>Test</title><p><strong>2024年08月02日</strong></p><ol><li>前日</li></ol>'+ol,date,scope,['a、b','c'])
tour_pattern=eval(next(line.split('=',1)[1] for line in code.splitlines() if line.strip().startswith('tour_pattern=')))
assert re.search(tour_pattern,'2024/8/3(土) 愛知公演 テストホール\nOPEN 17:00').group('venue')=='テストホール'
from setlist_discovery import check_archive336,tour_links336
split336=[dict(url='https://one.example/',eligibleForOrderComparison=True,songs=['a','b','c','d','e','(EN)f']),dict(url='https://two.example/',eligibleForOrderComparison=True,songs=['a','b、c','d','e','(EN)f'])]
assert normalized_rows328(split336,'Test',['b、c'])[0][1]==['a','b、c','d','e','f']
assert normalized_rows328(split336,'Test',['b、c','b'])[0][1][1]=='b'
assert normalized_rows328(split336[:1],'Test',['b、c'])[0][1][1]=='b'
assert list(tour_links336('<a href="/abc">Blue Horizon 全公演セトリ</a>','https://site.example/','Test TOUR 2024 Blue Horizon',['Test'],date))
assert not list(tour_links336('<a href="/abc">別のツアー セトリ</a>','https://site.example/','Test TOUR 2024 Blue Horizon',['Test'],date))
