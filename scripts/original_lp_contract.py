"""Original 12-inch Blue Note LP metadata; no Master, CD or reissue fallbacks."""
from datetime import datetime,timedelta
import re
PATH='assets/data/original-lp-catalog.json'
MAP_PATH='assets/data/original-lp-map.json'
NUMBERS=[n for n in range(1501,1601) if n not in (1553,1592)]
INSTRUMENT=re.compile(r'^(?:.*Saxophone|Trumpet|Cornet|Trombone|Piano|Electric Piano|Organ|Bass|Double Bass|Drums|Percussion|Congas|Bongos|Timbales|Timpani|Maracas|Guitar|Vibraphone|Vibraharp|Flute|Clarinet|Tuba|French Horn|Cello|Violin|Vocals)(?:\s*\[.*\])?$',re.I)
def text(value,blank=False):
    if not isinstance(value,str) or len(value)>500 or (not blank and not value.strip()) or re.search(r'[<>]|\b[A-Z]:[\\/]|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|github_pat_|\b(?:password|api_key|access_token)\s*[=:]',value,re.I):raise ValueError('unsafe original LP text')
    return value
def validate_map(doc):
    if set(doc)!={'schema','albums'} or doc['schema']!='original-lp-map-v1' or [r.get('number') for r in doc['albums']]!=NUMBERS:raise ValueError('original LP map coverage')
    for row in doc['albums']:
        if set(row)!={'number','release_id'} or not (row['release_id'] is None or type(row['release_id']) is int and row['release_id']>0):raise ValueError('original LP map fields')
    return doc
def metadata(number,release,expected_id,stamp):
    if number not in NUMBERS or release['id']!=expected_id:raise ValueError('original LP identity')
    if release.get('country')!='US' or not any(s.get('name')=='Blue Note' and re.sub('[^0-9]','',s.get('catno',''))==str(number) for s in release.get('labels',[])):raise ValueError('wrong original LP catalogue/country')
    # This pinned first 12-inch issue recompiles earlier ten-inch sessions.
    # Discogs flags it Reissue/Remastered but explicitly describes its original pressing.
    first_twelve=(number,expected_id)==(1504,3137235) and bool(re.search(r'original first pressing',release.get('notes',''),re.I))
    forbidden={'10"','Repress','Test Pressing','Unofficial Release'}| (set() if first_twelve else {'Reissue'})
    if not any(f['name']=='Vinyl' and 'LP' in f.get('descriptions',[]) and not set(f.get('descriptions',[]))&forbidden for f in release.get('formats',[])):raise ValueError('original twelve-inch LP required')
    tracks=[];credits=[];seen=set()
    def add(person,positions=''):
        for role in re.split(r',\s*(?![^\[]*\])',person.get('role','')):
            role=role.strip()
            if not INSTRUMENT.fullmatch(role):continue
            entry={'name':text(person['name'].rstrip('*')),'instrument':text(role),'tracks':text(positions or person.get('tracks',''),True)}
            marker=tuple(entry.values())
            if marker not in seen:credits.append(entry);seen.add(marker)
    for person in release.get('extraartists',[]):add(person)
    def walk(rows):
        for t in rows:
            position=t.get('position','')
            if t.get('type_')=='heading':continue
            if t.get('type_')=='index' and t.get('sub_tracks'):walk(t['sub_tracks']);continue
            if not re.fullmatch(r'[AB](?:[1-9][0-9]*[a-z]?(?:\.[1-9][0-9]*)?)?',position):raise ValueError('non-original LP side positions')
            tracks.append({'position':position,'title':text(t['title']),'duration':text(t.get('duration',''),True)})
            for person in t.get('extraartists',[]):add(person,position)
    walk(release.get('tracklist',[]))
    if not tracks or {t['position'][0] for t in tracks}!={'A','B'}:raise ValueError('both original LP sides required')
    start=datetime.fromisoformat(stamp)
    return {'number':number,'release_id':expected_id,'source_url':f'https://www.discogs.com/release/{expected_id}',
        'title':text(release['title']),'artist':text(' / '.join(dict.fromkeys(p['name'] for p in release.get('artists',[])))),
        'credits':credits,'tracks':tracks,'retrieved_at':stamp,'expires_at':None}
def validate(doc,mapping):
    validate_map(mapping)
    if set(doc)!={'schema','albums'} or doc['schema']!='original-lp-v1':raise ValueError('original LP data schema')
    expected={r['number']:r['release_id'] for r in mapping['albums']};seen=set()
    for row in doc['albums']:
        if set(row)!={'number','release_id','source_url','title','artist','credits','tracks','retrieved_at','expires_at'}:raise ValueError('original LP private fields')
        n=row['number'];rid=row['release_id']
        if n in seen or n not in expected or expected[n]!=rid or row['source_url']!=f'https://www.discogs.com/release/{rid}':raise ValueError('original LP source mapping')
        seen.add(n);text(row['title']);text(row['artist'])
        a=datetime.fromisoformat(row['retrieved_at'])
        if not a.tzinfo:raise ValueError('original LP retrieval date')
        if row['expires_at'] is not None:
            b=datetime.fromisoformat(row['expires_at'])
            if not b.tzinfo or b-a!=timedelta(hours=6):raise ValueError('original LP legacy freshness')
        for t in row['tracks']:
            if set(t)!={'position','title','duration'} or not re.fullmatch(r'[AB](?:[1-9][0-9]*[a-z]?(?:\.[1-9][0-9]*)?)?',t['position']):raise ValueError('original LP tracks')
            text(t['title']);text(t['duration'],True)
        for p in row['credits']:
            if set(p)!={'name','instrument','tracks'} or not INSTRUMENT.fullmatch(p['instrument']):raise ValueError('non-performing credit')
            text(p['name']);text(p['tracks'],True)
    return doc
