import { matches, searchable, recentFirst, officialUrl, amendmentLabel } from './model.mjs';

const $ = id => document.getElementById(id);
const controls = {q:$('query'),collection:$('collection'),province:$('province')};
const captions = new Map([...controls.collection.options].map(option => [option.value,option.text]));
let records, pending, shown = 25;
const formatter = new Intl.NumberFormat('en-CA', {style:'currency',currency:'CAD',maximumFractionDigits:2});
function element(tag,text,cls) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
function card(row) {
  const article = element('article');
  article.append(element('h3', row.recipient));
  const place = [row.city,row.province].filter(Boolean).join(', ');
  const details = [place, row.riding && 'Riding: ' + row.riding].filter(Boolean);
  if (details.length) article.append(element('p',details.join(' · '),'meta'));
  if (row.title) article.append(element('p',row.title,'row-title'));
  article.append(element('p',[row.program || captions.get(row.collection),
    row.value != null ? formatter.format(Number(row.value)) + ' CAD agreement value' : 'Value unavailable'].join(' · ')));
  article.append(element('p',[amendmentLabel(row),row.start && 'Starts ' + row.start,
    row.amended && 'Amended ' + row.amended, row.number && 'Agreement ' + row.number].filter(Boolean).join(' · '),'meta'));
  const link = element('a','Federal record · ' + row.ref);
  link.href = officialUrl(row);
  article.append(link);
  return article;
}
function render() {
  const state = Object.fromEntries(Object.entries(controls).map(([k,v]) => [k,v.value.trim()]));
  const active = Object.values(state).some(Boolean);
  $('all-federal').hidden = !state.q;
  if (state.q) {
    $('federal-link').href = 'https://search.open.canada.ca/grants/?' + new URLSearchParams({search_text:state.q});
  }
  $('clear').hidden = !active;
  if (active && !records) {
    $('status').textContent = 'Loading the published disclosures…';
    if (!pending) pending = load('records.json').then(rows => {
      records = rows.map(searchable).sort(recentFirst);
      render();
    }).catch(() => {
      if (!Object.values(controls).some(node => node.value.trim())) return;
      $('status').textContent = 'The search records could not load. Search again to retry, or open a collection below.';
    }).finally(() => { pending = null; });
    return;
  }
  const rows = active ? records.filter(row => matches(row,state)) : [];
  $('results').replaceChildren(...rows.slice(0,shown).map(card));
  $('more').hidden = rows.length <= shown;
  $('status').textContent = !active ? 'Enter a place or recipient, or select a funding collection.'
    : rows.length ? rows.length.toLocaleString('en-CA') + ' matching disclosure records. Showing ' + Math.min(rows.length,shown) + ', newest amendment or start first. Each amendment repeats the full revised value. Avoid adding versions together.'
    : 'No matching disclosures in these collections. Try a shorter name, another location or the full federal register below.';
}
function fromHash() {
  const params = new URLSearchParams(location.hash.slice(1));
  for (const [k,node] of Object.entries(controls)) node.value = params.get(k) || '';
  shown = 25; render();
}
for (const node of Object.values(controls)) node.addEventListener('input', () => {
  const params = new URLSearchParams();
  for (const [key,control] of Object.entries(controls)) if (control.value.trim()) params.set(key,control.value.trim());
  history.replaceState(null,'',location.pathname + location.search + (params.size ? '#' + params : ''));
  shown = 25; render();
});
$('more').addEventListener('click',() => {shown += 25; render();});
$('clear').addEventListener('click',() => {history.replaceState(null,'',location.pathname);fromHash();controls.q.focus();});
for (const example of document.querySelectorAll('.examples a')) example.addEventListener('click', event => {
  if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  if (location.hash !== example.hash) history.pushState(null,'',example.hash);
  fromHash();
  $('status').focus();
  $('status').scrollIntoView({block:'start'});
});
window.addEventListener('hashchange',fromHash);
async function load(file) {
  const response = await fetch('./data/' + file);
  if (!response.ok) throw Error('Snapshot unavailable');
  return response.json();
}
fromHash();
