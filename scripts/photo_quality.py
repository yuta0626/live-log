import io,re,json,urllib.request,urllib.parse,urllib.robotparser
from functools import lru_cache
from pathlib import Path
from PIL import Image
import imagehash
import pytesseract
import torch
from transformers import CLIPModel, CLIPProcessor
@lru_cache(maxsize=1)
def model():
 name='openai/clip-vit-base-patch32'
 return CLIPModel.from_pretrained(name).eval(),CLIPProcessor.from_pretrained(name)
import datetime, ipaddress, socket

class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):return None
public_opener=urllib.request.build_opener(NoRedirect())

def public_open(req,timeout):
 p=urllib.parse.urlsplit(req.full_url)
 if p.scheme!='https' or not p.hostname or p.username or p.password or p.port not in (None,443):
  raise ValueError('Public HTTPS URLs only')
 if not all(ipaddress.ip_address(row[4][0]).is_global for row in socket.getaddrinfo(p.hostname,443)):
  raise ValueError('Non-public address')
 return public_opener.open(req,timeout=timeout)

@lru_cache(maxsize=128)
def robots(origin):
 r=urllib.robotparser.RobotFileParser(origin+'/robots.txt')
 try:
  req=urllib.request.Request(origin+'/robots.txt',headers={'User-Agent':'LiveLogPhotoIndex/1.0'})
  with public_open(req,timeout=4) as response:
   content=response.read(256000).decode('utf-8',errors='replace')
  r.parse(content.splitlines())
 except urllib.error.HTTPError as exc:
  if exc.code!=404:return None
  r.parse(['User-agent: *','Disallow:'])
 except Exception:return None
 return r
@lru_cache(maxsize=12)
def article_page(url):
 if not url:return ''
 try:
  p=urllib.parse.urlsplit(url)
  if p.scheme!='https':return ''
  r=robots(p.scheme+'://'+p.netloc)
  if not r or not r.can_fetch('LiveLogPhotoIndex',url):return ''
  from bs4 import BeautifulSoup
  with public_open(urllib.request.Request(url,headers={'User-Agent':'LiveLogPhotoIndex/1.0'}),timeout=6) as f:
   soup=BeautifulSoup(f.read(500000),'html.parser')
  return soup
 except Exception:return ''
def article_context(url):
 soup=article_page(url)
 if not soup:return ''
 return ' '.join(t.get_text(' ',strip=True) for t in soup.select('title,h1,article p')[:12])[:3000]

def in_window(value,start,end):
 try:
  dt=datetime.datetime.fromisoformat(value.replace('Z','+00:00'))
  if dt.tzinfo is None:
   # Day-only evidence is usable only for complete days in Japan.
   if len(value)!=10:return False
   dt=dt.replace(tzinfo=datetime.timezone(datetime.timedelta(hours=9)))
   return start<dt and dt+datetime.timedelta(days=1)<=end
  return start<dt<=end
 except (AttributeError,TypeError,ValueError):return False

def published_photo(entry,start,end):
 url=entry.get('source','')
 soup=article_page(url)
 if not soup:return None
 images={urllib.parse.urljoin(url,tag.get('content') or tag.get('src') or tag.get('data-src') or '')
         for tag in soup.select('meta[property="og:image"],meta[name="twitter:image"],article img,main img')}
 if entry['src'] not in images:return None
 stamps=[t.get('content') or t.get('datetime') for t in soup.select(
  'meta[property="article:published_time"],meta[itemprop="datePublished"],time[itemprop="datePublished"],article time[pubdate]')]
 if not stamps:
  times=soup.select('article time[datetime]')
  if len(times)==1 and times[0].find_parent('article').find('img',src=entry['src']):
   stamps.append(times[0].get('datetime'))
 for tag in soup.select('script[type="application/ld+json"]'):
  try:data=json.loads(tag.string or '')
  except ValueError:continue
  for obj in data if isinstance(data,list) else [data]:
   if not isinstance(obj,dict):continue
   for item in [obj]+(obj.get('@graph') if isinstance(obj.get('@graph'),list) else []):
    if isinstance(item,dict) and item.get('@type') in ('Article','NewsArticle','BlogPosting','SocialMediaPosting') and 'datePublished' in item:
     stamps.append(item['datePublished'])
 if stamps and all(in_window(s,start,end) for s in stamps):return stamps[0]
 return None

@lru_cache(maxsize=1)
def second_model():
 from transformers import SiglipModel,SiglipProcessor
 n='google/siglip-base-patch16-224'
 return SiglipModel.from_pretrained(n).eval(),SiglipProcessor.from_pretrained(n)
def load_image(u):
 parts=urllib.parse.urlsplit(u)
 if parts.scheme!='https':raise ValueError('invalid URL')
 r=robots(parts.scheme+'://'+parts.netloc)
 if r is None or not r.can_fetch('LiveLogPhotoIndex',u):raise ValueError('robots')
 req=urllib.request.Request(u,headers={'User-Agent':'LiveLogPhotoIndex/1.0'})
 with public_open(req,timeout=8) as f: raw=f.read(8_000_001)
 if len(raw)>8_000_000:raise ValueError('oversize')
 im=Image.open(io.BytesIO(raw)).convert('RGB')
 if min(im.size)<200:raise ValueError('low resolution')
 im.thumbnail((768,768))
 return im
def embedding(im):
 m,p=model()
 with torch.no_grad():
  v=m.get_image_features(**p(images=im,return_tensors='pt'))
 return torch.nn.functional.normalize(v,dim=-1)[0]
REFERENCE_CACHE=Path('photos/reference-features.json')
def build_references(limit=24, checkpoint=None):
 path=Path('photos/feedback.json')
 d=json.loads(path.read_text()) if path.exists() else {}
 cache=json.loads(REFERENCE_CACHE.read_text()) if REFERENCE_CACHE.exists() else {}
 if cache.get('model')!='openai/clip-vit-base-patch32':cache={'model':'openai/clip-vit-base-patch32','items':{}}
 items=cache['items']
 urls=list(dict.fromkeys(d.get('preferred',[])+d.get('urls',[])))
 import time
 now=time.time()
 todo=[u for u in urls if u not in items or ('vector' not in items[u] and now-items[u].get('attempt',0)>86400)]
 # Interleave preferred and excluded examples so both classes are available early.
 preferred=set(d.get('preferred',[]))
 good=[u for u in todo if u in preferred]
 bad=[u for u in todo if u not in preferred]
 from itertools import zip_longest
 todo=[u for pair in zip_longest(good,bad) for u in pair if u is not None]
 for u in todo[:limit]:
  try:
   im=load_image(u)
   items[u]={'vector':embedding(im).tolist(),'hash':str(imagehash.phash(im))}
  except Exception:
   items[u]={'attempt':time.time()}
  tmp=REFERENCE_CACHE.with_suffix('.tmp')
  tmp.write_text(json.dumps(cache,separators=(',',':')))
  tmp.replace(REFERENCE_CACHE)
  if checkpoint is not None: checkpoint()
 print('Reference features:',sum('vector' in items.get(u,{}) for u in urls),'/',len(urls),flush=True)
@lru_cache(maxsize=1)
def references():
 path=Path('photos/feedback.json')
 if not path.exists() or not REFERENCE_CACHE.exists():return [],[],[]
 d=json.loads(path.read_text())
 cache=json.loads(REFERENCE_CACHE.read_text())
 if cache.get('model')!='openai/clip-vit-base-patch32':return [],[],[]
 items=cache['items']
 good=[];bad=[];bad_hash=[]
 for label,group in [('preferred',good),('urls',bad)]:
  for u in dict.fromkeys(d.get(label,[])):
   entry=items.get(u,{})
   if 'vector' not in entry:continue
   group.append(torch.tensor(entry['vector'],dtype=torch.float32))
   if label=='urls':bad_hash.append(imagehash.hex_to_hash(entry['hash']))
 print('Usable feedback examples:',len(good),len(bad),flush=True)
 return good,bad,bad_hash
def matches_preference(g,b):
 # Descending cosine similarities, three independent reference rows per class.
 return (len(g)==len(b)==3 and g[2]>.80 and g[2]-b[0]>.05
         and (sum(g)-sum(b))/3>.08)

def group_evidence(x):
 import unicodedata
 u=x.get('src','')
 title=unicodedata.normalize('NFKC',x.get('title') or '')
 host=urllib.parse.urlsplit(u).hostname or ''
 if re.search(r'イコラブ|ノイミー|ニアジョイ|≒JOY|ももクロ|対バン|合同出演|[0-9]+組(?:が)?(?:集合|出演|集結)|櫻坂|欅坂|日向坂|坂道グループ|坂道合同|坂道選抜|(?:AKB|SKE|NMB|HKT|NGT|STU)48|ME:I|≠ME|=LOVE|ももいろクローバー|FRUITS\s*ZIPPER|コラボ|共演|ドリームチーム|をカバー|カバー披露|元乃木坂|ソロデビュー',title+' '+u,re.I):return False
 return (host=='nogizaka46.com' or host.endswith('.nogizaka46.com')
         or bool(re.search(r'乃木坂\s*46|\bnogizaka\s*46\b',title,re.I)))

def feedback_validation():
 # Hold out each example and its near-duplicates to avoid inflated accuracy.
 d=json.loads(Path('photos/feedback.json').read_text())
 items=json.loads(REFERENCE_CACHE.read_text())['items']
 rows=[]
 for label,urls in [('preferred',d.get('preferred',[])),('excluded',d.get('urls',[]))]:
  for u in dict.fromkeys(urls):
   e=items.get(u,{})
   if 'vector' in e and 'hash' in e:
    rows.append((label,torch.tensor(e['vector']),imagehash.hex_to_hash(e['hash'])))
 results={}
 errors=[]
 score_rows=[]
 gate={k:{'passed':0,'tested':0} for k in ('preferred','excluded')}
 for margin in (.0,.015,.025,.04,.06):
  counts={label:{'correct':0,'wrong':0,'hold':0} for label in ('preferred','excluded')}
  for label,v,h in rows:
   scores={}
   neighbors={}
   for target in counts:
    top=sorted((float(v@w) for other,w,ph in rows if other==target and h-ph>5),reverse=True)[:3]
    if len(top)==3:scores[target]=sum(top)/3
    neighbors[target]=top
   if margin==0 and len(scores)==2:
    gate[label]['tested']+=1
    gate[label]['passed']+=int(matches_preference(neighbors['preferred'],neighbors['excluded']))
   if margin==0.0 and len(scores)==2: score_rows.append((label,scores['preferred']-scores['excluded']))
   if len(scores)!=2 or abs(scores['preferred']-scores['excluded'])<=margin:
    counts[label]['hold']+=1
   else:
    predicted=max(scores,key=scores.get)
    counts[label]['correct' if predicted==label else 'wrong']+=1
    if predicted!=label and margin==0.0: errors.append({'label':label,'hash':str(h),'preferred_score':scores['preferred'],'excluded_score':scores['excluded']})
  results[str(margin)]=counts
 # Evaluate asymmetric decision thresholds without changing production decisions.
 # Record a conservative candidate policy for shadow evaluation only.
 # Adoption requires positive evidence; removal requires stronger negative evidence.
 candidate_policy={'adoptMargin':.08,'removeMargin':.08,'mode':'validation-only'}
 policies={}
 for adopt in (.025,.04,.06,.08,.10,.12):
  for remove in (.025,.04,.06,.08):
   counts={label:{'adopt':0,'remove':0,'hold':0} for label in ('preferred','excluded')}
   for label,delta in score_rows:
    decision='adopt' if delta>adopt else ('remove' if delta< -remove else 'hold')
    counts[label][decision]+=1
   policies[f'{adopt}/{remove}']=counts
 gate['enabled']=gate['excluded']['tested']>=100 and gate['preferred']['tested']>=100 and gate['excluded']['passed']==0 and gate['preferred']['passed']>0
 report={'displayGate':gate,'examples':len(rows),'method':'leave-one-out excluding perceptual near duplicates','margins':results,'errors':errors,'asymmetricPolicies':policies,'scoredExamples':len(score_rows),'candidatePolicy':candidate_policy}
 path=Path('photos/feedback-validation.json')
 tmp=path.with_suffix('.tmp')
 tmp.write_text(json.dumps(report,indent=2))
 tmp.replace(path)
 print('Feedback validation:',json.dumps(report),flush=True)
 # Bounded diagnostic batch: evaluate previously misclassified examples first.
 # Keep the results separate from production acceptance and removal.
 diagnostic_path=Path('photos/visual-validation.json')
 diagnostic=json.loads(diagnostic_path.read_text()) if diagnostic_path.exists() else {}
 error_hashes={e['hash'] for e in errors}
 candidates=[(label,u,e) for label,urls in [('preferred',d.get('preferred',[])),('excluded',d.get('urls',[]))] for u in dict.fromkeys(urls) if (e:=items.get(u,{})).get('hash') in error_hashes]
 import time
 start=time.monotonic()
 for label,u,e in candidates:
  if u in diagnostic or time.monotonic()-start>120:continue
  try:
   im=load_image(u)
   if str(imagehash.phash(im))!=e['hash']:
    print('Visual diagnostic skipped: image fingerprint changed',flush=True)
    continue
   diagnostic[u]={'label':label,**visual_evidence(im)}
  except Exception as exc:
   print('Visual diagnostic failed:',type(exc).__name__,str(exc)[:240],flush=True)
   continue
  tmp=diagnostic_path.with_suffix('.tmp')
  tmp.write_text(json.dumps(diagnostic,indent=2))
  tmp.replace(diagnostic_path)
 print('Visual error diagnostics:',len(diagnostic),'/',len(candidates),flush=True)

 return gate['enabled']

def visual_evidence(im):
 # Shared visual signals for future calibration; no decision changes.
 labels=['a candid photograph of Japanese female idols backstage or performing a live concert','a casual personal blog snapshot of Japanese female idols','a magazine editorial fashion portrait or studio photoshoot','a promotional poster advertisement announcement or album cover with text','an official artist profile headshot or merchandise product','an unrelated image or screenshot']
 m,p=model()
 with torch.no_grad(): scores=m(**p(text=labels,images=im,return_tensors='pt',padding=True)).logits_per_image.softmax(dim=1)[0]
 sm,sp=second_model()
 with torch.no_grad(): other=sm(**sp(text=labels,images=im,return_tensors='pt',padding='max_length')).logits_per_image[0]
 return {'clipPreferred':float(scores[:2].sum()),'clipClass':int(scores.argmax()),'siglipClass':int(other.argmax())}
def assess(x,exclude,hashes,blocked):
 u=x.get('src','')
 if u in blocked:return 'manual exclusion',None
 if not group_evidence(x):return 'group not confirmed',None
 if exclude.search(x.get('title','')+' '+u):return 'excluded keyword',None
 host=urllib.parse.urlsplit(x.get('source') or u).hostname or ''
 if not host:return 'unverified source',None
 try:
  im=load_image(u)
  ph=imagehash.phash(im)
  good,bad,bad_hash=references()
  if any(ph-h<=5 for h in bad_hash):return 'similar to manually excluded image',ph
  if any(ph-h<=5 for h in hashes):return 'similar image',ph
  words=pytesseract.image_to_data(im,lang='jpn+eng',output_type=pytesseract.Output.DICT)
  area=sum(w*h for w,h,t,c in zip(words['width'],words['height'],words['text'],words['conf']) if t.strip() and float(c)>50)
  if area/(im.width*im.height)>.08:return 'text-heavy image',ph
  if re.search(r'発売日|予約受付|開催決定|チケット販売|好評発売|配信決定|COMING SOON', ' '.join(words['text']),re.I):return 'announcement text',ph
  context=article_context(x.get('source',''))
  if re.search(r'表紙を飾|撮り下ろし|グラビア|写真集.{0,15}先行カット|発売記念',context):return 'editorial article',ph
  m,p=model()
  labels=['a candid photograph of Japanese female idols backstage or performing a live concert','a casual personal blog snapshot of Japanese female idols','a magazine editorial fashion portrait or studio photoshoot','a promotional poster advertisement announcement or album cover with text','an official artist profile headshot or merchandise product','an unrelated image or screenshot']
  with torch.no_grad(): scores=m(**p(text=labels,images=im,return_tensors='pt',padding=True)).logits_per_image.softmax(dim=1)[0]
  if int(scores.argmax())>1 or float(scores[:2].sum())<.80:return 'visual classification uncertain or excluded',ph
  sm,sp=second_model()
  with torch.no_grad(): other=sm(**sp(text=labels,images=im,return_tensors='pt',padding='max_length')).logits_per_image[0]
  if int(other.argmax())>1:return 'second model disagrees; hold',ph
  if good and bad:
   v=embedding(im)
   g=sorted((float(v@a) for a in good),reverse=True)[:3]
   b=sorted((float(v@a) for a in bad),reverse=True)[:3]
   if sum(b)/len(b)>=sum(g)/len(g)+.025:return 'feedback similarity favors exclusion',ph
   if not matches_preference(g,b):return 'preference uncertain; hold',ph
  else:return 'preference uncertain; hold',ph
  hashes.append(ph)
  return None,ph
 except Exception:return 'image unavailable or analysis failed',None
