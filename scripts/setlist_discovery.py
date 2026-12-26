"""Quota-free discovery of public setlist pages, not a search API proxy."""
import re
import time
import datetime
import json
import urllib.parse as u
import urllib.robotparser
import urllib.error
from html.parser import HTMLParser
import xml.etree.ElementTree as ET
import unicodedata
from collections import OrderedDict
from threading import RLock
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED

AGENT = 'LiveLogSetlistResearch/1.0'

def norm(s):
    return unicodedata.normalize('NFKC', u.unquote(str(s))).casefold()

def key(s):
    return re.sub(r'[^\w]', '', norm(s))

def canonical(url):
    try:
        p = u.urlsplit(url)
        if p.scheme != 'https' or not p.hostname or p.username or p.password or p.port not in (None,443):
            return None
        if p.path.lower().endswith(('.jpg','.jpeg','.png','.webp','.pdf','.mp3','.mp4','.zip')):
            return None
        query = u.urlencode([(k,v) for k,v in u.parse_qsl(p.query,keep_blank_values=True) if not k.startswith('utm_') and k not in ('fbclid','gclid','replytocom','share','amp')])
        path=re.sub(r'%[0-9a-fA-F]{2}',lambda m:m[0].upper(),p.path or '/')
        return u.urlunsplit(('https',p.hostname,path,query,''))
    except ValueError:
        return None

def url_key(url):
    value=canonical(url)
    if not value: return None
    p=u.urlsplit(value)
    return (p.hostname.removeprefix('www.'),p.path.rstrip('/') or '/',tuple(sorted(u.parse_qsl(p.query,keep_blank_values=True))))

def in_range333(text,date):
    for y,m,d,y2,m2,d2 in re.findall(r'(?<!\d)(?:(\d{4})[年./-])?(\d{1,2})[月./-](\d{1,2})日?\s*[~〜～–—-]\s*(?:(\d{4})[年./-])?(?:(\d{1,2})[月./-])?(\d{1,2})(?!\d)',norm(text)):
        try:
            end_month=int(m2 or m)
            rollover=end_month<int(m)
            year=int(y or date.year-(rollover and date.month<=end_month))
            start=datetime.date(year,int(m),int(d))
            end=datetime.date(int(y2 or year+rollover),end_month,int(d2))
            if start<=date<=end:return True
        except ValueError:continue
    return False

def noise333(url):
    p=u.urlsplit(url)
    return bool(re.search(r'(?:^|\.)(?:tiktok\.com|instagram\.com|x\.com|twitter\.com|youtube\.com|facebook\.com|youtu\.be)$',p.hostname or '') or re.search(r'/(?:profile|biography|goods|shop|discography|wp-admin|wp-login|login|register|privacy|contact)(?:/|$)',p.path,re.I))

def mismatched_date(text,date,sitemap=False):
    text=norm(text)
    if in_range333(text,date):return False
    # A range or multiple years can be a tour archive: do not exclude if the target year is present.
    years=set(map(int,re.findall(r'(?<!\d)((?:19|20)\d{2})(?!\d)',text)))
    if years and date.year not in years: return True
    if sitemap:
        month=re.search(rf'(?<!\d){date.year}[-_/](0?[1-9]|1[0-2])(?!\d)',text)
        if month and int(month[1])!=date.month:
            # Articles can be filed a day later around month boundaries.
            return not (date.day>=27 and int(month[1])==date.month%12+1)
    compact_dates=re.findall(r'(?<!\d)((?:19|20)\d{2})(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])(?!\d)',text)
    if compact_dates and not re.search(rf'{date.year}[年./_-]?0?{date.month}[月./_-]?0?{date.day}(?!\d)',text):return True
    full=re.findall(r'(?<!\d)((?:19|20)\d{2})\s*[年./_-]\s*(0?[1-9]|1[0-2])\s*[月./_-]\s*(0?[1-9]|[12]\d|3[01])(?!\d)',text)
    if full and (date.year,date.month,date.day) not in {tuple(map(int,x)) for x in full}:
        return True
    return False

def cited_setlist_host(body,base):
    parser=Links();parser.feed(body)
    hosts=set()
    for href,label in parser.links:
        if not (re.search(r'引用|出典|転載|source|reference',label,re.I) and re.search(r'セトリ|セットリスト|set.?list',label,re.I)): continue
        url=canonical(u.urljoin(base,href))
        if url:
            host=u.urlsplit(url).hostname.removeprefix('www.')
            if host!=u.urlsplit(base).hostname.removeprefix('www.'): hosts.add(host)
    return sorted(hosts)[0] if hosts else None

def song_alias(title, artist=''):
    if key(artist) in ('bump','bumpofchicken','バンプオブチキン','バンプ'):
        return {'nijiwomatsuhito':'虹を待つ人','tentaikansoku':'天体観測','sirius':'シリウス','sharinnouta':'車輪の唄','kinensatsuei':'記念撮影','hanashigashitaiyo':'話がしたいよ','makkanasorawomitadarouka':'真っ赤な空を見ただろうか','ribbon':'リボン','bouennomarch':'望遠のマーチ','shinsekai':'新世界','nagareboshinoshotai':'流れ星の正体','lamp':'ランプ','mayday':'メーデー','gekkou':'月虹','planetarium':'プラネタリウム','diamond':'ダイヤモンド','housekininattahi':'宝石になった日','glassnoblues':'ガラスのブルース','メロディフラッグ':'メロディーフラッグ','torch':'トーチ','colony':'コロニー','乗車券':'乗車権','rayfeat.初音ミク':'ray','rayfeat.hatsunemiku':'ray','ray feat.初音ミク':'ray','ray feat. hatsune miku':'ray'}.get(title,title)
    return title

def one_typing_edit(a,b):
    if a==b or min(len(a),len(b))<6 or abs(len(a)-len(b))>1 or not all(re.fullmatch(r"[a-z0-9!'&.\-]+",x) for x in (a,b)): return False
    if len(a)==len(b):
        diff=[i for i,(x,y) in enumerate(zip(a,b)) if x!=y]
        return len(diff)==1 or (len(diff)==2 and diff[1]==diff[0]+1 and a[diff[0]]==b[diff[1]] and a[diff[1]]==b[diff[0]])
    if len(a)>len(b): a,b=b,a
    i=next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),len(a))
    return a[i:]==b[i+1:]

def catalogue_titles(artist,path='index.html'):
    try:
        from pathlib import Path
        raw=Path(path).read_text().split('const imported=',1)[1]
        data=json.JSONDecoder().raw_decode(raw)[0]['songs']
        name={'bumpofchicken':'BUMP','bump':'BUMP','バンプ':'BUMP','バンプオブチキン':'BUMP','乃木坂46':'乃木坂'}.get(key(artist),artist)
        return [x['title'] for x in data.get(name,[])]
    except (OSError,IndexError,KeyError,ValueError): return []

def excluded_source330(source):
    if source.get('comparisonExclusion'): return source['comparisonExclusion']
    heading=norm(source.get('pageTitle') or source.get('title',''))
    if re.search(r'(?:セトリ|セットリスト|set.?list)[「」\s]*(?:の)?(?:予想|予測|考察|prediction|predicted)|(?:予想|予測|predicted)[\sの]*(?:セトリ|セットリスト|set.?list)',heading):
        return '予想記事（実演奏資料ではない）'
    if sum(bool(re.search(r'\([a-z]\)\s*[/／]\s*.+\([a-z]\)',norm(t))) for t in source.get('songs',[]))>=2:
        return '複数パターン未確定（対象公演の曲順ではない）'
    return ''

def encore_suffix330(title,cat):
    t=norm(title).strip()
    m=re.fullmatch(r'(.*?)\s*\(\s*(?:(?:ダブル|トリプル|double|triple)\s*)?(?:アンコール|encore|en)(?:\s*[#＃]?\s*\d+)?\s*\)[.。…]*',t)
    if m and re.sub(r'\s+','',t) not in cat and re.sub(r'\s+','',m[1]) in cat:
        return m[1].strip(),True
    return t,False

def trailing_annotation331(title,cat):
    # A separately labelled section starts AFTER this row; never strip a real title.
    t=norm(title).strip()
    compact=lambda v:re.sub(r'\s+','',v)
    if compact(t) in cat:return t,None
    for pattern,kind in ((r'(.*?)\s+アンコール\s*[#＃]?\s*([1-9]\d*)[.。…]*','numbered'),(r'(.*?)\s*(?:記事を読む|続きを読む)[.。…]*','article')):
        m=re.fullmatch(pattern,t)
        if m and compact(m[1].strip()) in cat:return m[1].strip(),kind
    return t,None

def normalized_rows328(sources,artist='',catalogue=()):
    """Conservative annotation and SE handling; preserve row order and real repetitions."""
    def compact(t): return re.sub(r'\s+','',norm(t).strip())
    cat={compact(t) for t in catalogue}
    variants={t.translate(str.maketrans('剥剝','剝剥')):t for t in cat if ('剥' in t)^('剝' in t)}
    annotation=r'(?:(?:long|short|full|extended|acoustic|band|piano|orchestra)\s*(?:version|ver\.?|mix)|(?:ロング|ショート|アコースティック|バンド|ピアノ)\s*(?:版|バージョン|アレンジ)|恥ずかし島|(?:メイン|センター|サブ|バックステージ|花道|アリーナ|b|c|サテライト)\s*(?:ステージ|stage)|(?:main|center|sub|b|c|satellite)\s*stage)'
    parsed=[]; explicit={}; numbered={}
    for x in sources:
        if excluded_source330(x) or x.get('dateScopeUnverified') or not x.get('eligibleForOrderComparison') or x.get('sourceOriginHost'): continue
        host=u.urlsplit(x.get('resolvedUrl') or x['url']).hostname.removeprefix('www.')
        rows=[]; indices=[]; boundary=None; encore=False
        for i,raw in enumerate(x.get('songs',[])):
            t=norm(raw).strip()
            if i==0 and compact(t) not in cat and compact(t) in ('overture','se・overture','seoverture','se・overtureoverture','seovertureoverture'):continue
            if re.match(r'^\(en(?:[.\s-]*\d+)?\)',t): encore=True;t=re.sub(r'^\(en(?:[.\s-]*\d+)?\)\s*','',t)
            if compact(t) not in cat:
                acoustic=re.sub(r'\s+[-−–—]\s*(?:アコースティック|acoustic)\s*(?:ver\.?|version|バージョン)\s*[-−–—]$','',t).strip()
                if compact(acoustic) in cat:t=acoustic
                t=variants.get(compact(t),t)
                note_free=re.sub(r'(\((?:c|センター|歌唱|出演)\s*:[^()]{1,120}\))\s*※[^()※]{1,60}$',r'\1',t)
                base=re.sub(r'\s*\((?:(?:(?:\d+(?:・\d+)*期生|浴衣ver\.?|アコースティックver\.?)[、,]\s*)?(?:c|センター|歌唱|出演)\s*[:：][^()]{1,120}|全員|(?:[0-9]+期生[・、])*(?:[0-9・、~]+期生)|[一-龥々ぁ-んァ-ヶ]{1,8}(?:・[一-龥々ぁ-んァ-ヶ]{1,8})+)\)$','',note_free.replace('\u200b','')).strip()
                base=re.sub(r'^『(.+)』$',r'\1',base)
                if compact(base) not in cat:base=re.sub(r'\s*\((?:acoustic|アコースティック)\s*(?:ver\.?|version|バージョン)\)$','',base).strip()
                base2=re.sub(r'\s+[-−–—]\s*(?:アコースティック|acoustic)\s*(?:ver\.?|version|バージョン)\s*[-−–—]$','',base).strip()
                if compact(base2) in cat:base=base2
                if compact(base) in cat or (re.search(r'\((?:c|センター|歌唱|出演)\s*:',t) and any(other.get('eligibleForOrderComparison') and not other.get('dateScopeUnverified') and not other.get('sourceOriginHost') and not excluded_source330(other) and u.urlsplit(other.get('resolvedUrl') or other['url']).hostname.removeprefix('www.')!=host and len(other.get('songs',[]))==len(x['songs']) and compact(other['songs'][i])==compact(base) for other in sources)):t=base
            if artist=='BUMP' and t=='星の鳥' and t not in cat:continue
            t,labelled=encore_suffix330(t,cat);encore=encore or labelled
            t,kind=trailing_annotation331(t,cat)
            if kind=='numbered':numbered.setdefault(x['url'],i)
            next_encore=bool(re.search(r'\s+(?:ダブル|トリプル)?アンコール\s*$',t))
            t=re.sub(r'\s+(?:ダブル|トリプル)?アンコール\s*$','',t)
            m=re.fullmatch(r'(.*?)\s*\(([^()]*)\)[.。…]*',t)
            if m and compact(t) not in cat:
                base,note=m[1].strip(),m[2].strip()
                if re.fullmatch(r's\.?e\.?|入場曲|退場曲|開演se|転換se',note):
                    explicit.setdefault(compact(base),set()).add(host);encore=encore or next_encore;continue
                if compact(base) in cat and re.fullmatch(annotation,note): t=base
            t=re.sub(r'\s*(?:\((?:新曲|初披露|ライブ初披露|この日がライブ初披露|acoustic(?: version)?|アコースティック(?:バージョン)?)\)|\*acoustic(?: version)?)\s*$','',t,flags=re.I)
            t=compact(t); t=t if t in cat else song_alias(t,artist)
            if encore and boundary is None: boundary=len(rows)
            rows.append(t);indices.append(i);encore=encore or next_encore
        if any(not t or t in ('ホーム','トップ','セットリスト','メニュー','公演情報','目次') for t in rows): continue
        parsed.append((host,rows,boundary,x,indices))
    # The publisher may have split a title into adjacent list items at a Japanese comma.
    before336=[(h,list(a),b) for h,a,b,x,ix in parsed]
    for k,(h,a,b,x,ix) in enumerate(parsed):
        for i,(left,right) in enumerate(zip(a,a[1:])):
            joined=left+'、'+right
            if joined not in cat or left in cat or right in cat or b==i+1:continue
            fixed=a[:i]+[joined]+a[i+2:]
            boundary=b-(i<b) if b is not None else None
            if any(oh!=h and row==fixed and (None in (boundary,ob) or boundary==ob) for oh,row,ob in before336):
                parsed[k]=(h,fixed,boundary,x,ix[:i+1]+ix[i+2:]);break
    # Expand only when a different dated source contains exactly those adjacent entries.
    # Keep the raw index for each entry; one medley label may map to two positions.
    original=[(h,list(a),b) for h,a,b,_,_ in parsed]
    for k,(h,a,b,x,ix) in enumerate(parsed):
        for i,t in enumerate(a):
            if t in cat:continue
            reprise=re.sub(r'[~〜]reprise[~〜]$','reprise',t)
            if t!=reprise and any(oh!=h and i<len(row) and row[i]==reprise for oh,row,ob in original):
                a[i]=reprise;continue
            short=re.sub(r'\([一-龥々ぁ-んァ-ヶ]{2,9}\)$','',t)
            opts={v for v in cat if v==short or v.startswith(t+'ミュージカル') or v.startswith(t+'〜ミュージカル')}
            if len(opts)==1 and (short==t or any(same==h and src.get("parseMethod")=="music-event-verified" and len(raw)==len(a) and raw[i] in opts for same,raw,_,src,_ in parsed)) and any(oh!=h and len(row)==len(a) and row[i] in opts and (b==ob or None in (b,ob)) for oh,row,ob in original):
                a[i]=next(iter(opts))
        for i,t in enumerate(a):
            parts=re.split(r'[,/+]',t)
            if t in cat or len(parts)!=2 or not all(parts) or not any(v in cat for v in parts):continue
            if any(oh!=h and len(row)==len(a)+1 and row[i:i+2]==parts and (b is None or ob is None or ob==b+(i<b)) for oh,row,ob in original):
                a[i:i+1]=parts;ix.insert(i,ix[i])
                parsed[k]=(h,a,b+(i<b) if b is not None else None,x,ix)
                break
    if 'メドレー' not in cat:
        structured={(h,tuple(a)) for h,a,b,x,ix in parsed if x.get('parseMethod')=='music-event-verified'}
        parsed=[r for r in parsed if r[3].get('parseMethod') or r[1].count('メドレー')!=1 or (r[0],tuple(t for t in r[1] if t!='メドレー')) not in structured]
    anchors=[(h,list(rows)) for h,rows,b,x,ix in parsed if cat and len(rows)>=6 and all(t in cat for t in rows)]
    # Require an unmodified complete list and two distinct hosts with different SE counts.
    learned=set()
    for entry in getattr(sources,'tourSE',[]):
        t=entry['title']
        if t in cat or t in explicit:continue
        for ah,a in anchors:
            versions={h:r.count(t) for h,r,b,x,ix in parsed if h!=ah and t in r and [v for v in r if v!=t]==a and (b is None or t not in r[b:])}
            if len(set(versions.values()))>=2:learned.add((t,tuple(a)))
    corrected=[]
    for h,rows,b,x,ix in parsed:
        omit=[]
        for i,t in enumerate(rows):
            if (t,tuple(v for v in rows if v!=t)) in learned and (b is None or t not in rows[b:]):
                omit.append(i);continue
            theme=re.fullmatch(r'([a-z0-9]{5,})のテーマ',t)
            if i==0 and theme and t not in cat and b is not None and b>1:
                alias='themeof'+theme[1]
                if alias not in cat and any(ah!=h and a==rows[1:] and ab==b-1 and explicit.get(alias,set())-{h,ah} for ah,a,ab,ax,ai in parsed if len(a)>=6 and all(v in cat for v in a)):
                    omit.append(i);continue
            labels=explicit.get(t,set())-{h}
            if t in cat or not labels: continue
            for ah,a in anchors:
                if ah==h or not labels-{ah}: continue
                if (i==0 and len(rows)>1 and a[0]==rows[1]) or (i==len(rows)-1 and i>0 and a[-1]==rows[i-1]) or (0<i<len(rows)-1 and any(a[j:j+2]==[rows[i-1],rows[i+1]] for j in range(len(a)-1))):
                    omit.append(i);break
        corrected.append((h,[t for i,t in enumerate(rows) if i not in omit],None if b is None else b-sum(i<b for i in omit),x,[v for i,v in enumerate(ix) if i not in omit]))
    result=[]
    for h,rows,b,x,ix in corrected:
        if b is None and x['url'] in numbered:
            candidate=sum(i<=numbered[x['url']] for i in ix)
            # Unparenthesized numbering is ambiguous; two dated independent full lists
            # must corroborate the boundary, not just the title.
            supports={oh for oh,a,ob,ox,oi in corrected if oh!=h and a==rows and ob==candidate}
            conflicts={oh for oh,a,ob,ox,oi in corrected if oh!=h and a==rows and ob is not None and ob!=candidate}
            if 0<candidate<len(rows) and len(supports)>=2 and not conflicts:b=candidate
        result.append((h,rows,b,x,ix))
    return result

def partial_sources328(parsed):
    partial=set()
    for h,a,b,x,ix in parsed:
        if b is not None or len(a)<6: continue
        groups={}
        for oh,other,ob,ox,oi in parsed:
            if oh!=h and len(other)>len(a) and other[:len(a)]==a:
                groups.setdefault(tuple(other),set()).add(oh)
        if any(len(v)>=2 for v in groups.values()): partial.add(x['url'])
    return partial

def reuse_same_concert328(sources,history,artist,date,catalogue,extended=False):
    """Reuse prior dated rows and attempted URLs for past concerts; explicit extra search revisits partials."""
    if date>=datetime.date.today()-datetime.timedelta(days=7): return 0
    entry=next((x for x in reversed(history) if key(x.get('artist',''))==key(artist) and x.get('date')==str(date)),None)
    if not entry:return 0
    previous={url_key(x['url']):x for x in entry.get('sources',[]) if x.get('url')}
    partial=partial_sources328(normalized_rows328(entry.get('sources',[]),artist,catalogue))
    count=0
    for item in sources:
        old=previous.get(url_key(item['url']))
        if not old or not old.get('songs') or not old.get('eligibleForOrderComparison') or old.get('dateScopeUnverified') or old.get('sourceOriginHost') or old['url'] in partial:continue
        # Keep source evidence as-is; new URLs are explored rather than refetching every complete old page.
        item.update(old);item['reusedSavedRows']=True;count+=1
    return count

def reuse_discovery329(sources,history,artist,date):
    if date>=datetime.date.today()-datetime.timedelta(days=7):return 0
    entry=next((x for x in reversed(history) if key(x.get('artist',''))==key(artist) and x.get('date')==str(date)),None)
    if not entry:return 0
    present={url_key(x['url']):x for x in sources}
    old=entry.get('sources',[])
    origins={url_key(x.get('discoveredFrom','')) for x in old if url_key(x.get('url','')) in present}
    count=0
    for x in old:
        k=url_key(x.get('url',''))
        if k in origins and k in present and x.get('discoveryOnly') and x.get('fetchStatus') in ('received sitemap','received HTML'):
            present[k]['reusedDiscoveryLinks']=True
            present[k]['fetchStatus']=x['fetchStatus'];present[k]['fetchDetail']='保存済みの発見リンクを再利用'
            count+=1
    return count

def sufficient_consensus(sources, artist='', catalogue=(), evidence=None):
    """Early stop only for full order and compatible boundaries; a typo needs catalogue + two original full lists."""
    groups={}; observed=set(); hosts=set(); parsed=[]
    def compact(t): return re.sub(r'\s+','',norm(t).strip())
    cat={compact(t) for t in catalogue}
    parsed=normalized_rows328(sources,artist,catalogue)
    partial=partial_sources328(parsed)
    parsed=[(h,rows,b,x,indices) for h,rows,b,x,indices in parsed if len(rows)>=6 and x['url'] not in partial]
    anchors=[(h,list(rows),b) for h,rows,b,_,_ in parsed if cat and all(t in cat for t in rows)]
    for host,rows,boundary,x,indices in parsed:
        unknown=[i for i,t in enumerate(rows) if t not in cat] if cat else []
        if len(unknown)==1:
            i=unknown[0];old=rows[i];choices=[t for t in cat if one_typing_edit(old,t)]
            if len(choices)==1 and choices[0] not in rows:
                target=choices[0]
                comparable=[(h,a,b) for h,a,b in anchors if h!=host and len(a)==len(rows) and all(t==rows[j] for j,t in enumerate(a) if j!=i)]
                supporting={h for h,a,b in comparable if a[i]==target and (b is None or boundary is None or b==boundary)}
                if len(supporting)>=2 and not any(a[i]!=target or (b is not None and boundary is not None and b!=boundary) for h,a,b in comparable):
                    rows[i]=target
                    if evidence is not None: evidence.append(dict(url=x['url'],index=i,fromTitle=x['songs'][indices[i]],toTitle=next(t for t in catalogue if compact(t)==target),supportHosts=sorted(supporting)))
        seq=tuple(rows);observed.add(seq);hosts.add(host)
        if boundary is not None: groups.setdefault((seq,boundary),set()).add(host)
    return len(observed)==1 and len(hosts)>=3 and len(groups)==1 and len(next(iter(groups.values())))>=2

def review_ready330(sources,artist='',catalogue=()):
    parsed=normalized_rows328(sources,artist,catalogue)
    partial=partial_sources328(parsed)
    cat={re.sub(r'\s+','',norm(t).strip()) for t in catalogue}
    hosts={}
    for h,a,b,x,ix in parsed:
        if x['url'] in partial or len(a)<6:continue
        hosts.setdefault(h,[]).append((tuple(a),b))
    groups={}
    for host,rows in hosts.items():
        seqs={a for a,b in rows}
        bounds={b for a,b in rows if b is not None}
        if len(seqs)!=1 or len(bounds)>1:continue
        a=next(iter(seqs));g=groups.setdefault(a,[set(),{}]);g[0].add(host)
        if bounds:g[1].setdefault(next(iter(bounds)),set()).add(host)
    rank=sorted(groups.items(),key=lambda p:len(p[1][0]),reverse=True)
    if not rank:return False
    seq,(votes,bounds)=rank[0]
    if cat and not all(t in cat for t in seq):return False
    if len(votes)<2 or (len(rank)>1 and len(votes)<=len(rank[1][1][0])):return False
    if len(bounds)!=1 or len(next(iter(bounds.values())))<2:return False
    # Genuine additional tracks supported by multiple sites cannot be ignored.
    from collections import Counter
    base=Counter(seq);extras={}
    for other,(hs,_) in rank[1:]:
        for song in Counter(other)-base:extras.setdefault(song,set()).update(hs)
    return all(song not in base and len(hs)<2 for song,hs in extras.items())

def direct_candidate330(source,names,date):
    method=source.get('discoveryMethod','')
    if method in ('verified-tour-hint','verified-link-hint','verified-multi-date-hint','dated-list-row','livevault-tour-date','annual-wiki'):return True
    if source.get('discoveryOnly'):return False
    text=norm(source.get('title','')+' '+u.urlsplit(source['url']).path)
    artist=any(key(n) in key(text) for n in names if key(n))
    exact=bool(re.search(rf'(?<!\d){date.year}\s*[年./_-]\s*0?{date.month}\s*[月./_-]\s*0?{date.day}(?!\d)',text))
    relevant=bool(re.search(r'セトリ|セットリスト|set[ -]?list|/events/|/concerts/',text))
    tour=str(date.year) in text and re.search('ツアー|tour|全公演|birthday|卒業',text) and not mismatched_date(text,date)
    return bool(artist and (exact or tour) and relevant and not excluded_source330(source))

def reuse_prior330(sources,history,artist,date,catalogue,names):
    """Keep every old candidate and its result; refetch only unresolved direct pages once per parser revision."""
    if date>=datetime.date.today()-datetime.timedelta(days=7):return 0,0,0
    entry=next((x for x in reversed(history) if key(x.get('artist','')) in {key(artist),*(key(n) for n in names)} and x.get('date')==str(date)),None)
    if not entry:return 0,0,0
    prior=entry.get('sources',[])
    partial=partial_sources328(normalized_rows328(prior,artist,catalogue))
    current={url_key(x['url']):x for x in sources}
    count=links=attempts=0
    for old in prior:
        k=url_key(old.get('url',''))
        if not k:continue
        item=current.get(k)
        if item is None:
            item=dict(old);sources.append(item);current[k]=item
        else:
            keep={k:item[k] for k in ('siteHistory','searchRelevance','discoveryMethod') if k in item}
            item.update(old);item.update(keep)
        for flag in ('reusedSavedRows','reusedDiscoveryLinks','reusedPriorAttempt','deferred330'):item.pop(flag,None)
        reason=excluded_source330(item)
        if reason:item['comparisonExclusion']=reason;item['eligibleForOrderComparison']=False
        status=old.get('fetchStatus')
        try:
            stamp=datetime.datetime.fromisoformat(old.get('priorAttemptAt330') or entry.get('searchedAt',''))
            stale=datetime.datetime.now(datetime.timezone.utc)-stamp>=datetime.timedelta(days=7)
        except (ValueError,TypeError):stale=False
        if status:item['priorAttemptAt330']=old.get('priorAttemptAt330') or entry.get('searchedAt')
        if old.get('songs'):
            # A partial extract remains useful even if the one-time refresh fails.
            item['reusedSavedRows']=True;count+=1
            if old.get('parserRevision330')!=336 and (old['url'] in partial or len(old['songs'])<6 or (not old.get('parseMethod') and not any('(EN)' in t for t in old['songs']))):
                item['refreshPartial330']=True;item.pop('reusedSavedRows',None)
                item['eligibleForOrderComparison']=False
                count-=1
        elif status:
            # Exact event, partial extraction or newly supported parser only; do not repeat 404s broadly.
            retry=(direct_candidate330(item,names,date) or 'Timeout' in status or (old.get('parserRevision330')!=335 and (item.get('discoveryMethod') in ('site-search','artist-archive') or (status=='received HTML' and not item.get('discoveryOnly') and item.get('searchRelevance',0)>=35)))) and status!='received sitemap' and (stale or (status not in ('HTTP 401','HTTP 403','HTTP 429','HTTP 503') and old.get('parserRevision330')!=335))
            if status=='received HTML' and old.get('parserRevision330')!=336 and direct_candidate330(item,names,date):retry=True
            if retry:
                for field in ('fetchStatus','retry333','fetchDetail','dateScopeUnverified','parseStatus','siteParserDiagnostic','fetchSeconds','rawHits333','engineHits'):
                    item.pop(field,None)
            else:
                item['reusedPriorAttempt']=True;attempts+=1
                if old.get('discoveryOnly') and status in ('received HTML','received sitemap'):
                    item['reusedDiscoveryLinks']=True;links+=1
        # Unattempted links retain the original evidence and order; no artificial search-count cap.
    return count,links,attempts

def meaningful_candidate330(source,names,date,known_hosts):
    if noise333(source['url']) or excluded_source330(source):return False
    host=u.urlsplit(source['url']).hostname.removeprefix('www.')
    if host in ('search.yahoo.co.jp','google.com','bing.com','duckduckgo.com','instagram.com','x.com','twitter.com','youtube.com'):return False
    if direct_candidate330(source,names,date):return True
    if source.get('discoveryMethod') in ('engine-query','web-search'):return True
    if host not in known_hosts:return False
    if source.get('discoveryMethod') in ('disputed-song-search','verified-tour-hint','artist-archive','year-tour-link','annual-wiki'):return True
    return source.get('searchRelevance',0)>=35 or source.get('discoveryMethod') in ('site-search','site-index','sitemap','robots-sitemap','learned-sitemap')

def conflict_terms329(sources,artist,catalogue):
    rows=normalized_rows328(sources,artist,catalogue)
    partial=partial_sources328(rows)
    cat={re.sub(r'\s+','',norm(t)):t for t in catalogue}
    groups={}
    for h,a,b,x,ix in rows:
        if x['url'] not in partial and len(a)>=6:groups.setdefault(len(a),[]).append((h,a))
    terms=set()
    for group in groups.values():
        for h,a in group:
            for oh,b in group:
                if h==oh:continue
                diff=[i for i,(x,y) in enumerate(zip(a,b)) if x!=y]
                if len(diff)==1:
                    i=diff[0];terms.update(t for t in (cat.get(a[i]),cat.get(b[i])) if t)
    for size,group in groups.items():
        for h,a in group:
            for oh,b in groups.get(size+1,[]):
                if h==oh:continue
                i=next((i for i in range(size) if a[i]!=b[i]),size)
                if a[i:]==b[i+1:] and b[i] in cat:terms.add(cat[b[i]])
    return sorted(terms)

def extract_setlist_fm329(body,artist,date,artist_evidence):
    """Exact concert title/date, explicit songLabel anchors inside song rows, bounded list."""
    import html
    title=re.search(r'<title[^>]*>(.*?)</title>',body,re.I|re.S)
    if not title:return []
    text=html.unescape(re.sub(r'<[^>]*>',' ',title[1]))
    # setlist.fm title uses English month names and shows one date.
    dates=re.findall(r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s*(\d{4})\b',text,re.I)
    if len(dates)!=1 or not artist_evidence(text):return []
    try:
        if datetime.datetime.strptime(' '.join(dates[0]),'%B %d %Y').date()!=date:return []
    except ValueError:return []
    class Songs(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True);self.row=None;self.anchor=False;self.tape=False;self.encore=False;self.songs=[]
        def handle_starttag(self,tag,attrs):
            cls=set((dict(attrs).get('class') or '').split())
            if tag=='li':
                self.row=[] if 'song' in cls else None
                self.tape=bool(cls&{'tape','recorded'})
                if 'encore' in cls:self.encore=True
            if self.row is not None and cls&{'tape','recorded'}:self.tape=True
            if self.row is not None and tag=='a' and 'songLabel' in cls:self.anchor=True
            if cls&{'encore','encoreLabel'}:self.encore=True
        def handle_data(self,data):
            if self.row is not None and self.anchor:self.row.append(data)
            elif self.row is None and data.strip().casefold()=='encore:':self.encore=True
        def handle_endtag(self,tag):
            if tag=='a':self.anchor=False
            if tag=='li' and self.row is not None:
                t=' '.join(''.join(self.row).split())
                if t and len(t)<=200:self.songs.append(('(EN)' if self.encore else '')+t+('(SE)' if self.tape else ''))
                self.row=None
    p=Songs();p.feed(body)
    return [p.songs] if len(p.songs)>=6 else []

def recent_404_urls(history, now=None):
    """Only repeated exact URL 404s with a recent recorded attempt. Never suppress a whole site."""
    now=now or datetime.datetime.now(datetime.timezone.utc)
    counts={}; last={}
    for entry in history:
        seen=set()
        try: stamp=datetime.datetime.fromisoformat(entry.get('searchedAt','').replace('Z','+00:00'))
        except (TypeError,ValueError): stamp=None
        for x in entry.get('sources',[]):
            k=url_key(x.get('url',''))
            if not k or k in seen or not x.get('fetchStatus'): continue
            seen.add(k)
            if x['fetchStatus']=='HTTP 404':
                counts[k]=counts.get(k,0)+1
                if stamp and stamp.tzinfo: last[k]=stamp
            elif x['fetchStatus'] in ('received HTML','received sitemap'):
                counts[k]=0;last.pop(k,None)
    return {k for k,n in counts.items() if n>=2 and k in last and datetime.timedelta(0)<=now-last[k]<datetime.timedelta(days=7)}

def remember_typos(history,artist,date,evidence):
    ledger=history.setdefault('confirmedTypoHistory',{})
    for item in evidence:
        k=json.dumps([artist,item['fromTitle'],item['toTitle']],ensure_ascii=False)
        previous=ledger.get(k,{})
        item['previouslyConfirmed']=bool(previous)
        ledger[k]=dict(artist=artist,fromTitle=item['fromTitle'],toTitle=item['toTitle'],
                       date=str(date),url=item['url'],supportHosts=item['supportHosts'],
                       confirmations=previous.get('confirmations',0)+1)
    return history

def safe_redirect(current,location,original,seen):
    if not location: raise ValueError('Redirect without Location')
    target=canonical(u.urljoin(current,location))
    if not target or u.urlsplit(target).hostname.removeprefix('www.')!=u.urlsplit(original).hostname.removeprefix('www.') or target in seen:
        raise ValueError('Redirect outside permitted host or loop')
    return target

class PublicAccess:
    def __init__(self, raw, deadline, clock=time.monotonic, sleep=time.sleep):
        self.raw, self.deadline, self.clock, self.sleep = raw, deadline, clock, sleep
        self.robots, self.robot_bodies, self.last, self.blocked = {}, {}, {}, set()
        self.requests = 0
        self.cache=OrderedDict();self.cache_hits=0
        self.guard=RLock();self.host_locks={};self.network_seconds=0
    def host_lock(self,url):
        site=u.urlsplit(url).hostname.removeprefix('www.')
        with self.guard: return self.host_locks.setdefault(site,RLock())
    def _request(self,url,limit,delay=1):
        host=u.urlsplit(url).hostname;site=host.removeprefix('www.')
        with self.host_lock(url):
            if site in self.blocked: raise ValueError('Site access blocked or rate limited')
            wait_time=max(0, self.last.get(site,-1e10)+delay-self.clock())
            if self.clock()+wait_time+13 >= self.deadline: raise TimeoutError('Job time budget exhausted')
            if wait_time: self.sleep(wait_time)
            self.last[site]=self.clock()
            with self.guard:self.requests+=1
            t=self.clock()
            try: return self.raw(url,limit)
            except urllib.error.HTTPError as e:
                if e.code in (401,403,429,503): self.blocked.add(site)
                raise
            finally:
                with self.guard:self.network_seconds+=max(0,self.clock()-t)
    def policy(self,host):
        url='https://'+host+'/robots.txt'
        with self.host_lock(url):
            if host in self.robots:return self.robots[host]
            if host.removeprefix('www.') in self.blocked:raise ValueError('規約確認不能またはアクセス制限（今回の追加通信停止）')
            target=url;seen={url}
            for _ in range(4):
                try: body,kind=self._request(target,512000);break
                except urllib.error.HTTPError as e:
                    if e.code==404:body,kind='User-agent: *\nDisallow:', 'text/plain';break
                    if e.code not in (301,302,303,307,308):raise
                    target=safe_redirect(target,e.headers.get('Location',''),url,seen)
                    if u.urlsplit(target).path!='/robots.txt':raise ValueError('robots redirect not a robots URL')
                    seen.add(target)
            else:raise ValueError('robots redirect limit')
            if kind=='text/html':
                self.blocked.add(host.removeprefix('www.'))
                raise ValueError('robots.txt がHTML応答（規約確認不能・今回の追加通信停止）')
            robot=urllib.robotparser.RobotFileParser();robot.parse(body.splitlines())
            self.robot_bodies[host]=(body,kind);self.robots[host]=robot
            return robot
    def read(self,url,limit):
        if not canonical(url):raise ValueError('Unsupported URL')
        with self.host_lock(url):
            p=u.urlsplit(url);rule=self.policy(p.hostname)
            if p.path=='/robots.txt':return self.robot_bodies[p.hostname]
            if not rule.can_fetch(AGENT,url):raise ValueError('robots denied')
            delay=max(1,rule.crawl_delay(AGENT) or 0);rate=rule.request_rate(AGENT)
            if rate:delay=max(delay,rate.seconds/max(1,rate.requests))
            cache_key=canonical(url)
            with self.guard:
                if cache_key in self.cache:
                    body,kind=self.cache[cache_key]
                    if len(body.encode('utf-8'))<=limit:
                        self.cache_hits+=1;self.cache.move_to_end(cache_key);return body,kind
            result=self._request(url,limit,delay)
            with self.guard:
                self.cache[cache_key]=result
                if len(self.cache)>24:self.cache.popitem(last=False)
            return result

def fetch_source329(access,source):
    start=time.monotonic();original=source['url'];target=original;seen={target}
    try:
        for hop in range(4):
            try:
                # Larger XML indexes are still bounded; no unlimited HTML download.
                limit=6000000 if source.get('discoveryOnly') and re.search(r'sitemap|\.xml',u.urlsplit(target).path,re.I) else 2000000
                try:body,kind=access.read(target,limit)
                except (TimeoutError,urllib.error.URLError) as err:
                    if not isinstance(getattr(err,'reason',err),TimeoutError) or source.get('searchRelevance',0)<80 or source.get('retry333'):raise
                    source['retry333']=True
                    body,kind=access.read(target,limit)
                return target,body,kind,None,round(time.monotonic()-start,3)
            except urllib.error.HTTPError as e:
                if e.code not in (301,302,303,307,308) or hop==3:raise
                target=safe_redirect(target,e.headers.get('Location',''),original,seen);seen.add(target)
        raise ValueError('Redirect limit')
    except Exception as e:return target,None,None,e,round(time.monotonic()-start,3)

class ParallelFetch329:
    """At most one in-flight page per host, bounded global concurrency, as-completed parsing."""
    def __init__(self,access,workers=6):
        self.access=access;self.pool=ThreadPoolExecutor(max_workers=workers);self.workers=workers;self.pending={}
    def active_hosts(self):return {u.urlsplit(s['url']).hostname.removeprefix('www.') for s in self.pending.values()}
    def submit(self,source):
        host=u.urlsplit(source['url']).hostname.removeprefix('www.')
        if len(self.pending)>=self.workers or host in self.active_hosts():raise ValueError('Concurrent host/worker limit')
        self.pending[self.pool.submit(fetch_source329,self.access,source)]=source
    def next(self):
        done,_=wait(self.pending,return_when=FIRST_COMPLETED)
        f=next(iter(done));return self.pending.pop(f),f.result()
    def close(self):self.pool.shutdown(wait=True,cancel_futures=True)

def failure_kind329(exc):
    if isinstance(exc,urllib.error.HTTPError):
        if exc.code in (401,403,429,503):return 'アクセス拒否・混雑（サイトへの追加通信停止）'
        if exc.code in (404,410):return 'URLなし（サイト全体は除外しない）'
        if exc.code in (301,302,303,307,308):return '転送未解決'
        if exc.code>=500:return '一時的なサーバー障害'
    return '一時エラー' if isinstance(exc,(TimeoutError,urllib.error.URLError)) else str(exc)[:200]

class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links=[]; self.current=None
    def handle_starttag(self,tag,attrs):
        if tag=='a': self.current=[dict(attrs).get('href',''),[]]
    def handle_data(self,data):
        if self.current: self.current[1].append(data)
    def handle_endtag(self,tag):
        if tag=='a' and self.current:
            self.links.append((self.current[0],' '.join(self.current[1])))
            self.current=None

def discover_links(body,kind,base,names,date,discovery_page=False):
    """Follow relevant links, not arbitrary web crawls. XML sitemap children are discovery-only."""
    entries=[]
    parent=' '.join(re.findall(r'<title[^>]*>(.*?)</title>',body,re.I|re.S)) if kind=='text/html' else ''
    if 'xml' in kind or body.lstrip().startswith(('<?xml','<urlset','<sitemapindex','<rss')):
        try: root=ET.fromstring(body)
        except ET.ParseError: return []
        for el in root.iter():
            tag=el.tag.split('}')[-1]
            if tag=='loc' and el.text:
                entries.append((el.text,'',root.tag.split('}')[-1]=='sitemapindex'))
            if tag=='item':
                children={x.tag.split('}')[-1]:x.text or '' for x in el}
                if children.get('link'): entries.append((children['link'],children.get('title','')+' '+children.get('description',''),False))
    elif kind=='text/html':
        parser=Links(); parser.feed(body)
        entries=[(href,label,False) for href,label in parser.links]
    out={}
    for href,label,xml_index in entries:
        url=canonical(u.urljoin(base,href))
        if not url or noise333(url) or url_key(url)==url_key(base): continue
        p=u.urlsplit(url)
        labelnorm=norm(label+' '+p.path)
        artist=any(key(n) and key(n) in key(labelnorm) for n in names)
        year=str(date.year) in labelnorm
        exact=bool(re.search(rf'{date.year}[年./_-]?0?{date.month}[月./_-]?0?{date.day}(?!\d)',labelnorm))
        date_label=bool(re.search(rf'(?<!\d)0?{date.month}[月./-]0?{date.day}(?!\d)',labelnorm))
        relevant=bool(re.search(r'セトリ|セットリスト|set[ -]?list|ライブ|live|concert|tour',labelnorm))
        strong=bool(re.search(r'セトリ|セットリスト|set[ -]?list|ライブレポ',labelnorm))
        scoped=any(key(n)==key(p.hostname.split('.')[0]) for n in names if key(n))
        if scoped and strong and year:artist=True
        if p.hostname==u.urlsplit(base).hostname and exact and re.search(r'/(?:live/)?\d+/?$',p.path) and any(key(n) in key(parent) for n in names if key(n)) and not re.search('フェス|出演者|対バン',parent):
            artist=relevant=True
            label=parent[:80]+' '+label
        if not xml_index and not exact and not (strong or (relevant and (year or date_label))):continue
        if not xml_index and not year and not date_label and not strong:continue
        # Avoid login, search pagination unrelated to the target, and navigation links.
        same=p.hostname==u.urlsplit(base).hostname
        sitemap=xml_index and same and bool(re.search(r'sitemap|\.xml',p.path,re.I))
        if sitemap:
            if mismatched_date(p.path,date,True): continue
            if re.search(r'(?:image|video|tax-category|misc|tag)-sitemap|sitemap-(?:misc|tax)',p.path,re.I): continue
        elif not ((artist and (year or relevant or exact)) or (same and exact and (relevant or discovery_page)) or (same and date_label and relevant)):
            continue
        if not sitemap and mismatched_date(labelnorm,date): continue
        if excluded_source330({'title':label}):continue
        if not sitemap and not artist and not (same and exact and relevant):continue
        if not artist and exact and relevant and re.search(r'年.*月.*日.+(?:セットリスト|セトリ)',label):continue
        if not same and not (artist and exact and relevant): continue
        if re.search(r'/wp-admin|/wp-login|/login|/logout|/register|/biography|/profile|/discography|/privacy|/contact',p.path,re.I): continue
        if not sitemap and not relevant and not exact and not year: continue
        if not sitemap and re.search(r'/(?:tag|author|category|page)/',p.path,re.I) and not (exact or year): continue
        score=65*exact+25*artist+15*year+5*relevant+2*date_label+(35 if sitemap and re.search(rf'{date.year}[-_/]0?{date.month}(?!\d)',p.path) else 0)
        if artist and year and strong and re.search('ツアー|tour|全公演|birthday|卒業',labelnorm) and not sitemap:score+=75
        out[url_key(url)]=dict(url=url,title=label[:150],searchRelevance=score,discoveryOnly=sitemap,discoveryMethod='sitemap' if sitemap else 'related-link',discoveredFrom=base)
    return sorted(out.values(),key=lambda x:-x['searchRelevance'])

def seeds(names,date,history):
    artist=names[0]
    current=[]; seen={}
    def add(url,title='',rank=0,only=False,method='site-search'):
        url=canonical(url)
        if not url or url_key(url) in seen: return
        item=dict(url=url,title=title,searchRelevance=rank,discoveryOnly=only,discoveryMethod=method)
        seen[url_key(url)]=item; current.append(item)
    artist_keys={key(n) for n in names}
    if 'bumpofchicken' in artist_keys: artist_keys.add('bump')
    if '乃木坂46' in artist_keys: artist_keys.add('乃木坂')
    matching=[x for x in history if key(x.get('artist','')) in artist_keys]
    matching.sort(key=lambda x:x.get('date')!=str(date))
    hosts={}; stats={}; learned=set(); paths=set()
    def route(url):
        p=u.urlsplit(url)
        return (p.hostname.removeprefix('www.'),re.sub(r'\d+','#',p.path),tuple(sorted(u.parse_qs(p.query))))
    for entry in matching:
        counted=set()
        exact=entry.get('date')==str(date)
        for old in entry.get('successfulUrls',[])+entry.get('sources',[]):
            url=canonical(old.get('url',''))
            if not url: continue
            p=u.urlsplit(url)
            if (old.get('successfulUrl') or (old.get('songs') and old.get('eligibleForOrderComparison') and not excluded_source330(old))) and p.hostname not in hosts: hosts[p.hostname]=None
            h=p.hostname.removeprefix('www.')
            if old.get('eligibleForOrderComparison') and old.get('songs') and not old.get('dateScopeUnverified') and not excluded_source330(old):
                paths.add(route(url))
                origin=canonical(old.get('discoveredFrom') or '')
                if origin and u.urlsplit(origin).hostname==p.hostname:
                    term=u.parse_qs(u.urlsplit(origin).query).get('s',[''])[0]
                    if term:learned.add((h,re.sub(r'\d+','#',norm(term))))
            stat=stats.setdefault(h,{'success':0,'attempted':0,'seconds':0,'timed':0})
            if url_key(url) not in counted and (old.get('fetchStatus') or old.get('successfulUrl')):
                counted.add(url_key(url));stat['attempted']+=1
                if isinstance(old.get('fetchSeconds'),(int,float)):stat['seconds']+=old['fetchSeconds'];stat['timed']+=1
                if old.get('successfulUrl') or old.get('qualityStatus')=='candidate: completeness unverified':stat['success']+=1
            if exact and not old.get('dateScopeUnverified') and not mismatched_date(old.get('title','')+' '+p.path,date,old.get('discoveryOnly',False)):
                # Revalidate useful sources; prioritize never-visited candidates over previous misses.
                successful=old.get('successfulUrl') or old.get('qualityStatus')=='candidate: completeness unverified'
                if successful or not old.get('fetchStatus'):
                    add(url,old.get('title',''),100 if successful else min(95, max(5,old.get('searchRelevance',20))+12),old.get('discoveryOnly',False),'previous-url')
            elif old.get('discoveryOnly') and old.get('fetchStatus')=='received sitemap' and not mismatched_date(p.path,date,True):
                add(url,old.get('title',''),35 if str(date.year) in p.path else 15,True,'learned-sitemap')
            elif old.get('successfulUrl') and not mismatched_date(p.path,date) and (str(date.year) in norm(old.get('title','')+' '+p.path) or re.search(r'setlist|セットリスト',norm(p.path))):
                add(url,old.get('title',''),50 if str(date.year) in norm(old.get('title','')+' '+p.path) else 24,False,'artist-archive')
    defaults=['www.livefans.jp','setoli.monster','dailysetlist.net','livevault.jp','motoryokoblog.com','idoldays.jp','www.setlist.fm']
    wp=['dailysetlist.net','motoryokoblog.com','www.yawarakai.com']
    wp.append('makeitmetal.jp')
    defaults+=wp
    slug=next((re.sub(r'[^a-z0-9]+','-',n.lower()).strip('-') for n in names if re.fullmatch(r'[A-Za-z0-9 ]+',n)),None)
    if slug:
        add(f'https://makeitmetal.jp/live/{slug}-setlist-{date:%Y%m%d}/',f'{artist} {date} セトリ',120,False,'artist-archive')
    if '乃木坂' in artist_keys:
        add('https://nogizaka46.u-ff.com/setlist/',artist,105,True,'artist-archive')
    if '乃木坂' in artist_keys:wp+=['nogizaka46.u-ff.com','meaning-of-goodbye.com','n46hako.com']
    for q,rank in ([] if artist in ('乃木坂46','BUMP OF CHICKEN') else [(artist+' '+str(date)+' セトリ',48)]):
        add('https://api.mwmbl.org/api/v2/search/?'+u.urlencode({'q':q}),q,rank,True,'engine-query')
    if artist=='BUMP OF CHICKEN':
        defaults+=['www.yawarakai.com','lsecret-gardenl.com','fuk-iju.com','lignea.co.jp','seesaawiki.jp']
        wp+=['www.yawarakai.com','lsecret-gardenl.com','fuk-iju.com','lignea.co.jp']
        for url in ['https://fuk-iju.com/music/bumpofchicken-setlist/','https://lsecret-gardenl.com/'+str(date.year)+'-setlist/','https://motoryokoblog.com/db/bumpofchicken/','https://lignea.co.jp/bumpofchicken-setlist/','https://seesaawiki.jp/bump-lyrics/d/LIVE%20'+str(date.year)]:
            add(url,artist,45,False,'artist-archive')
    elif artist=='乃木坂46':
        defaults+=['n46hako.com','meaning-of-goodbye.com','nogizaka46.u-ff.com','48pedia.org']
        wp+=['n46hako.com','meaning-of-goodbye.com','nogizaka46.u-ff.com']
    livefans={'乃木坂46':6567,'BUMP OF CHICKEN':202}.get(artist)
    if livefans:add(f'https://www.livefans.jp/search/artist/{livefans}?year={date.year}',artist,112,True,'artist-archive')
    for host in defaults: hosts.setdefault(host,None)
    query=f'{artist} {date.year}年{date.month}月{date.day}日 セトリ'
    same=next((x for x in matching if x.get('date')==str(date)),None)
    terms=conflict_terms329(same.get('sources',[]),artist,catalogue_titles(artist)) if same else []
    for host in hosts:
        if host in wp:
            for term,rank in [(artist+' '+str(date.year),82),(artist,65),(f'{date.year}年{date.month}月{date.day}日',74)]:
                add('https://'+host+'/?'+u.urlencode({'s':term}),term,rank,True,'site-search')
            for term in terms:
                focus=query+' '+term
                add('https://'+host+'/?'+u.urlencode({'s':focus}),focus,65,True,'disputed-song-search')
            add('https://'+host+'/?'+u.urlencode({'s':query}),query,38,True)
            add('https://'+host+'/?'+u.urlencode({'s':f'{artist} {date.year} セトリ'}),artist,30,True)
        add('https://'+host+'/sitemap.xml',artist,12,True,'sitemap')
        add('https://'+host+'/',artist,10,True,'site-index')
    # No scraping of general search engines or alternate proxy to bypass a block.
    for item in current:
        h=u.urlsplit(item['url']).hostname.removeprefix('www.')
        stat=stats.get(h,{'success':0,'attempted':0})
        item['siteHistory']=stat
        if not item.get('discoveryOnly') and route(item['url']) in paths:
            item['learnedPath333']=True;item['searchRelevance']+=10
        term=u.parse_qs(u.urlsplit(item['url']).query).get('s',[''])[0]
        if term and (h,re.sub(r'\d+','#',norm(term))) in learned:
            item['learnedQuery332']=True
            item['searchRelevance']+=15
        if item.get('discoveryOnly') and stat['attempted']>=10 and not stat['success']:
            item['searchRelevance']-=18
        if item['searchRelevance']<100:
            item['searchRelevance']+=min(24,stat['success']*6)+(8 if stat['success'] and stat['success']==stat['attempted'] else 0)-min(12,max(0,stat['attempted']-stat['success'])*2)
    return current

def tour_se332(history,artist,date,official):
    name=(official or {}).get('liveName')
    if not name:return []
    seen={}
    for event in history:
        if event.get('artist')!=artist or not event.get('date','') or event['date']>=str(date) or (event.get('officialPerformance') or {}).get('liveName')!=name:continue
        for x in event.get('sources',[]):
            if not x.get('eligibleForOrderComparison') or x.get('dateScopeUnverified') or x.get('sourceOriginHost') or excluded_source330(x):continue
            for song in x.get('songs',[]):
                m=re.fullmatch(r'(.+?)\s*\(s\.?e\.?\)',norm(song))
                if m:seen.setdefault(re.sub(r'\s+','',m[1]),set()).add(event['date'])
    return [dict(title=t,dates=sorted(ds),artist=artist,tour=name) for t,ds in seen.items() if len(ds)>=2]

def resume332(history,artist,date):
    rows=list(history.get('searches',[]))
    matching=lambda x:x.get('artist')==artist and x.get('date')==str(date)
    last=next(filter(matching,reversed(rows)),{})
    for entry in history.get('progress331',[]):
        if matching(entry) and entry.get('searchedAt','')>last.get('searchedAt','') and entry.get('sources'):
            rows.append(entry);last=entry
    return rows

class Evidence332(list):
    tourSE=()

def engine_links332(body,names,date,origin):
    data=json.loads(body)
    if not isinstance(data,dict):return []
    found={}
    for r in data.get('results',[]):
        if not isinstance(r,dict):continue
        url=canonical(r.get('url',''))
        if not url or noise333(url):continue
        label=' '.join(str(r.get(k,'')) for k in ('title','extract','description','content'))
        text=norm(label+' '+u.urlsplit(url).path)
        if not any(key(n) and key(n) in key(text) for n in names) or mismatched_date(text,date):continue
        if not re.search(r'セトリ|セットリスト|set[ -]?list|ライブレポ',text) or excluded_source330({'title':label}):continue
        found[url_key(url)]=dict(url=url,title=label[:150],searchRelevance=110 if str(date.year) in text else 55,discoveryMethod='web-search',discoveredFrom=origin)
    return list(found.values())

def article332(body,date,artist_match):
    import html
    # Exact performance heading and a single contiguous numbered list.
    headline=' '.join(re.findall(r'<(?:title|h1)\b[^>]*>(.*?)</(?:title|h1)>',body,re.I|re.S))
    headline=unicodedata.normalize('NFKC',html.unescape(re.sub('<[^>]+>','',headline)))
    if not artist_match(headline) or not re.search('セトリ|セットリスト|set ?list',headline,re.I):return []
    dates=set(re.findall(r'(?<!\d)(\d{4})[年./-](\d{1,2})[月./-](\d{1,2})(?!\d)',headline))
    if {tuple(map(int,d)) for d in dates}!={(date.year,date.month,date.day)}:return []
    body=re.sub(r'<(script|style|nav|aside|footer)\b[^>]*>.*?</\1>','',body,flags=re.I|re.S)
    sections=list(re.finditer(r'<h[2-5]\b[^>]*>\s*(?:セットリスト|セトリ|set ?list)\s*</h[2-5]>',body,re.I))
    if len(sections)>1:return []
    if sections:
        body=re.split(r'<h[2-5]\b[^>]*>\s*(?:アーティスト検索|カレンダー|関連記事)|サブコンテンツ|サイドバー',body[sections[0].end():],flags=re.I)[0]
    articles=re.findall(r'<article\b[^>]*>(.*?)</article>',body,re.I|re.S)
    if len(articles)==1:body=articles[0]
    body=re.split(r'<h[2-5]\b[^>]*>\s*(?:関連記事|おすすめ記事|Related Posts)',body,flags=re.I)[0]
    body=re.sub(r'</td>',' ',body,flags=re.I)
    body=re.sub(r'</?(?:br|p|li|div|h[1-6]|tr)\b[^>]*>','\n',body,flags=re.I)
    lines=unicodedata.normalize('NFKC',html.unescape(re.sub('<[^>]+>','',body))).splitlines()
    songs=[];encore=False;en=0
    for line in lines:
        line=line.strip()
        if not line:continue
        if re.fullmatch(r'[【\s-]*(?:ダブル|W)?(?:アンコール|encore|en)[\d】\s-]*',line,re.I):
            encore=bool(songs);continue
        m=re.fullmatch(r'(EN|M)?[. ]?(\d{1,3})[.、)\s:-]+(.{1,160})',line,re.I)
        if not m:
            if songs and re.search(r'\d{4}[年./-]|昼公演|夜公演',line):return []
            continue
        if (m[1] or '').lower()=='en':encore=True
        if int(m[2])!=len(songs)+1 and not (encore and int(m[2])==en+1):return []
        if encore:en+=1
        songs.append(('(EN)' if encore else '')+m[3].strip())
    return [songs] if len(songs)>=6 else []

def music_event333(body,date,names):
    # JSON-LD workPerformed alone does not establish order. Require a single
    # dated performer, published main/encore totals and corroborating markup.
    import html
    events=[]
    for raw in re.findall(r'<script\b[^>]*application/ld\+json[^>]*>(.*?)</script>',body,re.I|re.S):
        try:doc=json.loads(raw)
        except (ValueError,RecursionError):continue
        for event in doc if isinstance(doc,list) else [doc]:
            if isinstance(event,dict) and event.get('@type')=='MusicEvent':events.append(event)
    if len(events)!=1:return []
    event=events[0]
    performer=event.get('performer')
    if not isinstance(performer,dict) or key(performer.get('name','')) not in {key(n) for n in names}:return []
    if not re.fullmatch(re.escape(str(date))+r'(?:T.*)?',str(event.get('startDate'))):return []
    works=event.get('workPerformed')
    if not isinstance(works,list):return []
    songs=[w['name'].strip() for w in works if isinstance(w,dict) and isinstance(w.get('name'),str) and 0<len(w['name'].strip())<=160]
    if len(songs)!=len(works) or len(songs)<6:return []
    limits=set(re.findall(r'本編\s*(\d+)曲\s*[+＋・]\s*アンコール\s*(\d+)曲',body))
    if len(limits)!=1:return []
    main,en=map(int,limits.pop())
    if main+en!=len(songs) or not main or not en:return []
    visible=re.sub(r'<(script|style|head)\b[^>]*>.*?</\1>','',body,flags=re.I|re.S)
    text=key(html.unescape(re.sub('<[^>]*>','',visible)))
    pos=0
    for i,t in enumerate(songs):
        if i==main:
            pos=text.find('アンコール',pos)
            if pos<0:return []
        title=key(t)
        if not title:return []
        pos=text.find(title,pos)
        if pos<0:return []
        pos+=len(title)
    return [songs[:main]+['(EN)'+t for t in songs[main:]]]


def schedule335(path,artist,date):
    import csv
    if artist!='乃木坂46' or not path.exists():return None
    with path.open(encoding='utf-8-sig') as stream:
        rows=[r for r in csv.DictReader(stream) if r.get('livedate')==str(date)]
    if not rows or len({(r['liveid'],r['stage'],r['starttime'],r['liveseries']) for r in rows})!=1:return None
    songs=[];phase=count=total=0
    try:
        for r in rows:
            n=int(r['kyokume'])
            if n//100==phase+1 and count and count==total:phase+=1;count=0
            if not count:total=int(r['kyokusu'])
            count+=1
            if not r['liveid'] or not r['title'].strip() or n!=phase*100+count or int(r['kyokusu'])!=total or count>total:return None
            songs.append(('(EN)' if phase else '')+r['title'].strip())
    except (ValueError,KeyError):return None
    if count==total and len(songs)>=6:
        return dict(url='https://yuta0626.github.io/live-log/data/sakamichi-nsetlist.csv',songs=songs,eligibleForOrderComparison=True,parseMethod='schedule-csv',qualityStatus='candidate: completeness unverified')

def defer335(item,names,date,hist,extended):
    if extended or item.get('refreshPartial330') or direct_candidate330(item,names,date):return False
    if item.get('discoveryMethod') in ('tour-query','disputed-song-search','year-tour-link','site-search','verified-tour-hint'):return False
    p=u.urlsplit(item['url'])
    if str(date.year) in p.path or item.get('learnedPath333') or item.get('searchRelevance',0)>=80:return False
    if p.path in ('','/') and item.get('discoveryMethod')=='site-index':return False
    return hist.get('attempted',0)>=15 and not hist.get('success') and (item.get('discoveryOnly') or item.get('searchRelevance',0)<50)

def year_links336(body,base,date,names):
    """Follow only matching artist-year pagination and exact-date event cards."""
    import html
    p=u.urlsplit(base)
    if p.hostname!='www.livefans.jp' or not re.fullmatch(r'/search/artist/\d+(?:/page:\d+)?',p.path):return
    title=' '.join(re.findall('<title[^>]*>(.*?)</title>',body,re.S|re.I))
    if not any(key(n) in key(title) for n in names):return
    dates=[]
    for href,label,y,m,d in re.findall(r'<h3[^>]*class="artistName"[^>]*>\s*<a href="(/events/\d+)"[^>]*>([^<]+)</a>\s*</h3>\s*<p class="date">\s*(\d{4})/(\d{1,2})/(\d{1,2})',body,re.I):
        try: day=datetime.date(int(y),int(m),int(d))
        except ValueError:continue
        dates.append(day)
        if day==date:
            yield dict(url=u.urljoin(base,href),title=html.unescape(label)+' '+str(date),searchRelevance=155,discoveredFrom=base,discoveryMethod='dated-list-row')
    if date in dates or (len(dates)>1 and dates==sorted(dates) and date<min(dates)):return
    for href in re.findall(r'<a href="([^"]+)"[^>]*rel="next"',body):
        url=canonical(u.urljoin(base,html.unescape(href)))
        if not url:continue
        t=u.urlsplit(url)
        if t.hostname==p.hostname and t.path.startswith(p.path.split('/page:')[0]+'/page:') and u.parse_qs(t.query).get('year')==[str(date.year)]:
            yield dict(url=url,title=title,discoveryOnly=True,searchRelevance=112,discoveryMethod='artist-archive',discoveredFrom=base)

def dated_list336(body,date,artist_evidence,catalogue):
    # Keep each li intact. Split an inline encore only if its complete tokenization is unique.
    import html
    def clean(s):return html.unescape(re.sub('<[^>]*>','',s)).strip()
    title=clean(' '.join(re.findall(r'<title[^>]*>(.*?)</title>',body,re.I|re.S)))
    if not artist_evidence(title) or re.search(r'フェス|対バン|予想|出演者|festival',title,re.I):return []
    result=[]
    for m in re.finditer(r'<p[^>]*>\s*<strong>([^<]{1,140})</strong>\s*</p>\s*<ol\b[^>]*>((?:(?!</ol>).)*)</ol>\s*<p[^>]*>\s*アンコール[：:]([^<]{1,280})</p>',body,re.I|re.S):
        if [tuple(map(int,x)) for x in re.findall(r'(\d{4})年(\d{1,2})月(\d{1,2})日',m[1])]!=[(date.year,date.month,date.day)] or re.search('予想|昼公演|夜公演|リハーサル',m[1]):continue
        songs=[clean(x) for x in re.findall(r'<li\b[^>]*>(.*?)</li>',m[2],re.S|re.I)]
        if len(songs)<6 or not all(0<len(x)<=160 for x in songs) or m[2].count('<li')!=len(songs):continue
        parts=re.sub(r'[（(]EN[）)]\s*$','',clean(m[3]),flags=re.I).split('、')
        cat={re.sub(r'\s','',norm(x)) for x in catalogue}
        paths={0:[[]]}
        for i in range(len(parts)):
            if i not in paths:continue
            for j in range(i+1,len(parts)+1):
                song='、'.join(parts[i:j]).strip()
                if re.sub(r'\s','',norm(song)) in cat:
                    paths[j]=(paths.get(j,[])+[x+['(EN)'+song] for x in paths[i]])[:2]
        if len(paths.get(len(parts),[]))!=1:return []
        result.append(songs+paths[len(parts)][0])
    return result if len(result)==1 else []

def check_archive336(body,date,reference):
    """Check the dated archive in memory; do not persist its song list or add a vote."""
    import html
    expected=f'https://nogi-db.com/ja/lives/{date}-1'
    if not reference or not re.search(r'<link\b[^>]*rel="canonical"[^>]*href="'+re.escape(expected)+r'"',body):return '公演URL未確認'
    if not re.search(r'<title>[^<]+乃木坂アーカイブ</title>',body):return '掲載元未確認'
    sizes=set(map(int,re.findall(r'セットリスト（全(\d+)曲）',body)))
    rows=list(re.finditer(r'<span\b[^>]*>\s*(\d{1,3})</span>\s*<span title="([^"]+)"[^>]*>',body))
    if not rows or sizes!={len(rows)} or any(int(m[1])!=i for i,m in enumerate(rows,1)):return '曲番号・総数未確認'
    boundary=next((i for i in range(1,len(rows)) if '>アンコール</span>' in body[rows[i-1].end():rows[i].start()]),None)
    titles=[html.unescape(m[2]) for m in rows]
    def plain(t):return re.sub(r'\s+','',norm(t)).replace('剝','剥')
    ref=reference['songs']
    match=[plain(t) for t in titles]==[plain(t.removeprefix('(EN)')) for t in ref]
    en=next((i for i,t in enumerate(ref) if t.startswith('(EN)')),None)
    return f'{len(rows)}曲・同期CSVと'+('全曲順一致' if match else '曲順または表記に差')+('・境界一致' if boundary is not None and boundary==en else '・境界要確認')+'（独立票外）'

def tour_links336(body,base,tour,names,date):
    if not tour or not any(key(name) in key(tour) for name in names):return
    title=key(re.sub(r'20\d\d|tour|live|ツアー|ライブ','',norm(tour)))
    for name in names:title=title.replace(key(name),'')
    if len(title)<4:return
    p=Links();p.feed(body)
    for href,label in p.links:
        url=canonical(u.urljoin(base,href))
        if not url or noise333(url) or u.urlsplit(url).hostname!=u.urlsplit(base).hostname or url_key(url)==url_key(base):continue
        if title not in key(label) or not re.search('セトリ|セットリスト|set.?list',label,re.I):continue
        if mismatched_date(label,date) or excluded_source330({'title':label}):continue
        yield dict(url=url,title=label[:160],searchRelevance=132,discoveryMethod='verified-tour-hint',discoveredFrom=base)
