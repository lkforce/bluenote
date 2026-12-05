"""Narrow public TBM contract shared with the scheduled Discogs refresh."""
from datetime import datetime,timedelta,timezone
import re

RELEASES={15:4082449,23:1267816,30:4123778,36:2610957,44:1577831}
PATH='assets/data/tbm-catalog.json'
def text(value):
    if not isinstance(value,str) or not value.strip() or len(value)>300 or re.search(r'[<>]|[A-Z]:[\\/]|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|password|api_key|github_pat_',value,re.I):raise ValueError('invalid public TBM text')
    return value
def metadata(number,release,stamp):
    if release['id']!=RELEASES[number]:raise ValueError('TBM release drift')
    if not any(x['name']=='Three Blind Mice' and re.sub(r'[^0-9]','',x['catno'])==str(number) for x in release['labels']):raise ValueError('TBM catalogue mismatch')
    if not any(f['name']=='Vinyl' and 'LP' in f.get('descriptions',[]) for f in release['formats']):raise ValueError('TBM LP required')
    title=text(release['title'].split(' = ')[0])
    artists=[];seen=set()
    for a in release['artists']:
        if a['id'] in seen:continue
        seen.add(a['id'])
        # Canonical English name; retain meaningful +1/+2 ensemble billing.
        name=a.get('anv') if '+' in a.get('anv','') and a['anv'].isascii() else a['name']
        artists.append(text(name.rstrip('*')))
    tracks=[]
    for t in release['tracklist']:
        if t.get('type_')!='track' or not re.fullmatch('[AB][1-9][0-9]*',t['position']):raise ValueError('TBM LP track positions required')
        tracks.append({'position':t['position'],'title':text(t['title'].split(' = ')[0]),'duration':t.get('duration','')})
    start=datetime.fromisoformat(stamp)
    return {'title':title,'artist':' / '.join(artists),'tracks':tracks,'retrieved_at':stamp,'expires_at':None}

def validate(doc):
    if set(doc)!={'schema','albums'} or doc['schema']!='tbm-public-v1' or type(doc['albums']) is not list:raise ValueError('TBM public schema')
    if [r['number'] for r in doc['albums']]!=list(RELEASES):raise ValueError('TBM numbers/order')
    for row in doc['albums']:
        n=row['number'];rid=RELEASES[n]
        if set(row)!={'number','cover','owned','release_id','source_url','metadata'} or row['owned'] is not True or row['release_id']!=rid or row['source_url']!=f'https://www.discogs.com/release/{rid}' or row['cover']!=f'assets/images/tbm/tbm-{n}.png':raise ValueError('TBM non-public fields or relation')
        m=row['metadata']
        if set(m)!={'title','artist','tracks','retrieved_at','expires_at'}:raise ValueError('TBM metadata fields')
        text(m['title']);text(m['artist'])
        start=datetime.fromisoformat(m['retrieved_at'])
        if not start.tzinfo:raise ValueError('TBM retrieval date')
        if m['expires_at'] is not None:
            end=datetime.fromisoformat(m['expires_at'])
            if not end.tzinfo or end-start!=timedelta(hours=6):raise ValueError('TBM legacy freshness window')
        if not 1<=len(m['tracks'])<=20:raise ValueError('TBM tracks')
        positions=[]
        for t in m['tracks']:
            if set(t)!={'position','title','duration'} or not re.fullmatch('[AB][1-9][0-9]*',t['position']) or not re.fullmatch(r'(?:[0-9]{1,3}:[0-5][0-9])?',t['duration']):raise ValueError('TBM track fields')
            text(t['title']);positions.append(t['position'])
        if positions!=sorted(set(positions),key=lambda p:(p[0],int(p[1:]))):raise ValueError('TBM duplicate/order')
    return doc
