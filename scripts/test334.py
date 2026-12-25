import datetime,json
from index334 import build,hints,merge
def r(artist,date='2024-01-01',when='2'):
    return dict(artist=artist,date=date,searchedAt=when,sources=[])
a,b=r('BUMP'),r('乃木坂')
data=dict(searches=[r('BUMP',when='1'),b],progress331=[a,b])
merge(data,a)
assert data['searches']==[b,a] and data['progress331']==[b]
try:merge(data,r('BUMP',when='0'))
except ValueError:pass
else:raise AssertionError('stale update')
csv='livedate,liveid,starttime,liveseries,stage,region\n2024-01-01,1,12:00,TOUR,DOME,A\n2024-01-01,2,17:00,TOUR,DOME,A'
index=build(data,csv)
assert len(index['schedule'][a['date']])==2
assert hints('乃木坂',a['date'],index) and not hints('BUMP',a['date'],index)
print('334 isolated merge, stale event and date index passed')
