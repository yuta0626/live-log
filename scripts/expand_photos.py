import os,json,re,time,urllib.request,urllib.parse,datetime
from pathlib import Path
if Path('photos/local-only.json').exists():
 print('External photo collection paused: user-supplied manifest is active.')
 raise SystemExit(0)
from photo_quality import assess, build_references, feedback_validation, published_photo, in_window, group_evidence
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
retry_reasons={'preference uncertain; hold','group not confirmed','unverified source','image unavailable or analysis failed','visual classification uncertain or excluded','second model disagrees; hold'}
checkpoint=Path('photos/review-progress.json')
import hashlib
revision=hashlib.sha256(Path('scripts/photo_quality.py').read_bytes()+(Path('photos/feedback.json').read_bytes() if Path('photos/feedback.json').exists() else b'')+(Path('photos/excluded.json').read_bytes() if Path('photos/excluded.json').exists() else b'')).hexdigest()
progress=json.loads(checkpoint.read_text()) if checkpoint.exists() else {}
# Migrate the completed inventory only for the identical classifier and feedback.
if (progress.get('revision')=='1d5e19a18a22b62e9ac8a602160160cf1f4c3e79fb01ffb5a0090d92999de73f'
    and revision=='a730174eae3b313f7139b633c2591ee53c99f853ba702675caeca11f38b1c940'):
 progress['revision']=revision
 atomic_migration=checkpoint.with_suffix('.tmp')
 atomic_migration.write_text(json.dumps(progress,ensure_ascii=False,indent=2))
 atomic_migration.replace(checkpoint)
if progress.get('revision')!=revision: progress={'revision':revision,'checked':{}}
checked=progress['checked']
deadline=time.monotonic()+45*60
import subprocess, signal
from photo_checkpoint import merge_reference_caches
last_publish=time.monotonic()
def publish(force=False):
 global last_publish
 if not force and time.monotonic()-last_publish<180: return
 subprocess.run(['git','add','--','photos/'],check=True,timeout=30)
 if subprocess.run(['git','diff','--cached','--quiet'],timeout=30).returncode==1:
  subprocess.run(['git','commit','-m','Save photo collection checkpoint'],check=True,timeout=60)
 for attempt in range(5):
  pulled=subprocess.run(['git','pull','--rebase'],capture_output=True,text=True,timeout=90)
  if pulled.returncode:
   conflicted=subprocess.run(['git','diff','--name-only','--diff-filter=U'],capture_output=True,text=True,check=True,timeout=30).stdout.splitlines()
   supported={'photos/reference-features.json','photos/feedback-validation.json'}
   if not conflicted or any(path not in supported for path in conflicted):
    raise RuntimeError('Photo checkpoint rebase conflict (no files overwritten): '+repr(conflicted)+' '+pulled.stderr[-800:])
   for filename in conflicted:
    path=Path(filename)
    upstream=json.loads(subprocess.check_output(['git','show',':2:'+filename],timeout=30))
    local=json.loads(subprocess.check_output(['git','show',':3:'+filename],timeout=30))
    if filename=='photos/reference-features.json':
     combined=merge_reference_caches(upstream,local)
    else:
     # This report is a reproducible summary, not cumulative state. Keep
     # the most recent complete validation to avoid mixing separate runs.
     combined=local if len(local.get('errors',[]))>=len(upstream.get('errors',[])) else upstream
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(combined,separators=(',',':')))
    tmp.replace(path)
    subprocess.run(['git','add','--',filename],check=True,timeout=30)
   subprocess.run(['git','-c','core.editor=true','rebase','--continue'],check=True,timeout=90)
   print('Merged concurrent photo checkpoint updates without discarding feature caches',flush=True)
  pushed=subprocess.run(['git','push'],capture_output=True,text=True,timeout=90)
  if pushed.returncode==0:
   last_publish=time.monotonic()
   print('Checkpoint published',flush=True)
   return
  if not any(x in pushed.stderr for x in ('non-fast-forward','fetch first','rejected')):
   raise RuntimeError('Photo checkpoint push failed: '+pushed.stderr[-800:])
 raise RuntimeError('Photo checkpoint could not publish after five concurrent updates')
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
# A one-time, review-first pass over non-concert material. Keep the monthly
# cutoff and the main inventory's validation checkpoint independent.
variety_report=Path('photos/variety-report.json')
if os.environ.get('GITHUB_EVENT_NAME')=='push' and not variety_report.exists():
 import imagehash
 review=json.loads(Path('photos/review.json').read_text())
 history=json.loads(checkpoint.read_text()).get('checked',{})
 hashes=[imagehash.hex_to_hash(x['hash']) for x in history.values() if x.get('hash')]
 seen=existing|{x['src'] for x in out}|blocked|{x['src'] for x in review['candidates']}
 nonstage=re.compile(r'ライブ|公演|コンサート|ツアー|バスラ|卒コン|LIVE|TOUR|BIRTHDAY|フェス|新曲|シングル|ガルアワ|コラボ|アイドル集合',re.I)
 topics=['公式ブログ 休日 お出かけ site:nogizaka46.com','公式ブログ ごはん カフェ site:nogizaka46.com',
         'ブログ 私服 自撮り site:nogizaka46.com','ブログ 旅行 夏休み site:nogizaka46.com',
         'オフショット 楽屋 メンバー 仲良し','誕生日 お祝い ケーキ メンバー',
         '休日 プライベート 2ショット','インスタ オフショット 日常']
 report={'recovered':0,'searched':0,'added':0,'queries':[]}
 def candidate(x,topic):
  u=x.get('src') or ''
  source=x.get('source') or ''
  if not u.startswith('https://') or not source.startswith('https://') or u in seen:return False
  title=x.get('title') or ''
  if not group_evidence(x) or exclude.search(title+' '+u) or nonstage.search(title):return False
  return True
 def add_candidate(x,topic):
  seen.add(x['src'])
  out.append(dict(src=x['src'],title=x.get('title',''),source=x['source'],collection='varietyV1',topic=topic))
  report['added']+=1
 # Previously screened through both models, but not enough preference evidence.
 for x in review['pending']:
  if x.get('reason')=='preference uncertain; hold' and candidate(x,'保留'):
   add_candidate(x,'保留')
   report['recovered']+=1
 for topic in topics:
  if time.monotonic()>deadline-120:break
  params=dict(engine='google_images',q='乃木坂46 '+topic+' -ライブ -ツアー -グラビア -雑誌 -写真集',hl='ja',gl='jp',api_key=key)
  try:
   with urllib.request.urlopen('https://serpapi.com/search.json?'+urllib.parse.urlencode(params),timeout=40) as f:data=json.load(f)
  except Exception as exc:
   print('Search failed:',type(exc).__name__,flush=True)
   continue
  rows=data.get('images_results',[])
  tested=added=0
  for item in rows:
   if tested>=18 or added>=10 or time.monotonic()>deadline-120:break
   x=dict(src=item.get('original',''),title=item.get('title') or '',source=item.get('link',''))
   if not candidate(x,topic):continue
   seen.add(x['src'])
   tested+=1
   reason,ph=bounded_assess(x,exclude,hashes,blocked)
   if ph is None or reason not in (None,'preference uncertain; hold'):continue
   if reason:hashes.append(ph)
   add_candidate(x,topic)
   added+=1
  report['searched']+=len(rows)
  report['queries'].append(dict(topic=topic,results=len(rows),tested=tested,added=added))
  print(topic,len(rows),tested,added,flush=True)
 if report['added']:
  atomic(p,{'photos':out,'history':previous.get('history',[])+[dict(date=datetime.date.today().isoformat(),added=report['added'],mode='review')]})
 atomic(variety_report,report)
 publish(True)
 print('New review candidates',report['added'],flush=True)
 raise SystemExit(0)
build_references(347, checkpoint=publish)
gate_enabled=feedback_validation()
feedback=json.loads(Path('photos/feedback.json').read_text())
manual=set(feedback.get('preferred',[]))
# Keep duplicate protection across checkpoints, including previous selections.
import imagehash
for entry in checked.values():
 if entry.get('hash') and entry.get('reason') is None:hashes.append(imagehash.hex_to_hash(entry['hash']))
publish(True)
before=len(out)
# Avoid rechecking previously rejected or pending URLs on every search.
review_path=Path('photos/review.json')
previous_review=json.loads(review_path.read_text()) if review_path.exists() else {}
known_review={x['src']:x for x in previous_review.get('candidates',[]) if isinstance(x,dict) and x.get('src')}
known_pending={x['src']:x for x in previous_review.get('pending',[]) if isinstance(x,dict) and x.get('src')}
seen=existing|{x['src'] for x in out}|blocked|set(known_review)
search_state_path=Path('photos/search-progress.json')
search_state=json.loads(search_state_path.read_text())
start=datetime.datetime.fromisoformat(search_state['lastRun'])
end=datetime.datetime.now(datetime.timezone.utc)
jst=datetime.timezone(datetime.timedelta(hours=9))
complete=True
# One initial historical sweep. Scheduled runs always keep their incremental cutoff.
archive=os.environ.get('GITHUB_EVENT_NAME')=='push' and not search_state.get('archiveV1')
print('Collection mode:', 'historical' if archive else 'incremental',flush=True)
# Old pending entries cannot bypass the publication window.
retry_pool=[x for u,x in known_pending.items() if u not in seen and x.get('source') and in_window(x.get('publishedAt'),start,end)][:24]
seen.update(u for u,x in known_pending.items() if not in_window(x.get('publishedAt'),start,end) or x in retry_pool)
for entry in retry_pool:
 if time.monotonic()>deadline-120: break
 u=entry['src']
 reason,fingerprint=bounded_assess(entry,exclude,hashes,blocked)
 # Move attempted entries behind untried candidates, even on failure.
 known_pending.pop(u,None)
 if reason:
  known_pending[u]={**entry,'reason':reason}
  continue
 out.append({k:entry[k] for k in ('src','title','source','publishedAt') if k in entry})
 checked[u]={'reason':None,'hash':str(fingerprint) if fingerprint is not None else None}
 atomic(p,{'photos':out,'history':previous.get('history',[])})
 atomic(checkpoint,progress)
 publish()

queries=['乃木坂46','乃木坂46 メンバー ブログ site:nogizaka46.com','乃木坂46 site:instagram.com','乃木坂46 オフショット 日常','乃木坂46 ライブ','乃木坂46 メンバー 旅行 私服','乃木坂46 ブログ 誕生日','乃木坂46 楽屋 2ショット']
search_start=int(search_state.get('nextQuery',0))%len(queries)
selected_queries=[queries[(search_start+i)%len(queries)] for i in range(4)]
if archive:
 selected_queries=['乃木坂46 ブログ 集合写真 site:nogizaka46.com','乃木坂46 メンバー 日常 休日 ブログ site:nogizaka46.com',
                   '乃木坂46 楽屋 オフショット','乃木坂46 メンバー 2ショット 自撮り','乃木坂46 インスタグラム site:instagram.com',
                   '乃木坂46 メンバー プライベート 旅行 日常','乃木坂46 仲良し 集合写真 ブログ','乃木坂46 イベント ライブ 集合写真']
for q in selected_queries:
 examined=0
 for page in range(1,2 if archive else 3):
  params={'engine':'google_images','start_date':(start.astimezone(jst)-datetime.timedelta(days=1)).strftime('%Y%m%d'),'q':q+' -表紙 -宣材 -プロフィール -生写真 -雑誌 -グラビア -告知 -ポスター -ジャケット','hl':'ja','gl':'jp','ijn':page-1,'api_key':key}
  if archive:params.pop('start_date')
  try:
   with urllib.request.urlopen('https://serpapi.com/search.json?'+urllib.parse.urlencode(params),timeout=40) as f: data=json.load(f)
  except Exception as e:
   complete=False;print('Search request failed:',type(e).__name__);break
  if data.get('error'):
   message=str(data['error']).replace(key,'[redacted]')[:180]
   if re.search(r"hasn.t returned any results|no results (found|for)|did not match any",message,re.I):
    print('No results for',q,'page',page,flush=True)
   else:
    complete=False
    print('Search API error:',message,flush=True)
   break
  print('Image search',q,'page',page,'results',len(data.get('images_results',[])),flush=True)
  for x in data.get('images_results',[]):
   if time.monotonic()>deadline: complete=False;break
   u=x.get('original','');title=x.get('title','');source=x.get('link','')
   if not u.startswith('https://') or u in seen or exclude.search(title+' '+u): continue
   seen.add(u)
   entry={'src':u,'title':title,'source':source,'people':'unknown'}
   if not group_evidence(entry):continue
   if archive:
    if examined>=28:break
    examined+=1
    entry['collection']='archiveV1'
   else:
    stamp=published_photo(entry,start,end)
    if not stamp:
     rejected.append({'src':u,'reason':'publication window or image attribution unverified'})
     continue
    entry['publishedAt']=stamp
   reason,fingerprint=bounded_assess(entry,exclude,hashes,blocked)
   if not reason:
    checked[u]={'reason':None,'hash':str(fingerprint) if fingerprint is not None else None}
    atomic(checkpoint,progress)
   host=urllib.parse.urlsplit(source or u).hostname or 'unknown'
   stats[host]['checked']+=1
   if reason in retry_reasons:
    stats[host]['pending']+=1
    pending_new.append({**entry,'reason':reason})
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
  if time.monotonic()>deadline or len(out)-before>=800: complete=False;break
  time.sleep(1)
 if time.monotonic()>deadline or len(out)-before>=800: complete=False;break
# Advance the cursor together with the final review, never before a failed search.
# Sweep the complete inventory, resuming at the next unchecked URL if time expires.
# Never hold the next photo search behind a full legacy-review sweep.
prioritized=out+[{'src':u,'title':''} for u in sorted(existing)]
reviewed_this_run=0
for entry in prioritized:
 if time.monotonic()>deadline-120: break
 u=entry['src']
 if u in checked: continue
 reason,fingerprint=bounded_assess(entry,exclude,hashes,blocked)
 checked[u]={'reason':reason,'hash':str(fingerprint) if fingerprint is not None else None}
 atomic(checkpoint,progress)
 reviewed_this_run+=1
 known_review.pop(u,None)
 known_pending.pop(u,None)
 if reason in retry_reasons:
  known_pending[u]={'src':u,'reason':reason,'autoExclude':False}
 elif reason:
  known_review[u]={'src':u,'reason':reason,'autoExclude':reason in {'manual exclusion','excluded keyword','announcement text','editorial article','similar to manually excluded image','feedback similarity favors exclusion'}}
 publish()
for entry in pending_new:
 known_pending[entry['src']]=entry
inventory=existing|{x['src'] for x in out}
automatic=sorted(u for u in inventory-manual-blocked if gate_enabled and
                 checked.get(u,{}).get('hash') and checked[u].get('reason') is None and
                 u not in known_review and u not in known_pending)
print('Automatic backgrounds:',len(automatic),'unassessed:',len(inventory-set(checked)),flush=True)
atomic(review_path,{'autoApproved':automatic,'preferenceGate':gate_enabled,'candidates':list(known_review.values()),'pending':list(known_pending.values())[-2000:]})
print('Existing review: '+str(reviewed_this_run)+' checked this run; total cached '+str(len(checked)),flush=True)
Path('photos/quality-report.json').write_text(json.dumps({'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'mode':'historical' if archive else 'incremental','automatic_backgrounds':len(automatic),'unassessed':len(inventory-set(checked)),'existing_reviewed':len(checked),'existing_flagged':len(known_review),'existing_pending':len(known_pending),'new_accepted':len(out)-before,'new_pending':pending_new,'sources':stats,'rejected':rejected},ensure_ascii=False,indent=2))
if archive:
 atomic(search_state_path,{**search_state,'archiveV1':{'at':end.isoformat(),'added':len(out)-before,'complete':complete}})
elif complete:
 atomic(search_state_path,{**search_state,'nextQuery':(search_start+len(selected_queries))%len(queries),'lastRun':end.isoformat()})
else:print('Incomplete search; retaining previous publication cutoff',flush=True)
if len(out)==before:
 publish(True)
 print('No new candidates')
 raise SystemExit(0)
p.parent.mkdir(exist_ok=True)
history=previous.get('history',[{'date':'2026-12-12','added':before}])
history.append({'date':datetime.datetime.now(datetime.timezone.utc).date().isoformat(),'added':len(out)-before})
atomic(p,{'photos':out,'history':history})
publish(True)
print('Registered candidates:',len(existing)+len(out))
