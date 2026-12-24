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
        if row['date']=='2019-07-13':
            assert sorted(len(a) for _,a,_,_,_ in parsed)==[10,19,19,19,19]
            assert len(partial_sources328(parsed))==1
            assert not sufficient_consensus(row['sources'],row['artist'],catalogue)
            planned=[dict(url=x['url']) for x in row['sources']]
            assert reuse_same_concert328(planned,[row],row['artist'],datetime.date.fromisoformat(row['date']),catalogue)==4
        else: assert sufficient_consensus(row['sources'],row['artist'],catalogue)
print('Safe annotation/SE, partial and conflict, saved resume passed')
