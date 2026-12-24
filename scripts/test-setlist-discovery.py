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
