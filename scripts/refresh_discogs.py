"""Public-only Discogs CC0 refresh. No database, credentials or private inputs."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,re,time,urllib.request,urllib.error,os,sys
from discogs_metadata import snapshot,TITLE
from tbm_contract import validate as validate_tbm,metadata as tbm_metadata,PATH as TBM_PATH

def encode(value):return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('utf-8')

class FetchError(RuntimeError):pass
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):return None
OPENER=urllib.request.build_opener(NoRedirect)

def fetch(kind,ident):
    if kind not in ('masters','releases') or type(ident) is not int or ident<=0:raise ValueError('invalid public identifier')
    headers={'User-Agent':'MY-BLUE-NOTE/1.1 (+https://lkforce.github.io/bluenote/)','Accept':'application/json'}
    token=os.environ.get('DISCOGS_TOKEN','').strip()
    if token:
        if not re.fullmatch(r'[A-Za-z0-9_-]{10,200}',token):raise FetchError('Invalid Discogs credential format')
        headers['Authorization']='Discogs token='+token
    for attempt in range(3):
        time.sleep(3.2)
        request=urllib.request.Request('https://api.discogs.com/'+kind+'/'+str(ident),headers=headers)
        try:
            with OPENER.open(request,timeout=20) as response:return json.load(response)
        except urllib.error.HTTPError as error:
            code=error.code
            if code in (429,500,502,503,504) and attempt<2:
                wait=error.headers.get('Retry-After','') if error.headers else ''
                time.sleep(min(30,int(wait)) if wait.isdigit() else 4*(attempt+1));continue
            raise FetchError(f'Discogs HTTP {code}: {kind}/{ident}') from None
        except (urllib.error.URLError,TimeoutError):
            if attempt<2:time.sleep(4*(attempt+1));continue
            raise FetchError(f'Discogs connection failed: {kind}/{ident}') from None

def refresh_tbm(root):
    path=root/TBM_PATH
    if not path.exists():return
    tbm=validate_tbm(json.loads(path.read_text('utf-8')));count=0;failed=[]
    for row in tbm['albums']:
        try:release=fetch('releases',row['release_id'])
        except FetchError as error:
            failed.append(row['number']);print('::warning::'+str(error));continue
        data=tbm_metadata(row['number'],release,datetime.now(timezone.utc).isoformat(timespec='seconds'));check(data)
        row['metadata']=data;count+=1
    if not count:raise FetchError('No TBM releases refreshed; existing timestamps preserved')
    validate_tbm(tbm);path.write_bytes(encode(tbm))
    print('Refreshed TBM releases:',count,'failed numbers:',failed)

def check(data):
    body=json.dumps(data,ensure_ascii=False)
    if re.search(r'<\s*(script|iframe)|\b[A-Z]:[\\/]|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|\b(?:password|api[_-]?key|access[_-]?token)\s*[=:]',body,re.I):raise ValueError('public metadata security check failed')
    if any(key in data for key in ['images','community','lowest_price','num_for_sale','user_data']):raise ValueError('restricted data')

def refresh_bluenote(root):
    documents={p.relative_to(root).as_posix():json.loads(p.read_text('utf-8')) for p in (root/'data').rglob('*.json')}
    previous=documents['data/version.json']['data_version'];count=0
    for name,doc in sorted(documents.items()):
        if not name.startswith('data/albums/'):continue
        for row in doc.get('records',[]):
            if row['kind']!='album_stories' or row['fields'].get('title',{}).get('value')!=TITLE:continue
            old=json.loads(row['fields']['body']['value'])
            stamp=datetime.now(timezone.utc).isoformat(timespec='seconds')
            try:master=fetch('masters',old['master_id']);release=fetch('releases',old['release_id'])
            except FetchError as error:print('::warning::'+str(error));continue
            # 검수 식별자를 자동 재매핑하거나 다른 판본과 합치지 않는다.
            if master['id']!=old['master_id'] or release['id']!=old['release_id']:raise ValueError('identifier drift')
            data=snapshot(master,release,stamp);check(data)
            row['fields']['body']['value']=json.dumps(data,ensure_ascii=False,separators=(',',':'))
            row['fields']['body']['checked_on']=stamp[:10];count+=1
    if not count:raise ValueError('no approved metadata to refresh')
    payload=b''.join(n.encode()+b'\0'+encode(d) for n,d in sorted(documents.items()) if n!='data/version.json')
    version='v1-'+hashlib.sha256(payload).hexdigest()[:24]
    documents['data/version.json']['data_version']=version
    output={name:encode(doc) for name,doc in documents.items()}
    index=root/'assets/data/search-index.json';search=json.loads(index.read_text('utf-8'));search['data_version']=version
    output['assets/data/search-index.json']=encode(search)
    metadata_index=root/'assets/data/discogs-index.json'
    if metadata_index.exists():
        index_data=json.loads(metadata_index.read_text('utf-8'));index_data['data_version']=version
        output['assets/data/discogs-index.json']=encode(index_data)
    for page in root.rglob('*.html'):output[page.relative_to(root).as_posix()]=page.read_bytes().replace(previous.encode(),version.encode())
    # 모든 API 응답과 보안 검사가 끝난 뒤에만 공개 파일 변경. 실패하면 게시하지 않는다.
    for name,body in output.items():(root/name).write_bytes(body)
    print('Refreshed public metadata records:',count)

def run(root,scope='all'):
    if scope not in ('all','tbm','bluenote'):raise ValueError('invalid refresh scope')
    if scope=='tbm':return refresh_tbm(root)
    if scope=='bluenote':return refresh_bluenote(root)
    # Validate the complete TBM group before writing either group in local all-mode.
    # GitHub uses separate scope invocations and commits TBM before Blue Note.
    refresh_tbm(root);refresh_bluenote(root)

if __name__=='__main__':run(Path(__file__).resolve().parents[1],sys.argv[1] if len(sys.argv)>1 else 'all')
