import os,json,re,time,urllib.request,urllib.parse,datetime
from photo_quality import assess
from pathlib import Path
key=os.environ['SERPAPI_KEY']
if not key: raise SystemExit('Missing API key')
p=Path('photos/blog-index.json')
html=Path('index.html').read_text()
pool=re.search(r'<div id="globalPhotoCollage"[\s\S]*?</div>',html).group()
existing=set(re.findall(r'<img[^>]+src="([^"]+)"',pool))
exclude=re.compile(r'表紙|宣材|プロフィール|アーティスト写真|cover|profile|_AP_|_art20|生写真|ジャケット|商品|販売|ポスター|告知|発売記念|予約受付|雑誌|グラビア|撮り下ろし|撮影カット|誌面|中面|付録|特典|フライヤー|バナー|サムネイル|magazine|flyer|banner|poster',re.I)
previous=json.loads(p.read_text()) if p.exists() else {}
out=list(previous.get('photos',[]))
review=[]
pending=[]
pending_new=[]
retry_reasons={'unverified source','image unavailable or analysis failed','visual classification uncertain or excluded','second model disagrees; hold'}
checkpoint=Path('photos/review-progress.json')
import hashlib
revision=hashlib.sha256(Path('scripts/photo_quality.py').read_bytes()+Path(__file__).read_bytes()+ (Path('photos/feedback.json').read_bytes() if Path('photos/feedback.json').exists() else b'')+(Path('photos/excluded.json').read_bytes() if Path('photos/excluded.json').exists() else b'')).hexdigest()
progress=json.loads(checkpoint.read_text()) if checkpoint.exists() else {}
if progress.get('revision')!=revision: progress={'revision':revision,'checked':{}}
checked=progress['checked']
deadline=time.monotonic()+45*60
import subprocess, signal
last_publish=time.monotonic()
def publish(force=False):
 global last_publish
 if not force and time.monotonic()-last_publish<180: return
 subprocess.run(['git','add','--','photos/'],check=True,timeout=30)
 if subprocess.run(['git','diff','--cached','--quiet'],timeout=30).returncode==1:
  subprocess.run(['git','commit','-m','Save photo collection checkpoint'],check=True,timeout=60)
 subprocess.run(['git','pull','--rebase'],check=True,timeout=90)
 subprocess.run(['git','push'],check=True,timeout=90)
 last_publish=time.monotonic()
 print('Checkpoint published',flush=True)
def alarm_handler(signum,frame):
 raise TimeoutError('Photo assessment time limit')
signal.signal(signal.SIGALRM,alarm_handler)
def bounded_assess(*args):
 signal.alarm(90)
 try: return assess(*args)
 except TimeoutError: return 'image unavailable or analysis failed',None
 finally: signal.alarm(0)
def atomic(path,data):
 tmp=path.with_suffix('.tmp')
 tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2))
 tmp.replace(path)

from collections import Counter,defaultdict
stats=defaultdict(Counter)
rejected=[]
hashes=[]
blocked=set()
if Path('photos/feedback.json').exists():
 blocked.update(json.loads(Path('photos/feedback.json').read_text()).get('urls',[]))
if Path('photos/excluded.json').exists():
 blocked.update(json.loads(Path('photos/excluded.json').read_text()).get('urls',[]))
items=out+ [{'src':u,'title':''} for u in sorted(existing)]
items.sort(key=lambda x: x['src'] in checked and checked[x['src']]['reason'] in retry_reasons)
for x in items:
 u=x['src']
 if u in checked and checked[u]['reason'] not in retry_reasons:
  reason=checked[u]['reason']
  if checked[u].get('hash') and not reason:
   import imagehash
   hashes.append(imagehash.hex_to_hash(checked[u]['hash']))
 else:
  if time.monotonic()>deadline: break
  reason,fingerprint=bounded_assess(x,exclude,hashes,blocked)
  checked[u]={'reason':reason,'hash':str(fingerprint) if fingerprint is not None else None}
  atomic(checkpoint,progress)
  publish()
  if len(checked)%25==0: print('Existing reviewed:',len(checked),flush=True)
 if reason in retry_reasons:
  pending.append({'src':u,'reason':reason,'autoExclude':False})
 elif reason: review.append({'src':x['src'],'reason':reason,'autoExclude':reason in {'manual exclusion','excluded keyword','announcement text','editorial article','similar to manually excluded image','feedback similarity favors exclusion'}})
if any(x['src'] not in checked for x in out+ [{'src':u} for u in existing]):
 publish(True)
 print('Review checkpoint saved; resume next run',flush=True)
 raise SystemExit(0)
atomic(Path('photos/review.json'),{'candidates':review,'pending':pending})
before=len(out)
seen=existing|{x['src'] for x in out}|blocked
queries=['乃木坂46 ライブ 集合写真','乃木坂46 ライブ ユニット 歌唱','乃木坂46 ライブ ソロ 歌唱','乃木坂46 真夏の全国ツアー ライブ写真','乃木坂46 バースデーライブ 写真','乃木坂46 卒業コンサート ライブ写真','乃木坂46 5期生 6期生 ライブ写真','乃木坂46 メンバー オフショット','乃木坂46 メンバー 2ショット','乃木坂46 ブログ オフショット','乃木坂46 卒業メンバー ライブ 舞台裏','乃木坂46 ライブ 舞台裏']
month=datetime.datetime.now(datetime.timezone.utc).month
names=['遠藤さくら','賀喜遥香','井上和','池田瑛紗','川﨑桜','梅澤美波','久保史緒里','齋藤飛鳥','山下美月','西野七瀬','白石麻衣','生田絵梨花']
queries[-3:]=[f'乃木坂46 {names[(month+i)%len(names)]} ライブ ブログ オフショット' for i in range(3)]
for q in queries:
 for page in range(1,3):
  params={'engine':'google_images','q':q+' -表紙 -宣材 -プロフィール -生写真 -雑誌 -グラビア -告知 -ポスター -ジャケット','hl':'ja','gl':'jp','ijn':page-1,'api_key':key}
  try:
   with urllib.request.urlopen('https://serpapi.com/search.json?'+urllib.parse.urlencode(params),timeout=40) as f: data=json.load(f)
  except Exception as e:
   print('Search request failed:',type(e).__name__);break
  if data.get('error'): print('Search API returned an error');break
  for x in data.get('images_results',[]):
   if time.monotonic()>deadline: break
   u=x.get('original','');title=x.get('title','');source=x.get('link','')
   if not u.startswith('https://') or u in seen or exclude.search(title+' '+u): continue
   seen.add(u)
   entry={'src':u,'title':title,'source':source,'people':'unknown'}
   reason,fingerprint=bounded_assess(entry,exclude,hashes,blocked)
   host=urllib.parse.urlsplit(source or u).hostname or 'unknown'
   stats[host]['checked']+=1
   if reason in retry_reasons:
    stats[host]['pending']+=1
    pending_new.append({'src':u,'reason':reason,'title':title,'source':source})
    continue
   if reason:
    stats[host]['rejected']+=1
    rejected.append({'src':u,'reason':reason})
    continue
   stats[host]['accepted']+=1
   out.append(entry)
   atomic(p,{'photos':out,'history':previous.get('history',[])})
   publish()
  print('Candidates:',len(out),flush=True)
  if time.monotonic()>deadline or len(out)-before>=800: break
  time.sleep(1)
 if time.monotonic()>deadline or len(out)-before>=800: break
Path('photos/quality-report.json').write_text(json.dumps({'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'existing_reviewed':len(existing)+before,'existing_flagged':len(review),'existing_pending':len(pending),'new_accepted':len(out)-before,'new_pending':pending_new,'sources':stats,'rejected':rejected},ensure_ascii=False,indent=2))
if len(out)==before:
 print('No new candidates')
 raise SystemExit(0)
p.parent.mkdir(exist_ok=True)
history=previous.get('history',[{'date':'2026-12-12','added':before}])
history.append({'date':datetime.datetime.now(datetime.timezone.utc).date().isoformat(),'added':len(out)-before})
atomic(p,{'photos':out,'history':history})
publish(True)
print('Registered candidates:',len(existing)+len(out))
