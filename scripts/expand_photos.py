import os,json,re,time,urllib.request,urllib.parse,datetime
from pathlib import Path
key=os.environ['SERPAPI_KEY']
if not key: raise SystemExit('Missing API key')
p=Path('photos/blog-index.json')
html=Path('index.html').read_text()
pool=re.search(r'<div id="globalPhotoCollage"[\s\S]*?</div>',html).group()
existing=set(re.findall(r'<img[^>]+src="([^"]+)"',pool))
exclude=re.compile(r'表紙|宣材|プロフィール|アーティスト写真|cover|profile|_AP_|_art20|生写真|ジャケット|商品|販売|ポスター',re.I)
previous=json.loads(p.read_text()) if p.exists() else {}
out=[x for x in previous.get('photos',[]) if not exclude.search(x.get('title','')+' '+x.get('src',''))]
before=len(out)
seen=existing|{x['src'] for x in out}
queries=['乃木坂46 ライブ 集合写真','乃木坂46 ライブ ユニット 歌唱','乃木坂46 ライブ ソロ 歌唱','乃木坂46 真夏の全国ツアー ライブ写真','乃木坂46 バースデーライブ 写真','乃木坂46 卒業コンサート ライブ写真','乃木坂46 5期生 6期生 ライブ写真','乃木坂46 メンバー オフショット','乃木坂46 メンバー 2ショット','乃木坂46 ブログ オフショット','乃木坂46 卒業メンバー インタビュー 写真','乃木坂46 ライブ 舞台裏']
for q in queries:
 for page in range(1,3):
  params={'engine':'google_images','q':q+' -表紙 -宣材 -プロフィール -生写真','hl':'ja','gl':'jp','ijn':page-1,'api_key':key}
  try:
   with urllib.request.urlopen('https://serpapi.com/search.json?'+urllib.parse.urlencode(params),timeout=40) as f: data=json.load(f)
  except Exception as e:
   print('Search request failed:',type(e).__name__);break
  if data.get('error'): print('Search API returned an error');break
  for x in data.get('images_results',[]):
   u=x.get('original','');title=x.get('title','');source=x.get('link','')
   if not u.startswith('https://') or u in seen or exclude.search(title+' '+u): continue
   seen.add(u);out.append({'src':u,'title':title,'source':source,'people':'unknown'})
  print('Candidates:',len(out),flush=True)
  if len(out)-before>=800: break
  time.sleep(1)
 if len(out)-before>=800: break
if len(out)==before:
 print('No new candidates')
 raise SystemExit(0)
p.parent.mkdir(exist_ok=True)
history=previous.get('history',[{'date':'2026-12-12','added':before}])
history.append({'date':datetime.datetime.now(datetime.timezone.utc).date().isoformat(),'added':len(out)-before})
p.write_text(json.dumps({'photos':out,'history':history},ensure_ascii=False,indent=2))
print('Registered candidates:',len(existing)+len(out))
