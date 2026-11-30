'use strict';
(() => {
  if (document.body.dataset.page !== 'tbm') return;
  const status = document.getElementById('tbm-status');
  let catalog;
  const clear = () => document.querySelectorAll('.tbm-metadata').forEach(el => { el.hidden = true; el.querySelector('.tbm-title').textContent = ''; el.querySelector('.tbm-artist').textContent = ''; el.querySelector('.tbm-tracks').replaceChildren(); });
  function render() {
    clear(); const now = Date.now(); let shown = 0;
    for (const row of catalog.albums) {
      const m = row.metadata, start = Date.parse(m.retrieved_at), end = Date.parse(m.expires_at);
      if (!Number.isFinite(start) || !Number.isFinite(end) || now < start || now >= end || end - start !== 21600000) continue;
      const card = document.getElementById('tbm-' + row.number);
      card.querySelector('.tbm-title').textContent = m.title;
      card.querySelector('.tbm-artist').textContent = m.artist;
      const target = card.querySelector('.tbm-tracks');
      for (const side of ['A','B']) {
        const heading = document.createElement('h3'); heading.textContent = side + ' SIDE'; target.append(heading);
        const list = document.createElement('ul');
        for (const t of m.tracks.filter(t => t.position.startsWith(side))) {
          const li = document.createElement('li'); li.textContent = t.position + ' · ' + t.title + (t.duration ? '  ' + t.duration : ''); list.append(li);
        }
        target.append(list);
      }
      card.querySelector('.tbm-metadata').hidden = false; shown++;
    }
    status.textContent = shown === catalog.albums.length ? 'Discogs LP 수록곡 · 4시간 간격 갱신 · 출처별 6시간 유효' : '현재 유효한 앨범 정보만 표시합니다. 나머지는 Discogs LP 자료 링크에서 확인해 주세요.';
  }
  fetch('/bluenote/assets/data/tbm-catalog.json', {cache:'no-store'}).then(r => { if (!r.ok) throw new Error(); return r.json(); }).then(doc => {
    if (doc.schema !== 'tbm-public-v1' || !Array.isArray(doc.albums)) throw new Error();
    catalog = doc; render(); setInterval(render,30000);
    document.addEventListener('visibilitychange', () => { if (!document.hidden) render(); });
  }).catch(() => { clear(); status.textContent = '앨범 정보를 불러오지 못했습니다. Discogs LP 자료 링크에서 확인해 주세요.'; });
})();
