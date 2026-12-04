'use strict';
(async function () {
  const root=document.querySelector('.simple-album');if(!root)return;
  const status=document.getElementById('discogs-status');
  const musicians=document.getElementById('original-musicians'),tracks=document.getElementById('original-tracks');
  let data;
  const names={'Trumpet':'트럼펫','Cornet':'코넷','Alto Saxophone':'알토 색소폰','Tenor Saxophone':'테너 색소폰','Baritone Saxophone':'바리톤 색소폰','Trombone':'트롬본','Piano':'피아노','Organ':'오르간','Guitar':'기타','Vibraphone':'비브라폰','Vibraharp':'비브라폰','Flute':'플루트','Bass':'베이스','Double Bass':'더블 베이스','Drums':'드럼','Percussion':'타악기','Congas':'콩가','Bongos':'봉고','Timpani':'팀파니','Timbales':'팀발레스','Vocals':'보컬'};
  function add(parent,tag,text,cls){const n=document.createElement(tag);n.textContent=text;if(cls)n.className=cls;parent.append(n);return n;}
  function fresh(){const a=Date.parse(data.retrieved_at),b=Date.parse(data.expires_at),now=Date.now();return Number.isFinite(a)&&Number.isFinite(b)&&a<=now&&now<b&&b-a===21600000;}
  function clear(){musicians.replaceChildren();tracks.replaceChildren();root.dataset.discogsReady='false';status.textContent='오리지널 LP 자료의 갱신을 기다리고 있습니다.';}
  function cite(box){const p=add(box,'p','','original-source');const a=add(p,'a','Discogs · BLP '+data.number+' · 기준 LP 자료 ↗');a.href=data.source_url;}
  try {
    const response=await fetch('/bluenote/assets/data/original-lp-catalog.json',{cache:'no-store',credentials:'omit'});if(!response.ok)throw new Error();
    const doc=await response.json();if(doc.schema!=='original-lp-v1'||!Array.isArray(doc.albums))throw new Error();
    data=doc.albums.find(r=>r.number===Number(root.dataset.number));
    if(!data||!/^https:\/\/www\.discogs\.com\/release\/[1-9][0-9]*$/.test(data.source_url)||!Array.isArray(data.credits)||!Array.isArray(data.tracks)||!fresh()){clear();return;}
    const grouped=new Map();
    for(const p of data.credits){if(!grouped.has(p.instrument))grouped.set(p.instrument,[]);const group=grouped.get(p.instrument);if(!group.includes(p.name))group.push(p.name);}
    const grid=add(musicians,'div','','instrument-grid');
    for(const [instrument,people] of grouped){const card=add(grid,'article','','instrument-card');add(card,'h3',names[instrument]||instrument);add(card,'p',people.join(' · '));}
    if(data.credits.some(p=>p.tracks))add(musicians,'p','곡별 참여 범위는 Discogs 원문을 따릅니다.','small-note');cite(musicians);
    const sides=add(tracks,'div','','lp-sides');
    for(const side of ['A','B']){const group=add(sides,'article','','lp-side');add(group,'h3',side+' SIDE');const list=add(group,'ol','','lp-track-list');
      for(const t of data.tracks.filter(t=>t.position.startsWith(side))){const li=add(list,'li','');add(li,'span',t.position,'lp-position');add(li,'span',t.title,'lp-title');if(t.duration)add(li,'small',t.duration,'lp-duration');}}
    cite(tracks);status.textContent='오리지널 12인치 LP 수록 구성 기준 · Discogs 확인 '+data.retrieved_at.slice(0,10);
    root.dataset.discogsReady='true';root.dataset.discogsTracks=String(data.tracks.length);
    setInterval(()=>{if(!fresh())clear();},30000);
    document.addEventListener('visibilitychange',()=>{if(!fresh())clear();});window.addEventListener('pageshow',()=>{if(!fresh())clear();});
  } catch {clear();}
})();
