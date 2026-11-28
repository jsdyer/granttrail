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
