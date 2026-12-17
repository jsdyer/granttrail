export function fold(value) {
  return String(value ?? '').normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().trim();
}

export function matches(row, { q = '', collection = '', province = '' }) {
  if (collection && row.collection !== collection) return false;
  if (province && (row.country !== 'CA' || row.province !== province)) return false;
  const terms = fold(q).split(/\s+/).filter(Boolean);
  return terms.every(term => row.searchText.includes(term));
}

export function searchable(row) {
  const text = [row.recipient, row.alias, row.city, row.riding, row.program, row.title,
    row.ref, row.number, row.province].filter(Boolean).join(' ');
  return { ...row, searchText: fold(text) };
}

export const locationNames = {
  AB:'Alberta', BC:'British Columbia', MB:'Manitoba', NB:'New Brunswick',
  NL:'Newfoundland and Labrador', NS:'Nova Scotia', NT:'Northwest Territories',
  NU:'Nunavut', ON:'Ontario', PE:'Prince Edward Island', QC:'Quebec', SK:'Saskatchewan', YT:'Yukon'
};

export function recentFirst(a, b) {
  return (b.amended || b.start || '').localeCompare(a.amended || a.start || '') || a.ref.localeCompare(b.ref);
}

export function officialUrl(row) {
  return 'https://search.open.canada.ca/grants/record/' + encodeURIComponent([row.owner,row.ref,'current'].join(','));
}

export function amendmentLabel(row) {
  if (row.version === '0') return 'Original disclosure';
  if (row.version) return 'Amendment ' + row.version;
  return 'Version unspecified';
}

// Keep the publisher's text keys, including leading zeros and punctuation.
const key = (owner, id) => JSON.stringify([owner, id]);
const reference = row => key(row.owner,row.ref);
const agreement = row => key(row.owner,row.number);
const version = row => /^\d+$/.test(row.version) && Number.isSafeInteger(Number(row.version))
  ? Number(row.version) : null;

export function indexDisclosures(records) {
  const histories = new Map(), originals = new Map();
  for (const row of records) {
    const id = reference(row);
    if (!histories.has(id)) histories.set(id,[]);
    histories.get(id).push(row);
    if (row.number && row.version === '0') {
      const number = agreement(row);
      originals.set(number,(originals.get(number) || 0)+1);
    }
  }
  for (const versions of histories.values()) {
    versions.sort((a,b) => (version(a) ?? Infinity) - (version(b) ?? Infinity) ||
      (a.amended || '').localeCompare(b.amended || ''));
  }
  return {histories,originals};
}

// Counts describe matching rows. Version history and reuse checks span the edition.
export function matchingHistories(rows,index) {
  const references = new Map(), numbers = new Map(), reused = new Map();
  let originals = 0, amendments = 0, missing = 0;
  for (const row of rows) {
    if (row.version === '0') originals++;
    else if (version(row) > 0) amendments++;
    if (row.number) numbers.set(agreement(row),row);
    else missing++;
    const id = reference(row);
    if (!references.has(id)) references.set(id,index.histories.get(id));
  }
  for (const [id,row] of numbers) {
    const count = index.originals.get(id);
    if (count > 1) reused.set(id,{owner:row.owner,number:row.number,count});
  }
  return {references:[...references.values()],numbers:numbers.size,originals,amendments,missing,
    unknown:rows.length-originals-amendments,reused:[...reused.values()].sort((a,b)=>b.count-a.count)};
}

function cents(value) {
  if (!/^-?\d+(\.\d{1,2})?$/.test(value)) return null;
  const [whole,fraction=''] = String(value).split('.');
  const n = Number(whole + fraction.padEnd(2,'0'));
  return Number.isSafeInteger(n) ? n : null;
}

export function describeHistory(rows,index) {
  const notices = [];
  const nums = rows.map(version);
  const unique = new Set(nums);
  const original = rows.filter(r=>r.version==='0');
  if (!original.length) notices.push('No original under this reference in the edition.');
  if (unique.size!==rows.length) notices.push('Repeated version. Check the source.');
  if (unique.has(null)) notices.push('Unclear version sequence.');
  if (!unique.has(null) && unique.size!==Math.max(...nums)+1 && original.length) {
    notices.push('Some intermediate versions are absent.');
  }
  for (const field of ['recipient','program','number']) {
    if (new Set(rows.map(row=>row[field])).size>1) {
      notices.push(({recipient:'Recipient name',program:'Program',number:'Agreement number'})[field]+' varies across versions.');
    }
  }
  const numbers = new Set(rows.map(row=>row.number).filter(Boolean));
  for (const number of numbers) {
    const count=index.originals.get(key(rows[0].owner,number));
    if (count>1) notices.push('Agreement '+number+' appears on '+count+' originals at this department.');
  }
  if (rows.some(r=>!r.number)) notices.push('Agreement number missing on one or more rows.');
  let change=null;
  if (original.length===1 && rows.length>1 && unique.size===rows.length && !unique.has(null)) {
    const first=cents(original[0].value),last=cents(rows.at(-1).value);
    if(first!==null && last!==null && Number.isSafeInteger(last-first)) change=(last-first)/100;
    else notices.push('Comparable amounts unavailable.');
  }
  return {notices,change};
}

// Shared agency identifiers come from owner_org. Recipient names cannot
// establish shared identities between a grant disclosure and a CRA account.
export function awardRanking(rows) {
  const id=rows[0]?.owner;
  if(!id || !/^[a-z0-9-]+$/.test(id) || !rows.every(r=>r.owner===id)) return null;
  return {id,url:'https://coolcode.ca/contractpatterns/recipients/#'+new URLSearchParams({buyer:id,rank:'value'})};
}
export function charityLookup(row) {
  const name = row.recipient?.trim();
  if(row.country!=='CA' || !name || name.length>130 || !Object.hasOwn(locationNames,row.province) ||
    !/\p{L}/u.test(name) || /^(?:n\/a|unknown|not disclosed|not available|withheld|individual)$/i.test(name))return '';
  return 'https://coolcode.ca/charityflows/#'+new URLSearchParams({query:name,region:row.province});
}
