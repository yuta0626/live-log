"""Generate compact replay data and date-specific discovery hints from public data."""
import csv,datetime,json,os,re,subprocess,time
from pathlib import Path
from setlist_discovery import canonical,noise333,excluded_source330
DB='data/setlist-search-candidates.json'
INDEX='data/live-index334.json'
CSV='data/sakamichi-nsetlist.csv'
def schedule(text):
    rows={}
    for r in csv.DictReader(text.lstrip('\ufeff').splitlines()):
        key=r.get('livedate','')
        if not re.fullmatch(r'\d{4}-\d\d-\d\d',key):continue
        rows.setdefault(key,{})[r['liveid']]=[r['starttime'],r['liveseries'],r['stage'],r['region']]
    return {d:list(v.values()) for d,v in rows.items()}

def build(data,table):
    compact=[]
    paths={}
    for r in data['searches']:
        artist=r['artist']
        row={k:r[k] for k in ('artist','date','searchedAt','requestId','officialPerformance','officialStatus','fallbackPerformance','typoCorrections','tourSE332','discoveryStats') if k in r}
        row['sources']=[]
        for s in r.get('sources',[]):
            if s.get('songs'):
                row['sources'].append({k:s[k] for k in ('url','resolvedUrl','title','pageTitle','songs','parseMethod','siteParserDiagnostic','discoveryMethod','discoveredFrom','fetchDetail','reusedSavedRows','parserRevision330','doubleEncoreRawIndex334','sequenceGap335','sourceOriginHost','qualityStatus','eligibleForOrderComparison','dateScopeUnverified','comparisonExclusion','fetchStatus','orderStatus') if k in s})
            url=canonical(s.get('url',''))
            if not url or noise333(url) or s.get('discoveryOnly') or excluded_source330(s):continue
            label=s.get('pageTitle') or s.get('title') or ''
            if s.get('songs') and s.get('eligibleForOrderComparison') and not s.get('dateScopeUnverified') and not s.get('sourceOriginHost'):
                for day in s.get('articleDates336',[]):
                    if re.fullmatch(r'20\d\d-\d\d-\d\d',day):
                        paths.setdefault(artist+'|'+day,{})[url]=label[:140]
            if not re.search(r'セトリ|セットリスト|set.?list',label+' '+url,re.I):continue
            dates=set(re.findall(r'(?<!\d)(20\d\d)[年./_-]?(0?[1-9]|1[012])[月./_-]?(0?[1-9]|[12]\d|3[01])(?!\d)',label+' '+url))
            if len(dates)==1:
                try:d=datetime.date(*map(int,dates.pop())).isoformat()
                except ValueError:continue
                paths.setdefault(artist+'|'+d,{})[url]=label[:140]
        keep={x['url'] for x in row['sources']}
        row['pairwiseAlignment']=[dict(urls=p['urls'],diagnosticAlignment={k:v for k,v in p['diagnosticAlignment'].items() if k in ('status','count','encoreBoundary')}) for p in r.get('pairwiseAlignment',[]) if p.get('diagnosticAlignment') and set(p.get('urls',[]))<=keep and p['diagnosticAlignment'].get('status')=='song-order-aligned']
        compact.append(row)
    return dict(version=334,searches=compact,schedule=schedule(table),paths=paths)

def hints(artist,date,index):
    items=[]
    for url,label in index.get('paths',{}).get(artist+'|'+str(date),{}).items():
        if canonical(url) and not noise333(url):
            items.append(dict(url=url,title=label,searchRelevance=116,discoveryMethod='verified-link-hint'))
    if artist in ('乃木坂','乃木坂46'):
        from urllib.parse import urlencode
        for clock,series,venue,region in index.get('schedule',{}).get(str(date),[]):
            tour=re.split('[［【〈]',series)[0].strip()
            if not tour:continue
            for host in ('motoryokoblog.com','nogizaka46.u-ff.com','makeitmetal.jp'):
                items.append(dict(url='https://'+host+'/?'+urlencode({'s':tour}),title=tour,discoveryOnly=True,searchRelevance=88,discoveryMethod='tour-query'))
    return items

def merge(data,event):
    match=lambda r:(r['artist'],r['date'])==(event['artist'],event['date'])
    if any(match(r) and (r.get('searchedAt') or '')>event['searchedAt'] for r in data['searches']):raise ValueError('Newer result exists')
    data['searches']=[r for r in data['searches'] if not match(r)]+[event]
    data['progress331']=[r for r in data.get('progress331',[]) if not match(r) or r.get('searchedAt','')>event['searchedAt']]
    if not data['progress331']:del data['progress331']
    from setlist_discovery import remember_typos
    remember_typos(data,event['artist'],event['date'],[dict(x) for x in event.get('typoCorrections',[])])
    return data

def git(*args):
    return subprocess.check_output(['git',*args],text=True,timeout=45).strip()

def publish(event=None):
    # Build on current main each time. Only the selected event can change.
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        for delay in (0,2,5):
            time.sleep(delay)
            git('fetch','--no-tags','origin','main')
            head=git('rev-parse','FETCH_HEAD')
            data=json.loads(git('show',head+':'+DB))
            if event:merge(data,event)
            index=build(data,git('show',head+':'+CSV))
            print('INDEX',len(index['searches']),len(index['schedule']),len(index['paths']),len(json.dumps(index,ensure_ascii=False).encode()))
            env=dict(os.environ,GIT_INDEX_FILE=tmp+'/idx')
            def staged(*args,body=None):
                return subprocess.check_output(['git',*args],env=env,input=body,text=True,timeout=45).strip()
            staged('read-tree',head)
            for path,obj in ([(DB,data)] if event else [])+[(INDEX,index)]:
                raw=json.dumps(obj,ensure_ascii=False,indent=2 if path==DB else None)+'\n'
                blob=staged('hash-object','-w','--stdin',body=raw)
                staged('update-index','--add','--cacheinfo','100644',blob,path)
            tree=staged('write-tree')
            if tree==git('rev-parse',head+'^{tree}'):return
            commit=staged('commit-tree',tree,'-p',head,'-m','Publish public concert search index')
            if not subprocess.run(['git','push','origin',commit+':refs/heads/main'],timeout=55).returncode:return
        raise RuntimeError('Could not publish after concurrent updates')

if __name__=='__main__':
    import sys
    publish(json.loads(Path(DB).read_text())['searches'][-1] if '--event' in sys.argv else None)
