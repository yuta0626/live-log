import datetime
import urllib.error
from setlist_discovery import seeds, discover_links, PublicAccess, canonical
d=datetime.date(2016,7,16)
names=('BUMP OF CHICKEN','BUMP')
history=[dict(artist='BUMP',date=str(d),successfulUrls=[dict(url='https://cache.example/exact',successfulUrl=True)],sources=[dict(url='https://new.example/pending')])]
rows=seeds(names,d,history)
assert rows[0]['url']=='https://cache.example/exact' and rows[0]['searchRelevance']==100
assert any(x['url']=='https://new.example/pending' for x in rows)
assert len({x['url'] for x in rows})==len(rows)
assert any('dailysetlist.net/?s=' in x['url'] for x in seeds(('Other Artist',),d,[]))
assert not canonical('http://example.com')
assert canonical('https://example.com/a?utm_source=x#part')=='https://example.com/a'
body='<a href="https://new.example/bump/2016-07-16-setlist">BUMP OF CHICKEN 2016/7/16 セトリ</a><a href="/login">login</a>'
links=discover_links(body,'text/html','https://cache.example/',names,d,True)
assert len(links)==1 and links[0]['url'].startswith('https://new.example/')
xml='<sitemapindex><sitemap><loc>https://cache.example/post-sitemap.xml</loc></sitemap></sitemapindex>'
assert discover_links(xml,'application/xml','https://cache.example/sitemap.xml',names,d,True)[0]['discoveryOnly']
clock=[0]; requests=[]
def raw(url,limit):
    requests.append(url)
    if url.endswith('/robots.txt'): return 'User-agent: *\nDisallow: /private\nCrawl-delay: 3','text/plain'
    if url.endswith('/busy'): raise urllib.error.HTTPError(url,429,'busy',{},None)
    return '<html>test</html>','text/html'
def sleep(n): clock[0]+=n
access=PublicAccess(raw,120,lambda:clock[0],sleep)
assert access.read('https://cache.example/public',100)[1]=='text/html'
assert clock[0]>=3
try: access.read('https://cache.example/private',100)
except ValueError: pass
else: raise AssertionError('robots rule ignored')
assert not any(x.endswith('/private') for x in requests)
try: access.read('https://cache.example/busy',100)
except urllib.error.HTTPError: pass
else: raise AssertionError('429 ignored')
try: access.read('https://cache.example/again',100)
except ValueError: pass
else: raise AssertionError('retried blocked host')
assert not any(x.endswith('/again') for x in requests)
assert access.read('https://other.example/public',100)[1]=='text/html'
print('Discovery, cache, dynamic links, robots, throttling and fallback passed')

# Execute the actual workflow with synthetic responses (no network).
import os, pathlib, tempfile, textwrap, json
workflow=pathlib.Path('.github/workflows/discover-setlists.yml').read_text()
code=textwrap.dedent(workflow.split("python - <<'PY'\n",1)[1].split('\n          PY\n',1)[0])
a=code.index('def raw_public('); b=code.index('start=time.monotonic()',a)
mock="""def raw_public(url,limit):
    if url.endswith('/robots.txt'): return 'User-agent: *\\nDisallow:', 'text/plain'
    if url.endswith('/sitemap.xml'):
        return '<urlset><url><loc>https://'+urllib.parse.urlsplit(url).hostname+'/other-artist-2016-07-16-setlist</loc></url></urlset>', 'application/xml'
    if 'other-artist-2016-07-16-setlist' in url:
        return '<title>Other Artist 2016/7/16 セトリ</title><h1>Other Artist 2016/7/16 セトリ</h1><h2>2016/7/16</h2><ol><li>Song A</li><li>Song B</li><li>Song C</li><li>Song D</li><li>Song E</li><li>Song F</li></ol>', 'text/html'
    return '<a href="/other-artist-2016-07-16-setlist">Other Artist 2016/7/16 セトリ</a>', 'text/html'
"""
code=code[:a]+mock+code[b:]
code=code.replace('access=PublicAccess(raw_public,start+480)','access=PublicAccess(raw_public,start+480,sleep=lambda _:None)')
os.environ.update(ARTIST='Other Artist',CONCERT_DATE='2016-07-16',REQUEST_ID='fixture')
original=os.getcwd()
with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    try:
        exec(compile(code,'workflow fixture','exec'),{})
        result=json.loads(pathlib.Path('data/setlist-search-candidates.json').read_text())['searches'][0]
        assert result['requestId']=='fixture'
        assert result['discoveryStats']['serpApiRequests']==0
        assert any('other-artist-2016-07-16-setlist' in x['url'] for x in result['sources'])
    finally: os.chdir(original)
print('Full workflow mocked network passed')

from setlist_discovery import url_key, mismatched_date, sufficient_consensus, cited_setlist_host
assert url_key('https://www.example.com/path/?replytocom=22')==url_key('https://example.com/path')
assert mismatched_date('2015-setlist',d)
assert mismatched_date('sitemap-pt-post-2016-06.xml',d,True)
assert not mismatched_date('sitemap-pt-post-2016-07.xml',d,True)
assert not discover_links('<a href="/2005-setlist/">BUMP OF CHICKEN 2005 セトリ</a>','text/html','https://cache.example/',names,d,True)
assert len(discover_links('<a href="/2016-07-16-setlist/">BUMP OF CHICKEN 2016/7/16 セトリ</a>','text/html','https://cache.example/',names,d,True))==1
base=dict(eligibleForOrderComparison=True,songs=['A','B','C','D','E','(EN)F'])
three=[dict(base,url='https://'+h+'.example/') for h in ('a','b','c')]
assert sufficient_consensus(three)
assert not sufficient_consensus(three[:2])
assert not sufficient_consensus(three+[dict(base,url='https://d.example/',songs=['A','B','C','D','G','(EN)F'])])
assert not sufficient_consensus([*three[:2],dict(three[2],sourceOriginHost='a.example')])
assert sufficient_consensus([*three[:2],dict(three[2],songs=['A','B','C','D','E','F'])]) # missing boundary is not disagreement
assert not sufficient_consensus([three[0],dict(three[1],songs=['A','B','C','D','E','F']),dict(three[2],songs=['A','B','C','D','(EN)E','F'])])
assert cited_setlist_host('<a href="https://other.example/show">セットリスト 出典</a>','https://cache.example/show')=='other.example'
assert access.read('https://other.example/public',100)[1]=='text/html' and access.cache_hits==1
print('Priority, deduplication, date exclusion, citation and early stop passed')

variant=dict(base,songs=['A','B','C','D','メロディフラッグ','(EN)F'])
canonical_variant=dict(base,songs=['A','B','C','D','メロディーフラッグ','(EN)F'])
assert sufficient_consensus([dict(variant,url='https://a.example/'),dict(variant,url='https://b.example/'),dict(canonical_variant,url='https://c.example/')],'BUMP')
assert not sufficient_consensus([dict(variant,url='https://a.example/'),dict(variant,url='https://b.example/'),dict(canonical_variant,url='https://c.example/')],'Other Artist')
assert not discover_links('<a href="/category/bump-live/">BUMP ライブ</a>','text/html','https://cache.example/',names,d,True)
print('Artist-scoped aliases, missing versus conflicting encore and unrelated category links passed')

from setlist_discovery import one_typing_edit, catalogue_titles, recent_404_urls, safe_redirect
catalogue=['Opening','Second','Third','Fourth','Fifth','Merry Christmas']
seq=catalogue[:-1]+['(EN)Merry Christmas']
a=dict(base,url='https://a.example/',songs=seq)
b=dict(base,url='https://b.example/',songs=seq)
c=dict(base,url='https://c.example/',songs=seq[:-1]+['(EN)Merry Chirstmas'])
evidence=[]
assert sufficient_consensus([a,b,c],'Test',catalogue,evidence)
assert evidence[0]['toTitle']=='Merry Christmas'
assert not sufficient_consensus([a,b,c],'Test',catalogue+['Merry Chirstmas'])
assert not sufficient_consensus([a,b,c],'Test',catalogue+['Merry Chirstmase'])
assert not sufficient_consensus([a,dict(b,url=a['url']),c],'Test',catalogue)
assert not sufficient_consensus([a,b,dict(c,songs=seq[:-2]+['(EN)Fifth','Merry Chirstmas'])],'Test',catalogue)
assert one_typing_edit('merrychirstmas','merrychristmas') and one_typing_edit('merrychristmass','merrychristmas')
assert 'Merry Christmas' in catalogue_titles('BUMP')
now=datetime.datetime.now(datetime.timezone.utc)
past=[dict(searchedAt=now.isoformat(),sources=[dict(url='https://old.example/x',fetchStatus='HTTP 404')])]*2
assert url_key('https://old.example/x') in recent_404_urls(past,now)
assert not recent_404_urls(past,now+datetime.timedelta(days=8))
assert safe_redirect('https://www.example.com/a','/b','https://example.com/a',{'https://www.example.com/a'})=='https://www.example.com/b'
for location in ['http://example.com/a','https://else.example/a','', '/a']:
    try: safe_redirect('https://example.com/a',location,'https://example.com/a',{'https://example.com/a'})
    except ValueError: pass
    else: raise AssertionError('unsafe redirect')
assert cited_setlist_host('<a href="https://a.example/show">セトリ 出典</a><a href="https://b.example/show">セトリ 引用</a>','https://cache.example/show')
print('Contextual typo, recent 404 cooldown, redirect, multi-source citation passed')
from setlist_discovery import remember_typos
ledger={}
remember_typos(ledger,'Test',d,evidence)
assert not evidence[0]['previouslyConfirmed']
remember_typos(ledger,'Test',d,evidence)
assert evidence[0]['previouslyConfirmed'] and next(iter(ledger['confirmedTypoHistory'].values()))['confirmations']==2

from setlist_discovery import normalized_rows328, partial_sources328, reuse_same_concert328
cat328=['A','B','C','D','E','F','G','H','A (Long version)']
seq328=['A','B','C','D','E','F','(EN)G','(EN)H']
def s328(h,s): return dict(url='https://'+h+'.example/',songs=s,eligibleForOrderComparison=True)
source328=[s328('a',['intro',*seq328]),s328('b',['intro(SE)',*seq328]),s328('c',seq328),s328('d',seq328[:6])]
parsed328=normalized_rows328(source328,'Test',cat328)
assert partial_sources328(parsed328)=={'https://d.example/'}
assert sufficient_consensus(source328,'Test',cat328)
assert not sufficient_consensus([*source328,s328('e',['A','B','C','D','E','H','(EN)G','(EN)H'])],'Test',cat328)
assert normalized_rows328([s328('x',['A (Long version)','B (Long version).','B (正規副題)','A','A'])],'Test',cat328)[0][1]==['a(longversion)','b','b(正規副題)','a','a']
if os.getenv('SAVED_REPLAY'):
    for row in json.loads(pathlib.Path(os.environ['SAVED_REPLAY']).read_text()):
        catalogue=catalogue_titles(row['artist'])
        parsed=normalized_rows328(row['sources'],row['artist'],catalogue)
        if row['date']=='2019-11-04':continue
        if row['date']=='2019-07-13':
            assert sorted(len(a) for _,a,_,_,_ in parsed)==([10,19,19,19,19,19] if any('kerorin1010.com' in x['url'] for x in row['sources']) else [10,19,19,19,19])
            assert len(partial_sources328(parsed))==1
            assert not sufficient_consensus(row['sources'],row['artist'],catalogue)
            planned=[dict(url=x['url']) for x in row['sources']]
            assert reuse_same_concert328(planned,[row],row['artist'],datetime.date.fromisoformat(row['date']),catalogue)>=4
        else: assert sufficient_consensus(row['sources'],row['artist'],catalogue)
print('Safe annotation/SE, partial and conflict, saved resume passed')

from setlist_discovery import ParallelFetch329, fetch_source329, extract_setlist_fm329, failure_kind329, conflict_terms329, reuse_discovery329
import time, threading
# Controlled network latency, not a prediction of real site performance.
active=set(); peak=[0]; guard=threading.Lock()
def latency_raw(url,limit):
    host=urllib.parse.urlsplit(url).hostname
    with guard:
        assert host not in active;active.add(host);peak[0]=max(peak[0],len(active))
    try:
        time.sleep(.045)
        if url.endswith('robots.txt'):return 'User-agent: *\nDisallow:', 'text/plain'
        return '<html>fixture</html>','text/html'
    finally:
        with guard:active.remove(host)
sources329=[dict(url=f'https://h{i}.example/concert') for i in range(6)]
a=PublicAccess(latency_raw,time.monotonic()+60,sleep=lambda _:None)
t=time.monotonic()
for row in sources329:assert fetch_source329(a,row)[3] is None
serial=time.monotonic()-t
a=PublicAccess(latency_raw,time.monotonic()+60,sleep=lambda _:None)
pool=ParallelFetch329(a,6);t=time.monotonic()
for row in sources329:pool.submit(row)
try:pool.submit(sources329[0]);raise AssertionError('host limit ignored')
except ValueError:pass
while pool.pending:assert pool.next()[1][3] is None
pool.close();parallel=time.monotonic()-t
assert peak[0]>=2 and parallel<serial*.65
print(f'Latency fixture sequential {serial:.3f}s parallel {parallel:.3f}s ({peak[0]} hosts peak)')
def redirect_raw(url,limit):
    if url=='https://example.org/robots.txt':
        raise urllib.error.HTTPError(url,301,'moved',{'Location':'https://www.example.org/robots.txt'},None)
    if url.endswith('robots.txt'):return 'User-agent: *\nDisallow:', 'text/plain'
    return 'ok','text/html'
a=PublicAccess(redirect_raw,time.monotonic()+60,sleep=lambda _:None)
assert a.read('https://example.org/show',100)==('ok','text/html')
assert 'URLなし' in failure_kind329(urllib.error.HTTPError('https://x.example/',404,'missing',{},None))
fixture='<title>BUMP OF CHICKEN Concert Setlist on July 13, 2019</title><ol>'+''.join('<li class="song"><a class="songLabel">'+x+'</a></li>' for x in ['A','B','C','D','E','F'])+'<li class="encore">Encore:</li><li class="song"><a class="songLabel">G</a></li></ol>'
assert extract_setlist_fm329(fixture,'BUMP',datetime.date(2019,7,13),lambda x:'BUMP' in x)==[['A','B','C','D','E','F','(EN)G']]
assert not extract_setlist_fm329(fixture,'BUMP',datetime.date(2019,7,12),lambda x:'BUMP' in x)
if os.getenv('SAVED_REPLAY'):
    rows=json.loads(pathlib.Path(os.environ['SAVED_REPLAY']).read_text())
    july=next(x for x in rows if x['date']=='2019-07-13')
    assert set(conflict_terms329(july['sources'],'BUMP',catalogue_titles('BUMP')))=={'真っ赤な空を見ただろうか','ダンデライオン'}
print('Parallel scheduler, robots redirects, exact date parser, conflict focus passed')

# ver.330: saved evidence, exact focus, prediction/alternative exclusion and review stop.
from setlist_discovery import excluded_source330, encore_suffix330, review_ready330, direct_candidate330, meaningful_candidate330, reuse_prior330
assert encore_suffix330('G（ダブルアンコール）',{'g'})==('g',True)
assert encore_suffix330('G（アンコール）',{'g','g(アンコール)'})==('g(アンコール)',False)
assert excluded_source330({'title':'Example TOUR セトリ予想&考察','songs':seq328})
assert excluded_source330({'songs':['A (A) / B (B)','C (A) / D (B)']})
assert not excluded_source330({'songs':['A / B','C (version)']})
exacts=[s328('a',seq328),s328('b',seq328),s328('c',seq328[:-2]+['G(アンコール)','H(アンコール)'])]
assert review_ready330(exacts,'Test',cat328)
assert not review_ready330([exacts[0],s328('b',seq328[:-1]+['(EN)A'])],'Test',cat328)
assert not review_ready330([exacts[0],s328('b',seq328[:-2]+['(EN)A','(EN)H'])],'Test',cat328)
assert not discover_links('<a href="https://noise.example/2016/bump-news">BUMP OF CHICKEN 2016 ライブ</a>','text/html','https://cache.example/',names,d,True)
assert not meaningful_candidate330({'url':'https://noise.example/news','searchRelevance':60},names,d,{'cache.example'})
assert direct_candidate330({'url':'https://new.example/bump/2016-07-16-setlist','title':'BUMP OF CHICKEN 2016/7/16 セトリ'},names,d)
old=dict(artist='BUMP',date=str(d),searchedAt=datetime.datetime.now(datetime.timezone.utc).isoformat(),sources=[
 dict(url='https://cache.example/sitemap.xml',fetchStatus='received sitemap',discoveryOnly=True),
 dict(url='https://cache.example/404',fetchStatus='HTTP 404'),
 dict(url='https://cache.example/unvisited'),
 dict(url='https://cache.example/preview',songs=seq328,title='セトリ予想',eligibleForOrderComparison=True)])
plan=[]
counts=reuse_prior330(plan,[old],'BUMP',d,cat328,names)
assert counts==(1,1,2) and len(plan)==4
assert plan[0]['reusedDiscoveryLinks'] and plan[1]['reusedPriorAttempt'] and not plan[2].get('reusedPriorAttempt')
assert plan[3]['comparisonExclusion'] and not plan[3]['eligibleForOrderComparison']
if os.getenv('SAVED_REPLAY'):
    row=next(x for x in json.loads(pathlib.Path(os.environ['SAVED_REPLAY']).read_text()) if x['date']=='2019-07-13')
    assert review_ready330(row['sources'],'BUMP',catalogue_titles('BUMP'))
    if any('kerorin1010.com' in x['url'] for x in row['sources']):
        assert any(excluded_source330(x) for x in row['sources'] if 'column20190701' in x['url'])
print('330: explicit encore, prediction exclusion, review readiness, focused discovery and persistent attempt reuse passed')

from setlist_discovery import trailing_annotation331
assert trailing_annotation331('G アンコール1',{'g'})==('g','numbered')
assert trailing_annotation331('G アンコール1',{'gアンコール1','g'})==('g アンコール1',None)
assert trailing_annotation331('G記事を読む',{'g'})==('g','article')
assert trailing_annotation331('未知記事を読む',{'g'})==('未知記事を読む',None)
if os.getenv('SAVED_REPLAY'):
    saved=json.loads(pathlib.Path(os.environ['SAVED_REPLAY']).read_text())
    for row in saved:
        if row['date']!='2019-09-22':continue
        parsed=normalized_rows328(row['sources'],'BUMP',catalogue_titles('BUMP'))
        full=[(h,a,b) for h,a,b,x,ix in parsed if x['url'] not in partial_sources328(parsed)]
        assert len(full)==3 and len({tuple(a) for h,a,b in full})==1
        assert len({b for h,a,b in full})==1 and full[0][2] is not None
        assert sufficient_consensus(row['sources'],'BUMP',catalogue_titles('BUMP'))
        print('September 22 saved consensus:',len(full[0][1]),'songs, encore after',full[0][2])
def invalid_robots(url,limit):return '<html>error</html>','text/html'
a=PublicAccess(invalid_robots,time.monotonic()+60,sleep=lambda _:None)
for _ in range(3):
    try:a.read('https://invalid.example/concert',100);raise AssertionError('invalid robots allowed')
    except ValueError:pass
assert a.requests==1
from setlist_discovery import tour_se332, Evidence332, resume332, article332, engine_links332
if os.getenv('SAVED_REPLAY'):
    for e in saved:
        if e['date']!='2019-11-04':continue
        sources=Evidence332(e['sources'])
        sources.tourSE=tour_se332(saved,'BUMP',e['date'],e['officialPerformance'])
        # A later live search added a dissenting source. Require a reviewable majority and verify strict agreement on its supporting subset.
        assert review_ready330(sources,'BUMP',catalogue_titles('BUMP'))
        subset=Evidence332(x for x in sources if 'dailysetlist.net/' not in x['url'])
        subset.tourSE=sources.tourSE
        assert sufficient_consensus(subset,'BUMP',catalogue_titles('BUMP'))
        assert not tour_se332(saved,'BUMP',e['date'],{'liveName':'Another tour'})
        assert not sufficient_consensus(subset,'BUMP',catalogue_titles('BUMP')+['aurora arc'])
checkpoint=dict(old,searchedAt='2026-01-01',sources=[dict(url='https://demo.example/x',songs=seq328,eligibleForOrderComparison=True)])
history=resume332({'progress331':[checkpoint]},'BUMP',d)
plan=[]
assert reuse_prior330(plan,history,'BUMP',d,cat328,names)[0]==1 and plan[0]['songs']==seq328
assert not resume332({'progress331':[checkpoint]},'Other',d)
assert resume332({'progress331':[checkpoint],'searches':[dict(checkpoint,searchedAt='2026-02-01')]},'BUMP',d)[-1]['searchedAt']=='2026-02-01'
body='<title>Test 2024年2月1日 セトリ</title>'+''.join(f'<p>{i}. Song{i}</p>' for i in range(1,8))
assert article332(body,datetime.date(2024,2,1),lambda s:'Test' in s)
assert not article332(body,datetime.date(2024,2,2),lambda s:True)
assert len(engine_links332(json.dumps({'results':[{'url':'https://example.org/show','title':'Test 2024 セトリ'}]}),['Test'],datetime.date(2024,2,1),'engine'))==1
print('332 tour SE, catalogue protection, checkpoint restore and generic search passed')
section=body.replace('</title>','</title><h3>セットリスト</h3>')+'<p>アンコール</p><p>8.Finale</p>'
assert article332(section+'<h3>カレンダー</h3>2025年2月2日',datetime.date(2024,2,1),lambda s:True)[0][-1]=='(EN)Finale'
assert not article332(section+section,datetime.date(2024,2,1),lambda s:True)
assert not engine_links332('{"results":[]}', ['Test'],d,'engine')
from setlist_discovery import seeds
learned=seeds(['Nova'],datetime.date(2025,2,1),[{'artist':'Nova','date':'2024-03-04','sources':[dict(url='https://dailysetlist.net/archives/1',eligibleForOrderComparison=True,songs=seq328,discoveredFrom='https://dailysetlist.net/?s=Nova+2024')]}])
assert any(x.get('learnedQuery332') and 'Nova+2025' in x['url'] for x in learned)

from setlist_discovery import in_range333,noise333,mismatched_date
day333=datetime.date(2025,7,18)
for label in ['2025年7月14日～11月21日','7/17〜19','2025年6月30日–7月19日']:
    assert in_range333(label,day333) and not mismatched_date(label,day333)
assert not in_range333('2025年7月17日・7月19日',day333)
assert in_range333('2024年12月30日～1月3日',datetime.date(2025,1,1))
assert mismatched_date('2025年7月17日',day333)
assert not noise333('https://tiktok.com.example.org/')
assert not meaningful_candidate330(dict(url='https://m.tiktok.com/aaa',title='Nova 2025-07-18 セトリ'),['Nova'],day333,set())
assert engine_links332(json.dumps({'results':[dict(url='https://example.com/123',content='Nova 2025年7月18日 セトリ')]}),['Nova'],day333,'test')
assert not discover_links('<a href="/abc">Nova 2025</a>','text/html','https://example.org/',['Nova'],day333)
class Retry333:
    calls=0
    def read(self,url,limit):
        self.calls+=1
        if self.calls==1:raise TimeoutError()
        return 'ok','text/html'
fake=Retry333()
assert fetch_source329(fake,dict(url='https://example.org/1',searchRelevance=90))[1]=='ok' and fake.calls==2
print('333 ranges, API content, social filtering and timeout recovery passed')
from setlist_discovery import music_event333
titles333=['A','B','C','D','E','A','F']
event333=dict(performer=dict(name='Nova'),startDate=str(day333),workPerformed=[dict(name=x) for x in titles333])
event333['@type']='MusicEvent'
html333='<script type="application/ld+json">'+json.dumps(event333)+'</script>本編5曲＋アンコール2曲 ABCDE アンコール AF'
assert music_event333(html333,day333,['Nova'])==[['A','B','C','D','E','(EN)A','(EN)F']]
assert not music_event333(html333,day333,['Other'])
assert not music_event333(html333,day333+datetime.timedelta(days=1),['Nova'])
assert not music_event333(html333.replace('ABCDE','ABDCE'),day333,['Nova'])
assert not music_event333(html333+html333,day333,['Nova'])
assert discover_links('<title>Nova</title><a href="/live/12345">2025年7月18日</a>','text/html','https://example.org/',['Nova'],day333)
