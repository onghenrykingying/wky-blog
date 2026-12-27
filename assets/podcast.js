// Adds episodes published since the site was last built, straight from the podcast feed.
(async () => {
  const list = document.getElementById('episodes');

  // Only one episode plays at a time.
  list.addEventListener('play', e => {
    for (const a of list.querySelectorAll('audio')) if (a !== e.target) a.pause();
  }, true);

  let feed;
  try {
    const res = await fetch(list.dataset.feed);
    if (!res.ok) return;
    feed = new DOMParser().parseFromString(await res.text(), 'text/xml');
  } catch { return; }

  const known = new Set([...list.children].map(el => el.dataset.id));
  const text = (item, tag) => item.getElementsByTagName(tag)[0]?.textContent.trim() ?? '';
  const el = (tag, cls, ...kids) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    node.append(...kids);
    return node;
  };

  // Show notes: keep plain formatting only, and make web addresses clickable.
  const allowed = new Set(['P', 'BR', 'STRONG', 'B', 'EM', 'I', 'UL', 'OL', 'LI', 'A']);
  const urls = /(https?:\/\/[^\s<>"「」『』（）《》，。、；！？\u3000]+)/;
  const clean = (from, to, linked) => {
    for (const node of from.childNodes) {
      if (node.nodeType === 3) {
        if (linked) { to.append(node.data); continue; }
        node.data.split(urls).forEach((part, i) => {
          if (i % 2) { const a = el('a', '', part); a.href = part; to.append(a); } else to.append(part);
        });
      } else if (node.nodeType === 1 && !['SCRIPT', 'STYLE'].includes(node.tagName)) {
        const href = node.tagName === 'A' ? node.getAttribute('href') ?? '' : '';
        const keep = allowed.has(node.tagName) && (node.tagName !== 'A' || /^https?:\/\//.test(href));
        const next = keep ? el(node.tagName.toLowerCase()) : to;
        if (keep && href) next.href = href;
        clean(node, next, linked || (keep && href !== ''));
        if (keep) to.append(next);
      }
    }
  };

  const fresh = document.createDocumentFragment();
  for (const item of feed.getElementsByTagName('item')) {
    const audioUrl = item.getElementsByTagName('enclosure')[0]?.getAttribute('url') ?? '';
    const id = text(item, 'guid') || audioUrl;
    if (!/^https:\/\//.test(audioUrl) || known.has(id)) continue;

    // Same calendar day as the feed says, whatever the visitor's time zone.
    const [, day, mon, year] = text(item, 'pubDate').match(/(\d{1,2}) (\w{3}) (\d{4})/) ?? [];
    const month = 'JanFebMarAprMayJunJulAugSepOctNovDec'.indexOf(mon) / 3 + 1;
    const date = [year, String(month).padStart(2, '0'), String(day).padStart(2, '0')];
    const time = el('time', 'd', date.join('.'));
    time.dateTime = date.join('-');

    const audio = el('audio');
    audio.controls = true; audio.preload = 'none'; audio.src = audioUrl;

    const raw = new DOMParser().parseFromString(text(item, 'description'), 'text/html');
    raw.querySelectorAll('a[href*="/fan_mail/"]').forEach(a => (a.closest('p') ?? a).remove());
    const notes = el('div', 'body');
    clean(raw.body, notes, false);

    const ep = el('details', 'ep',
      el('summary', 'row', el('span', 't', el('i', '', text(item, 'title'))), time),
      el('div', 'ep-in', audio, notes));
    ep.dataset.id = id;
    fresh.append(ep);
  }
  list.prepend(fresh);
})();
