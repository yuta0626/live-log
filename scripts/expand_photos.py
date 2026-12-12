import re,json,time,urllib.request,urllib.parse,urllib.robotparser
from html.parser import HTMLParser
from pathlib import Path
base='https://www.nogizaka46.com'
api=base+'/s/n46/api/list/blog'
ua='LiveLogPhotoIndex/1.0'
robots=urllib.robotparser.RobotFileParser(base+'/robots.txt')
robots.read()
if not robots.can_fetch(ua,api): raise SystemExit('Official API disallows automated access')
class Parser(HTMLParser):
 def __init__(self): super().__init__(); self.images=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='img' and a.get('src'): self.images.append(a['src'])
html=Path('index.html').read_text()
pool=re.search(r'<div id="globalPhotoCollage"[\s\S]*?</div>',html).group()
existing=set(re.findall(r'<img[^>]+src="([^"]+)"',pool))
seen=set(existing);out=[]
exclude=re.compile(r'表紙|宣材|プロフィール|アーティスト写真|cover|profile|_AP_|_art20',re.I)
target=1000-len(existing)
for offset in range(0,1600,32):
 url=api+'?'+urllib.parse.urlencode({'ima':'1116','rw':32,'st':offset,'callback':'res'})
 req=urllib.request.Request(url,headers={'User-Agent':ua})
 with urllib.request.urlopen(req,timeout=30) as f: raw=f.read().decode('utf-8')
 data=json.loads(raw[raw.index('{'):raw.rindex('}')+1]).get('data',[])
 if not data: break
 for item in data:
  title=str(item.get('title',''))
  if exclude.search(title): continue
  p=Parser();p.feed(str(item.get('text','')))
  for src in p.images:
   u=urllib.parse.urljoin(base,src);v=urllib.parse.urlparse(u)
   if v.netloc!='www.nogizaka46.com' or '/diary/' not in v.path or not re.search(r'\.(jpg|jpeg|png|webp)$',v.path,re.I) or exclude.search(u) or u in seen: continue
   seen.add(u);out.append({'src':u,'title':str(item.get('name',''))+' ブログ '+title,'source':url,'people':'unknown'})
   if len(out)>=target: break
  if len(out)>=target: break
 print(offset,len(out),flush=True)
 if len(out)>=target: break
 time.sleep(2)
if len(out)<target-50: raise SystemExit('Insufficient photos: '+str(len(out)))
Path('photos').mkdir(exist_ok=True)
Path('photos/blog-index.json').write_text(json.dumps({'photos':out},ensure_ascii=False,indent=2))
Path('index.html').write_text(html.replace('ver.253','ver.254'))
print('Collected',len(out))
