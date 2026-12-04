"""Fetch only pinned Blue Note LP editions using the existing GitHub secret."""
from pathlib import Path
from datetime import datetime,timezone
import json,sys,os,time,urllib.request,urllib.parse,re
from refresh_discogs import fetch,FetchError,check,encode,OPENER
from original_lp_contract import metadata,validate,validate_map,PATH,MAP_PATH
ROOT=Path(__file__).resolve().parents[1]
def discover():
    for n in [1504,1508]:
        pinned={1504:3137235,1508:2392804}[n]
        raw=fetch('releases',pinned)
        print('ORIGINAL_DISCOVERY '+json.dumps({'number':n,'pinned':pinned,'year':raw.get('year'),'notes':raw.get('notes','')[:1400] if n==1504 else '', 'formats':raw.get('formats'),'positions':[{'position':t.get('position'),'type':t.get('type_'),'title':t.get('title')} for t in raw.get('tracklist',[])]},ensure_ascii=False),flush=True)
        url='https://api.discogs.com/database/search?'+urllib.parse.urlencode({'type':'release','label':'Blue Note','catno':'BLP '+str(n),'country':'US','format':'Vinyl','per_page':100})
        token=os.environ.get('DISCOGS_TOKEN','').strip()
        if not re.fullmatch('[A-Za-z0-9_-]{10,200}',token):raise ValueError('Discogs authentication required')
        time.sleep(3.2)
        request=urllib.request.Request(url,headers={'User-Agent':'MY-BLUE-NOTE/1.1 (+https://lkforce.github.io/bluenote/)','Authorization':'Discogs token='+token})
        with OPENER.open(request,timeout=30) as response:raw=json.load(response)
        rows=[{k:r.get(k) for k in ['id','title','year','catno','format','country']} for r in raw.get('results',[]) if not set(r.get('format',[]))&{'Reissue','Repress','CD','10"','Test Pressing'}]
        print('ORIGINAL_DISCOVERY '+json.dumps({'number':n,'candidates':rows},ensure_ascii=False),flush=True)
def refresh():
    mapping=validate_map(json.loads((ROOT/MAP_PATH).read_text('utf-8')))
    path=ROOT/PATH
    old=validate(json.loads(path.read_text('utf-8')),mapping) if path.exists() else {'schema':'original-lp-v1','albums':[]}
    rows={r['number']:r for r in old['albums']};count=0;failed=[]
    selected=os.environ.get('ORIGINAL_NUMBERS','').strip()
    if selected and not re.fullmatch(r'[0-9]{4}(?:,[0-9]{4})*',selected):raise ValueError('invalid LP selection')
    selected={int(n) for n in selected.split(',')} if selected else set()
    if selected-set(r['number'] for r in mapping['albums']):raise ValueError('unapproved LP selection')
    for row in mapping['albums']:
        n=row['number'];rid=row['release_id']
        if selected and n not in selected:continue
        if rid is None:continue
        try:
            release=fetch('releases',rid)
            data=metadata(n,release,rid,datetime.now(timezone.utc).isoformat(timespec='seconds'));check(data)
        except (FetchError,ValueError) as error:
            failed.append(n);print(f'::warning::Original BLP {n} not renewed: {type(error).__name__}: {error}',flush=True);continue
        rows[n]=data;count+=1
        print('Original LP refreshed:',n,len(data['tracks']),'tracks',len(data['credits']),'performer credits',flush=True)
    if not count:raise ValueError('No original LP metadata refreshed')
    result=validate({'schema':'original-lp-v1','albums':[rows[n] for n in sorted(rows)]},mapping)
    path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(encode(result))
    print('Original LP summary:',count,'refreshed; held numbers:',failed,flush=True)
if __name__=='__main__':
    mode=sys.argv[1] if len(sys.argv)>1 else os.environ.get('ORIGINAL_MODE','refresh')
    if mode not in ('discover','refresh'):raise ValueError('invalid LP task mode')
    (discover if mode=='discover' else refresh)()
