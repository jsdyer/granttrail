import { matches, searchable, recentFirst, officialUrl, amendmentLabel, indexDisclosures, matchingHistories, describeHistory, awardRanking, charityLookup } from './model.mjs?v=links2';

const $ = id => document.getElementById(id);
const controls = {q:$('query'),collection:$('collection'),province:$('province')};
const captions = new Map([...controls.collection.options].map(option => [option.value,option.text]));
let records, index, pending, individual=false, shown=25;
const formatter = new Intl.NumberFormat('en-CA', {style:'currency',currency:'CAD',maximumFractionDigits:2});
function element(tag,text,cls) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
function addCharityLookup(article,row) {
  const url=charityLookup(row);
  if(!url)return;
  const link=element('a','Search Charity Flows by this name in '+row.province);
  link.href=url;
  const p=element('p',null,'meta');
  p.append(link,' · Verify the registration number before assuming a match.');
  article.append(p);
}
function card(row) {
  const article = element('article');
  const terms = element('div',null,'terms');
  terms.append(element('span',amendmentLabel(row)), element('strong',
    row.value != null && row.value !== '' ? formatter.format(Number(row.value)) + ' CAD agreement value' : 'Value unavailable'));
  article.append(terms,element('h3', row.recipient));
  const place = [row.city,row.province].filter(Boolean).join(', ');
  const details = [place, row.riding && 'Riding: ' + row.riding].filter(Boolean);
  if (details.length) article.append(element('p',details.join(' · '),'meta'));
  if (row.title) article.append(element('p',row.title,'row-title'));
  article.append(element('p',row.program || captions.get(row.collection)));
  article.append(element('p',[row.start && 'Starts ' + row.start,
    row.amended && 'Amended ' + row.amended, row.number && 'Agreement ' + row.number].filter(Boolean).join(' · '),'meta'));
  const link = element('a','Federal record · ' + row.ref);
  link.href = officialUrl(row);
  article.append(link);
  addCharityLookup(article,row);
  return article;
}
const departments = new Map([
  ['pch','Canadian Heritage'],['cannor','Canadian Northern Economic Development Agency'],
  ['casdo-ocena','Accessibility Standards Canada'],['pacifican','Pacific Economic Development Canada']
]);
const ownerName = owner => departments.get(owner) || owner;
const num = n => n.toLocaleString('en-CA');
const amount = row => row.value != null && row.value !== '' ? formatter.format(Number(row.value)) : 'Unavailable';

function historyCard(versions,matched) {
  const row = versions.find(r=>matched.has(r));
  const article=element('article',null,'history');
  const {notices,change}=describeHistory(versions,index);
  const link=element('a','Federal reference '+row.ref);
  link.href=officialUrl(row);
  article.append(element('p',ownerName(row.owner)+' · '+row.owner,'meta'),link,
    element('h3',row.recipient),element('p',row.program || captions.get(row.collection)));
  const city=[...new Set((row.city || '').split(' | '))].join(' / ');
  const place=[city,row.province,row.riding && 'Riding '+row.riding].filter(Boolean);
  if (place.length) article.append(element('p',place.join(' · '),'meta'));
  if (row.title) article.append(element('p',row.title,'row-title'));
  if (notices.length) article.append(element('p',notices.join(' '),'warning'));
  const list=element('ol',null,'versions');
  for (const v of versions) {
    const item=element('li'),info=element('div');
    info.append(element('strong',v.version==='0'?'Original · v0':amendmentLabel(v)),
      element('small',[v.number && 'Agreement '+v.number, v.version==='0' ? v.start && 'Starts '+v.start :
        v.amended && 'Amended '+v.amended].filter(Boolean).join(' · ')));
    if (v.recipient!==row.recipient) info.append(element('small',v.recipient));
    if (v.program!==row.program) info.append(element('small',v.program || 'No program listed'));
    if (!matched.has(v)) info.append(element('small','Context only · outside search filters','warning'));
    item.append(info,element('strong',amount(v)+' CAD'));
    list.append(item);
  }
  article.append(list);
  if (change!==null) article.append(element('p','Change from original to amendment '+versions.at(-1).version+' · '+
    (change>0?'+':'')+formatter.format(change)+' CAD','delta'));
  addCharityLookup(article,row);
  return article;
}

function showAudit(rows,summary) {
  const {originals,amendments,unknown,numbers,missing,references,reused}=summary;
  $('histories').setAttribute('aria-pressed',String(!individual));
  $('individual').setAttribute('aria-pressed',String(individual));
  const metrics=[[rows.length,'Rows'],[originals,'Originals'],[amendments,'Amendments'],
    [references.length,'References'],[numbers,'Agreement numbers']];
  $('tally').replaceChildren(...metrics.map(([n,label])=>{
    const cell=element('div');
    cell.append(element('strong',num(n)),element('span',label));
    return cell;
  }));
  const warning=$('reuse');
  warning.replaceChildren();
  if (unknown || missing) warning.append(element('p',[
    unknown && num(unknown)+' rows with unclear versions',missing && num(missing)+' rows without agreement numbers'
  ].filter(Boolean).join(' · ')));
  if (reused.length) {
    const count=reused.length;
    warning.append(element('strong',num(count)+(count===1?' agreement number appears':' agreement numbers appear')+
      ' on multiple originals in this edition.'));
    const links=element('div',null,'number-links');
    const extra=element('details'),remaining=element('div',null,'number-links');
    if (count>6) extra.append(element('summary','Show '+num(count-6)+' more repeated numbers'),remaining);
    for (const {owner,number,count} of reused) {
      const a=element('a',owner+' · '+number+' · '+count+' originals');
      a.href='#'+new URLSearchParams({q:number});
      a.setAttribute('aria-label','Search '+number+' · '+count+' originals at '+ownerName(owner));
      a.addEventListener('click',openExample);
      (links.children.length<6 ? links : remaining).append(a);
    }
    if (count!==1 || controls.q.value!==reused[0].number || controls.province.value || controls.collection.value) {
      warning.append(element('p','Search a number across all collections.'),links);
    }
    if (count>6) warning.append(extra);
  }
  warning.append(element('p','No recipient total. Each amendment states the full revised value. Separate references may cover the same funding.'));
  if (!document.querySelector('#how .dates')) {
    const dates=document.querySelector('#overview .dates');
    if (dates) $('how').append(dates.cloneNode(true));
  }
}

function render() {
  const state = Object.fromEntries(Object.entries(controls).map(([k,v]) => [k,v.value.trim()]));
  const active = Object.values(state).some(Boolean);
  $('all-federal').hidden = !state.q;
  if (state.q) {
    $('federal-link').href = 'https://search.open.canada.ca/grants/?' + new URLSearchParams({search_text:state.q});
  }
  $('clear').hidden = !active;
  $('overview').hidden = active;
  $('jump').textContent = active ? 'View matches ↓' : 'View collections ↓';
  if (active && !records) {
    $('status').textContent = 'Loading the published disclosures…';
    if (!pending) pending = load('records.json').then(rows => {
      records = rows.map(searchable).sort(recentFirst);
      index = indexDisclosures(records);
      render();
    }).catch(() => {
      if (!Object.values(controls).some(node => node.value.trim())) return;
      $('status').textContent = 'The search records could not load. Search again to retry, or open a collection below.';
    }).finally(() => { pending = null; });
    return;
  }
  const rows = active ? records.filter(row => matches(row,state)) : [];
  $('audit').hidden=!rows.length;
  if (!rows.length) {
    $('results').replaceChildren();
    $('more').hidden=true;
    $('status').textContent=active ? 'No matching disclosures in these collections. Try a shorter name or change the filters.' : '';
    return;
  }
  const summary=matchingHistories(rows,index),matched=new Set(rows);
  showAudit(rows,summary);
  const agency=awardRanking(rows),next=$('department');
  next.replaceChildren();
  next.hidden=!agency;
  if(agency){
    const link=element('a','Who supplies '+ownerName(agency.id)+'?');
    link.href=agency.url;
    next.append(link,' Contract Patterns ranks this department’s suppliers by award value, across all programs. Grants and contracts are separate.');
  }
  const entries=individual ? rows : summary.references;
  $('results').replaceChildren(...entries.slice(0,shown).map(entry=>individual?card(entry):historyCard(entry,matched)));
  $('more').hidden=entries.length<=shown;
  $('more').textContent=individual?'Show more records':'Show more references';
  $('jump').textContent='View '+num(rows.length)+(rows.length===1?' match ↓':' matches ↓');
  $('status').textContent=num(rows.length)+' matching disclosure '+(rows.length===1?'row':'rows')+
    '. Showing '+num(Math.min(shown,entries.length))+' of '+num(entries.length)+(individual?(entries.length===1?' row.':' rows.'):(entries.length===1?' reference history.':' reference histories.'))+
    ' Newest matching amendment or start first.';
}
function fromHash() {
  const params = new URLSearchParams(location.hash.slice(1));
  individual=params.get('view')==='rows';
  for (const [k,node] of Object.entries(controls)) node.value = params.get(k) || '';
  shown = 25; render();
}
function update() {
  const params = new URLSearchParams();
  for (const [key,control] of Object.entries(controls)) if (control.value.trim()) params.set(key,control.value.trim());
  if (individual && params.size) params.set('view','rows');
  history.replaceState(null,'',location.pathname + location.search + (params.size ? '#' + params : ''));
  shown = 25; render();
}
for (const node of Object.values(controls)) node.addEventListener('input',update);
$('histories').onclick=()=>{individual=false;update();};
$('individual').onclick=()=>{individual=true;update();};
function jump() {
  const target = $('overview').hidden ? $('status') : $('overview').querySelector('h2');
  target.tabIndex = -1;
  target.focus();
  target.scrollIntoView({block:'start'});
}
$('jump').addEventListener('click',jump);
controls.q.addEventListener('keydown',event => {
  if (event.key === 'Enter' && !event.isComposing) jump();
});
$('more').addEventListener('click',() => {
  const next = shown;
  shown += 25;
  render();
  const heading = $('results').children[next].querySelector('h3');
  heading.tabIndex = -1;
  heading.focus();
});
$('clear').addEventListener('click',() => {history.replaceState(null,'',location.pathname);fromHash();controls.q.focus();});
function openExample(event) {
  const example=event.currentTarget;
  if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  if (location.hash !== example.hash) history.pushState(null,'',example.hash);
  fromHash();
  jump();
}
for (const example of document.querySelectorAll('.examples a, .counts a[href^="#"], .explain a[href^="#"]')) example.addEventListener('click',openExample);
window.addEventListener('hashchange',fromHash);
async function load(file) {
  const response = await fetch('./data/' + file);
  if (!response.ok) throw Error('Snapshot unavailable');
  return response.json();
}
fromHash();
