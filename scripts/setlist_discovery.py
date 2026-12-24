"""Quota-free discovery of public setlist pages, not a search API proxy."""
import re
import time
import urllib.parse as u
import urllib.robotparser
import urllib.error
from html.parser import HTMLParser
import xml.etree.ElementTree as ET
import unicodedata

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
        query = u.urlencode([(k,v) for k,v in u.parse_qsl(p.query,keep_blank_values=True) if not k.startswith('utm_') and k not in ('fbclid','gclid')])
        return u.urlunsplit(('https',p.hostname,p.path or '/',query,''))
    except ValueError:
        return None

class PublicAccess:
    def __init__(self, raw, deadline, clock=time.monotonic, sleep=time.sleep):
        self.raw, self.deadline, self.clock, self.sleep = raw, deadline, clock, sleep
        self.robots, self.robot_bodies, self.last, self.blocked = {}, {}, {}, set()
        self.requests = 0
    def _request(self,url,limit,delay=1):
        host=u.urlsplit(url).hostname
        site=host.removeprefix('www.')
        if site in self.blocked: raise ValueError('Site access blocked or rate limited')
        wait=max(0, self.last.get(site,-1e10)+delay-self.clock())
        if self.clock()+wait+13 >= self.deadline: raise TimeoutError('Job time budget exhausted')
        if wait: self.sleep(wait)
        self.last[site]=self.clock()
        self.requests+=1
        try: return self.raw(url,limit)
        except urllib.error.HTTPError as e:
            if e.code in (401,403,429,503): self.blocked.add(site)
            raise
    def policy(self,host):
        if host not in self.robots:
            url='https://'+host+'/robots.txt'
            try: body,kind=self._request(url,512000)
            except urllib.error.HTTPError as e:
                if e.code!=404: raise
                body,kind='User-agent: *\nDisallow:', 'text/plain'
            if kind=='text/html': raise ValueError('Invalid robots response')
            robot=urllib.robotparser.RobotFileParser()
            robot.parse(body.splitlines())
            self.robot_bodies[host]=(body,kind)
            self.robots[host]=robot
        return self.robots[host]
    def read(self,url,limit):
        if not canonical(url): raise ValueError('Unsupported URL')
        p=u.urlsplit(url)
        rule=self.policy(p.hostname)
        if p.path=='/robots.txt': return self.robot_bodies[p.hostname]
        if not rule.can_fetch(AGENT,url): raise ValueError('robots denied')
        delay=max(1,rule.crawl_delay(AGENT) or 0)
        rate=rule.request_rate(AGENT)
        if rate: delay=max(delay,rate.seconds/max(1,rate.requests))
        return self._request(url,limit,delay)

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
        if not url or url==canonical(base): continue
        p=u.urlsplit(url)
        labelnorm=norm(label+' '+p.path)
        artist=any(key(n) and key(n) in key(labelnorm) for n in names)
        year=str(date.year) in labelnorm
        exact=bool(re.search(rf'{date.year}[年./_-]?0?{date.month}[月./_-]?0?{date.day}(?!\d)',labelnorm))
        date_label=bool(re.search(rf'(?<!\d)0?{date.month}[月./-]0?{date.day}(?!\d)',labelnorm))
        relevant=bool(re.search(r'セトリ|セットリスト|set[ -]?list|ライブ|live|concert|tour',labelnorm))
        # Avoid login, search pagination unrelated to the target, and navigation links.
        same=p.hostname==u.urlsplit(base).hostname
        sitemap=xml_index and same and bool(re.search(r'sitemap|\.xml',p.path,re.I))
        if sitemap:
            if re.search(r'(?:19|20)\d{2}',p.path) and not year: continue
        elif not ((artist and (year or relevant or exact)) or (same and exact and (relevant or discovery_page)) or (same and date_label and relevant)):
            continue
        if re.search(r'/wp-admin|/wp-login|/login|/logout|/register',p.path,re.I): continue
        score=50*exact+25*artist+10*year+5*relevant+2*date_label
        out[url]=dict(url=url,title=label[:150],searchRelevance=score,discoveryOnly=sitemap,discoveryMethod='sitemap' if sitemap else 'related-link',discoveredFrom=base)
    return sorted(out.values(),key=lambda x:-x['searchRelevance'])

def seeds(names,date,history):
    artist=names[0]
    current=[]; seen={}
    def add(url,title='',rank=0,only=False,method='site-search'):
        url=canonical(url)
        if not url or url in seen: return
        item=dict(url=url,title=title,searchRelevance=rank,discoveryOnly=only,discoveryMethod=method)
        seen[url]=item; current.append(item)
    matching=[x for x in history if key(x.get('artist','')) in {key(n) for n in names}]
    matching.sort(key=lambda x:x.get('date')!=str(date))
    hosts={}
    for entry in matching:
        exact=entry.get('date')==str(date)
        for old in entry.get('successfulUrls',[])+entry.get('sources',[]):
            url=canonical(old.get('url',''))
            if not url: continue
            p=u.urlsplit(url)
            if p.hostname not in hosts: hosts[p.hostname]=None
            if exact and not old.get('dateScopeUnverified'):
                add(url,old.get('title',''),100 if old.get('successfulUrl') else (65 if not old.get('fetchStatus') else 35),old.get('discoveryOnly',False),'previous-url')
            elif old.get('successfulUrl') and (str(date.year) in norm(old.get('title','')+' '+p.path) or re.search(r'setlist|セットリスト',norm(p.path))):
                add(url,old.get('title',''),24,False,'artist-archive')
    defaults=['www.livefans.jp','setoli.monster','dailysetlist.net','livevault.jp','motoryokoblog.com','idoldays.jp']
    wp=['dailysetlist.net','motoryokoblog.com']
    if artist=='BUMP OF CHICKEN':
        defaults+=['www.yawarakai.com','lsecret-gardenl.com','fuk-iju.com','lignea.co.jp','seesaawiki.jp']
        wp+=['www.yawarakai.com','lsecret-gardenl.com','fuk-iju.com','lignea.co.jp']
        for url in ['https://fuk-iju.com/music/bumpofchicken-setlist/','https://lsecret-gardenl.com/'+str(date.year)+'-setlist/','https://motoryokoblog.com/db/bumpofchicken/','https://lignea.co.jp/bumpofchicken-setlist/','https://seesaawiki.jp/bump-lyrics/d/LIVE%20'+str(date.year)]:
            add(url,artist,45,False,'artist-archive')
    elif artist=='乃木坂46':
        defaults+=['n46hako.com','meaning-of-goodbye.com','nogizaka46.u-ff.com','48pedia.org']
        wp+=['n46hako.com','meaning-of-goodbye.com','nogizaka46.u-ff.com']
    for host in defaults: hosts.setdefault(host,None)
    query=f'{artist} {date.year}年{date.month}月{date.day}日 セトリ'
    for host in hosts:
        if host in wp:
            add('https://'+host+'/?'+u.urlencode({'s':query}),query,38,True)
            add('https://'+host+'/?'+u.urlencode({'s':f'{artist} {date.year} セトリ'}),artist,30,True)
        add('https://'+host+'/sitemap.xml',artist,12,True,'sitemap')
        add('https://'+host+'/',artist,10,True,'site-index')
    # No scraping of general search engines or alternate proxy to bypass a block.
    return current
