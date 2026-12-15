const $ = id => document.getElementById(id);
const get = (key, fallback) => JSON.parse(localStorage.getItem('rezero.' + key)) ?? fallback;
const put = (key, value) => localStorage.setItem('rezero.' + key, JSON.stringify(value));
const press = (id, value) => $(id).setAttribute('aria-pressed', Boolean(value));
const root = document.documentElement;
const pane = $('primary');
const defaults = {theme:'night', font:'serif', size:22, width:720, leading:1.7, illustrations:true};
let prefs = {...defaults, ...get('prefs', {})};
let saved = get('saved', []);
let onlySaved = false;
let current, data, library, chapters, original = false, navigating = false;
let sequence = 0;

function element(tag, text, cls) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}

async function request(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error('Unable to open ' + path);
  return response.json();
}

function offset() {
  const total = pane.scrollHeight - pane.clientHeight;
  return total > 0 ? Math.min(1, Math.max(0, pane.scrollTop / total)) : 0;
}

// Keep the same paragraph in view when changing type, width, or language.
function position() {
  const blocks = $('paper').children;
  const top = pane.getBoundingClientRect().top;
  let start = 0, end = blocks.length;
  while (start < end) {
    const mid = (start + end) >> 1;
    if (blocks[mid].getBoundingClientRect().bottom < top) start = mid + 1;
    else end = mid;
  }
  const box = blocks[start]?.getBoundingClientRect();
  return {fraction:offset(), index:start, delta:box ? (box.top-top)/Math.max(1,box.height) : 0};
}
function restore(pos) {
  if (!pos || !pos.fraction) pane.scrollTop = 0;
  else {
    const block = $('paper').children[pos.index];
    const rect = block?.getBoundingClientRect();
    if (rect?.height && pos.fraction < .9999)
      pane.scrollTop += rect.top - pane.getBoundingClientRect().top - rect.height * pos.delta;
    else pane.scrollTop = pos.fraction * (pane.scrollHeight - pane.clientHeight);
  }
  progress();
}

function follow() {
  if ($('reference').hidden || !$('sync').checked) return;
  const jp = $('jpScroll');
  // Match scene breaks when both editions have the same number. Interpolate
  // between them, keeping the opening illustration outside the prose.
  const enMarks = [...$('paper').querySelectorAll('.divider')];
  const jaMarks = [...$('jpPaper').querySelectorAll('.divider')];
  const matched = enMarks.length === jaMarks.length;
  function anchors(view, marks) {
    const max = view.scrollHeight - view.clientHeight;
    const y = view.getBoundingClientRect().top;
    const line = node => Math.max(0, Math.min(max,
      node.getBoundingClientRect().top - y + view.scrollTop - 48));
    const start = view.querySelector('p:not(.media)');
    return [start ? line(start) : 0, ...(matched ? marks.map(line) : []), max];
  }
  const from = anchors(pane, enMarks);
  const to = anchors(jp, jaMarks);
  if (pane.scrollTop <= from[0]) {
    jp.scrollTop = 0;
    return;
  }
  const i = from.findIndex(point => point >= pane.scrollTop);
  if (i < 1) {
    jp.scrollTop = to.at(-1);
    return;
  }
  const ratio = (pane.scrollTop - from[i-1]) / (from[i] - from[i-1]);
  jp.scrollTop = to[i-1] + ratio * (to[i] - to[i-1]);
}
function progress() {
  if (!current || navigating) return;
  const pos = position();
  $('percent').value = Math.round(pos.fraction*100) + '%';
  $('progress').value = pos.fraction*1000;
  $('progress').style.setProperty('--fill', $('percent').value);
  put('place.'+current.id, pos);
  follow();
}
pane.addEventListener('scroll', progress);
$('progress').oninput = () => pane.scrollTop = $('progress').value/1000 * (pane.scrollHeight-pane.clientHeight);
$('sync').checked = get('sync', true);
$('sync').onchange = () => { put('sync',$('sync').checked); follow(); };

function applyPrefs() {
  const pos = position();
  root.dataset.theme = prefs.theme;
  root.classList.toggle('noArt', !prefs.illustrations);
  for (const id of ['size','width','leading']) {
    const value = prefs[id] + (id === 'leading' ? '' : 'px');
    root.style.setProperty('--'+id, value);
    $(id+'Value').value = value;
  }
  root.style.setProperty('--face', {
    serif:'var(--serif)', book:'Georgia, "DejaVu Serif", serif', sans:'system-ui,sans-serif'
  }[prefs.font]);
  for (const id of ['size','width','leading','font']) $(id).value = prefs[id];
  $('illustrations').checked = prefs.illustrations;
  for (const option of $('themes').children)
    option.setAttribute('aria-pressed',option.dataset.theme === prefs.theme);
  put('prefs',prefs);
  restore(pos);
}
for (const id of ['size','width','leading','font','illustrations']) {
  $(id).oninput = e => {
    prefs[id] = id==='illustrations' ? e.target.checked : id==='font' ? e.target.value : +e.target.value;
    applyPrefs();
  };
}
for (const option of $('themes').children)
  option.onclick = () => { prefs.theme = option.dataset.theme; applyPrefs(); };
$('reset').onclick = () => { prefs = {...defaults}; applyPrefs(); };
$('type').onclick = () => $('preferences').showModal();

function links(node) {
  for (const link of node.querySelectorAll('a')) {
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
  }
}
function article(target, label, title, source, jp) {
  target.lang = jp ? 'ja' : 'en';
  target.innerHTML = source || '<p>Chapter file missing.</p>';
  target.prepend(element('div',label,'kicker'),element('h1',title));
  for (const p of target.querySelectorAll('p')) {
    if (/^[※△▼◇◆\s]{3,}$/u.test(p.textContent)) {
      p.className = 'divider';
      p.textContent = '✧   ✦   ✧';
    }
    const img = p.querySelector('img');
    if (!img) continue;
    p.className = 'media';
    if (img.parentElement.href?.endsWith('.mp4')) {
      const video = element('video');
      video.controls = video.loop = video.muted = video.playsInline = true;
      video.src = img.parentElement.href;
      video.poster = img.src;
      img.parentElement.replaceWith(video);
    } else {
      img.onclick = () => {
        $('viewer').querySelector('img').src = img.src;
        $('viewer').showModal();
      };
    }
  }
  if (!jp) footnotes(target);
  links(target);
}

// Turn translator notes like "[1]" into hover popups showing the note text.
const tip = element('div',null,'noteTip');
tip.hidden = true;
tip.setAttribute('role','tooltip');
tip.id = 'noteTip';
document.body.append(tip);
let tipFor = null;
function showNote(ref) {
  tipFor = ref;
  tip.replaceChildren(...[...ref._note.childNodes].map(n=>n.cloneNode(true)));
  links(tip);
  tip.hidden = false;
  const r = ref.getBoundingClientRect(), w = tip.offsetWidth, h = tip.offsetHeight;
  const left = Math.min(Math.max(8, r.left + r.width/2 - w/2), innerWidth - w - 8);
  const top = r.top - h - 10 > 8 ? r.top - h - 10 : r.bottom + 10;
  tip.style.left = left+'px';
  tip.style.top = top+'px';
}
function hideNote() { tip.hidden = true; tipFor = null; }
let hideTimer;
tip.onmouseenter = () => clearTimeout(hideTimer);
tip.onmouseleave = () => { hideTimer = setTimeout(hideNote,150); };
document.addEventListener('click', e => {
  if (!e.target.closest('.noteRef,.noteTip')) hideNote();
});
pane.addEventListener('scroll', hideNote, {passive:true});
function footnotes(target) {
  const marker = /^\s*\[(\d+)\]/;
  const notes = {};
  const defs = new Set();
  for (const p of [...target.querySelectorAll('p')].reverse()) {
    const m = p.textContent.match(marker);
    if (!m) continue;
    if (notes[m[1]]) break;
    defs.add(p);
    const body = p.cloneNode(true);
    for (const a of p.querySelectorAll('a[href^="#note"]')) a.replaceWith(a.textContent);
    for (const a of body.querySelectorAll('a[href^="#note"]')) a.remove();
    const walker = document.createTreeWalker(body, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode()) && !node.textContent.trim());
    if (node) node.textContent = node.textContent.replace(/^\s*(\[\d+\])?\s*[–—:-]?\s*/, '');
    notes[m[1]] = body;
  }
  if (!Object.keys(notes).length) return;
  const makeRef = (n) => {
    const ref = element('button','['+n+']','noteRef');
    ref._note = notes[n];
    ref.setAttribute('aria-describedby','noteTip');
    ref.onmouseenter = ref.onfocus = () => { clearTimeout(hideTimer); showNote(ref); };
    ref.onmouseleave = ref.onblur = () => { hideTimer = setTimeout(hideNote,150); };
    ref.onclick = e => { e.stopPropagation(); tipFor === ref ? hideNote() : showNote(ref); };
    return ref;
  };
  for (const p of target.querySelectorAll('p')) {
    if (defs.has(p)) continue;
    for (const a of p.querySelectorAll('a[href^="#note"]')) {
      const m = a.textContent.match(/^\[(\d+)\]$/);
      if (m && notes[m[1]]) a.replaceWith(makeRef(m[1]));
    }
    const walker = document.createTreeWalker(p, NodeFilter.SHOW_TEXT);
    const texts = [];
    while (walker.nextNode()) if (/\[\d+\]/.test(walker.currentNode.textContent) && !walker.currentNode.parentElement.closest('.noteRef')) texts.push(walker.currentNode);
    for (const t of texts) {
      const parts = t.textContent.split(/\[(\d+)\]/);
      if (!parts.some((x,i)=>i%2 && notes[x])) continue;
      t.replaceWith(...parts.map((x,i)=> i%2 ? (notes[x] ? makeRef(x) : '['+x+']') : x));
    }
  }
}
function readingOrder() {
  return $('extras').checked ? chapters : chapters.filter(c=>c.title);
}
function neighbor(step) {
  const order = readingOrder();
  if (!order.includes(current)) {
    return step > 0 ? order.find(c=>c.id>current.id) : order.findLast(c=>c.id<current.id);
  }
  return order[order.indexOf(current)+step];
}
function navigation() {
  $('prev').disabled = !neighbor(-1);
  $('next').disabled = !neighbor(1);
  const end = $('paper').querySelector('.end');
  if (end) end.hidden = !neighbor(1);
}
function reference(show) {
  const pos = position();
  $('reference').hidden = !show;
  press('compare',show);
  put('compare',show);
  restore(pos);
  if (show) $('jpScroll').focus({preventScroll:true});
  else pane.focus({preventScroll:true});
}
$('compare').onclick = () => reference($('reference').hidden);
$('closeRef').onclick = () => reference(false);
$('viewer').querySelector('img').onclick = ()=>$('viewer').close();

async function display(row, pos) {
  const task = ++sequence;
  navigating = true;
  try {
    const chapter = await request('/chapter/'+row.id);
    if (task !== sequence) return;
    current = row;
    data = chapter;
    const label = 'Arc '+row.arc+' · '+row.label;
    const title = row.title || row.jpTitle;
    $('breadcrumb').textContent = label;
    document.title = title+' — '+label+' — Re:Zero';
    press('bookmark',saved.includes(row.id));
    const compare = Boolean(row.title && chapter.japanese && get('compare', false) && innerWidth>850);
    $('reference').hidden = !compare;
    $('compare').disabled = !row.title || !chapter.japanese;
    press('compare',compare);
    original = Boolean(original && chapter.original);
    article($('paper'),label+(original?' · Original':''),title,
      original ? chapter.original : chapter.english || chapter.japanese,!row.title);
    article($('jpPaper'),'日本語 · '+row.id,row.jpTitle,chapter.japanese,true);
    const end = element('div',null,'end');
    const onward = element('button','Next chapter →');
    onward.onclick = ()=>$('next').click();
    end.append(onward);
    $('paper').append(end);
    navigation();
    $('jpScroll').scrollTop = 0;
    await Promise.all([...$('paper').querySelectorAll('img')].map(img=>img.decode().catch(()=>{})));
    await document.fonts.ready;
    if (task !== sequence) return;
    put('current',row.id);
    navigating = false;
    restore(pos ?? get('place.'+row.id,null));
    pane.focus({preventScroll:true});
  } catch (error) {
    navigating = false;
    $('paper').textContent = error.message + '. Check the local reader and reload.';
  }
}

function openChapter(row) {
  if (!row) return;
  if (!row.title) $('extras').checked = true;
  if (location.hash !== '#'+row.id) history.pushState(null,'','#'+row.id);
  original = false;
  display(row);
}
function fromLocation() {
  const id = Number(location.hash.slice(1)) || get('current',0);
  const row = chapters.find(c=>c.id===id) || chapters[0];
  if (!row.title) $('extras').checked = true;
  history.replaceState(null,'','#'+row.id);
  display(row);
}
window.onpopstate = fromLocation;
$('prev').onclick = () => openChapter(neighbor(-1));
$('next').onclick = () => openChapter(neighbor(1));
$('bookmark').onclick = () => {
  const id = current.id;
  saved = saved.includes(id) ? saved.filter(n=>n!==id) : saved.concat(id);
  press('bookmark',saved.includes(id));
  put('saved',saved);
};

function showResults() {
  const term = $('search').value.toLowerCase().trim();
  const results = $('results');
  results.replaceChildren();
  let arc;
  for (const row of readingOrder()) {
    if (onlySaved && !saved.includes(row.id)) continue;
    if ($('arc').value && row.arc != $('arc').value) continue;
    const name = row.title || row.jpTitle;
    const number = row.label.replace('Chapter ','');
    if (term && !('arc '+row.arc+' '+row.label+' '+name+' '+row.jpTitle+' '+row.id).toLowerCase().includes(term)) continue;
    if (arc !== row.arc) {
      arc = row.arc;
      const info = library.arcs[arc];
      const heading = element('div', 'Arc '+arc+' · '+info.name,'arcTitle');
      if (info.cover && prefs.illustrations) {
        const cover = element('img');
        cover.src = '/images/'+info.cover;
        cover.alt = '';
        heading.prepend(cover);
      }
      results.append(heading);
    }
    const button = element('button');
    const text = element('span',name);
    if (!row.title) text.append(element('small','Japanese only'));
    if (row === current) button.setAttribute('aria-pressed',true);
    const pct = Math.round(100*(get('place.'+row.id,null)?.fraction || 0));
    const status = (saved.includes(row.id) ? '◆ ' : '') + (pct ? pct+'%' : '');
    button.append(element('span',number,'number'), text, element('span',status,'status'));
    button.onclick = () => { $('library').close(); openChapter(row); };
    results.append(button);
  }
  if (!results.childElementCount) results.append(element('p','No matching chapters.'));
}
$('contents').onclick = () => {
  $('search').value = '';
  $('arc').value = current.arc;
  onlySaved = false;
  press('saved',false);
  showResults();
  $('library').showModal();
  $('results').querySelector('[aria-pressed=true]')?.scrollIntoView({block:'center'});
};
$('saved').onclick = () => {
  onlySaved = !onlySaved;
  press('saved',onlySaved);
  $('arc').value = '';
  showResults();
};
$('extras').checked = get('extras',false);
$('extras').onchange = () => {
  put('extras',$('extras').checked);
  showResults(); navigation();
};
$('arc').onchange = showResults;
$('search').oninput = showResults;

$('infoButton').onclick = () => {
  const src = $('sources');
  src.replaceChildren(element('p', current.jpTitle));
  for (const [label,url,folder] of [['Witch Cult Translations',current.url,'english'],['小説家になろう',current.jpUrl,'japanese']]) {
    if (!url) continue;
    const a = element('a',label+' ↗');
    a.href=url;
    src.append(a,element('code','library/'+folder+'/'+current.file),element('br'));
  }
  if (data.original) {
    const toggle = element('button', original?'Read edited copy':'Read WCT original');
    toggle.onclick = () => {
      original=!original;
      $('credits').close();
      display(current,position());
    };
    src.append(toggle);
  }
  const credits = element('div');
  credits.innerHTML = data.credits;
  src.append(credits);
  links(src);
  $('credits').showModal();
};
for (const dialog of document.querySelectorAll('dialog')) {
  dialog.querySelector('button').onclick = () => dialog.close();
  dialog.onclick = event => {
    if (event.target !== dialog) return;
    const r = dialog.getBoundingClientRect();
    if (event.clientX<r.left || event.clientX>r.right || event.clientY<r.top || event.clientY>r.bottom)
      dialog.close();
  };
}
document.onkeydown = e => {
  if (e.altKey || e.ctrlKey || e.metaKey || e.repeat || document.querySelector('dialog[open]')) return;
  if (e.target.matches('input,select') && e.key.startsWith('Arrow')) return;
  const key = e.key.toLowerCase();
  const id = {c:'contents',a:'type',b:'bookmark',j:'compare',arrowleft:'prev',arrowright:'next'}[key];
  if (id) { e.preventDefault(); $(id).click(); }
  if (key==='escape' && !$('reference').hidden) reference(false);
};

applyPrefs();
library = await request('/catalog');
chapters = library.chapters;
$('arc').add(new Option('All arcs',''));
for (const arc in library.arcs) $('arc').add(new Option('Arc '+arc,arc));
fromLocation();
