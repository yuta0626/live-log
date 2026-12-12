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
@lru_cache(maxsize=128)
def robots(origin):
 r=urllib.robotparser.RobotFileParser(origin+'/robots.txt')
 try:r.read()
 except Exception:return None
 return r
@lru_cache(maxsize=256)
def article_context(url):
 if not url:return ''
 try:
  p=urllib.parse.urlsplit(url)
  if p.scheme!='https':return ''
  r=robots(p.scheme+'://'+p.netloc)
  if not r or not r.can_fetch('LiveLogPhotoIndex',url):return ''
  from bs4 import BeautifulSoup
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'LiveLogPhotoIndex/1.0'}),timeout=6) as f:
   soup=BeautifulSoup(f.read(500000),'html.parser')
  return ' '.join(t.get_text(' ',strip=True) for t in soup.select('title,h1,article p')[:12])[:3000]
 except Exception:return ''
@lru_cache(maxsize=1)
def second_model():
 from transformers import SiglipModel,SiglipProcessor
 n='google/siglip-base-patch16-224'
 return SiglipModel.from_pretrained(n).eval(),SiglipProcessor.from_pretrained(n)
def assess(x,exclude,hashes,blocked):
 u=x.get('src','')
 if u in blocked:return 'manual exclusion',None
 if exclude.search(x.get('title','')+' '+u):return 'excluded keyword',None
 host=urllib.parse.urlsplit(x.get('source') or u).hostname or ''
 if not any(host==d or host.endswith('.'+d) for d in ('nogizaka46.com','natalie.mu','oricon.co.jp','mantan-web.jp','nikkansports.com','billboard-japan.com','spice.eplus.jp','crank-in.net','ameblo.jp','wikimedia.org','popnroll.tv','livedoor.com','livedoor.jp')):return 'unverified source',None
 try:
  parts=urllib.parse.urlsplit(u)
  if parts.scheme!='https':return 'invalid URL',None
  r=robots(parts.scheme+'://'+parts.netloc)
  if r is None or not r.can_fetch('LiveLogPhotoIndex',u):return 'automated access not permitted',None
  req=urllib.request.Request(u,headers={'User-Agent':'LiveLogPhotoIndex/1.0'})
  with urllib.request.urlopen(req,timeout=8) as f: raw=f.read(8_000_001)
  if len(raw)>8_000_000:return 'oversize',None
  im=Image.open(io.BytesIO(raw)).convert('RGB')
  if min(im.size)<200:return 'low resolution',None
  im.thumbnail((768,768))
  ph=imagehash.phash(im)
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
  hashes.append(ph)
  return None,ph
 except Exception:return 'image unavailable or analysis failed',None
