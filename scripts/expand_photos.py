import re,json,time,urllib.request,urllib.parse,urllib.robotparser
from html.parser import HTMLParser
from pathlib import Path
base='https://donadona.jp/nogizaka/images'
class Parser(HTMLParser):
 def __init__(self): super().__init__(); self.links=[]; self.images=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='a' and a.get('href'): self.links.append(a['href'])
  if tag=='img':
   for k in ('data-original','data-src','src'):
    if a.get(k): self.images.append(a[k])
def fetch(url):
 req=urllib.request.Request(url,headers={'User-Agent':'LiveLogPhotoIndex/1.0'})
 with urllib.request.urlopen(req,timeout=20) as f: return f.read().decode('utf-8','replace')
robots=urllib.robotparser.RobotFileParser('https://donadona.jp/robots.txt')
robots.read()
def page(url):
 if not robots.can_fetch('LiveLogPhotoIndex',url): return None
 time.sleep(1.5)
 p=Parser();p.feed(fetch(url));return p
root=page(base)
if root is None: raise SystemExit('Source disallows crawling')
existing=set(re.findall(r'<img[^>]+src="([^"]+)"',Path('index.html').read_text()))
out=[];seen=set(existing)
def collect(p,url):
 for raw in p.images:
  u=urllib.parse.urljoin(url,raw);v=urllib.parse.urlparse(u)
  if v.scheme!='https' or not re.search(r'\.(jpe?g|webp|png)$',v.path,re.I): continue
  if not ('/diary/' in v.path or '/blog/' in v.path or '/moblog/' in v.path): continue
  if u in seen: continue
  seen.add(u);out.append({'src':u,'title':'乃木坂46 ブログ写真','source':url,'people':'unknown'})
collect(root,base)
links=list(dict.fromkeys(urllib.parse.urljoin(base,x) for x in root.links))
for u in links:
 if len(out)>=max(0,1000-len(existing)): break
 if urllib.parse.urlparse(u).netloc!='donadona.jp' or '/nogizaka/' not in u or u==base: continue
 try:
  p=page(u)
  if p: collect(p,u)
 except Exception as e: print(u,str(e))
out=out[:max(0,1000-len(existing))]
if not out: raise SystemExit('No qualifying images; existing manifest preserved')
Path('photos').mkdir(exist_ok=True)
Path('photos/blog-index.json').write_text(json.dumps({'photos':out},ensure_ascii=False,indent=2))
print('Collected',len(out))
