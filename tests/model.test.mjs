import test from 'node:test';
import assert from 'node:assert/strict';
import {searchable,matches,officialUrl,recentFirst,amendmentLabel} from '../web/model.mjs';

const record = searchable({owner:'test',ref:'AB/23',recipient:'Centre de Québec',city:'Montréal',
  collection:'custom',country:'CA',province:'QC',version:'2',amended:'2022-03-01',start:'2020-01-01'});
test('search accepts accents, multiple fields and collections beyond the defaults',()=>{
  assert.ok(matches(record,{q:'Quebec montreal',collection:'custom',province:'QC'}));
  assert.ok(!matches(record,{q:'Quebec',province:'ON'}));
  assert.ok(!matches({...record,country:'US'},{province:'QC'}));
});
test('amendments sort by their declared date and retain their own value',()=>{
  assert.ok(recentFirst(record,{start:'2021-01-01',ref:'Z'})<0);
  assert.equal(amendmentLabel(record),'Amendment 2');
  assert.equal(amendmentLabel({...record,version:'0'}),'Original disclosure');
  assert.equal(amendmentLabel({}),'Version unspecified');
  assert.equal(officialUrl(record),'https://search.open.canada.ca/grants/record/test%2CAB%2F23%2Ccurrent');
});

import {indexDisclosures,matchingHistories,describeHistory} from '../web/model.mjs';

const original={owner:'newdept',ref:'01',number:'003',version:'0',value:'401500.00',recipient:'Example'};
const amendment={...original,version:'3',value:'4603000'};
test('link amendments only by publisher and reference, warn even when reuse falls outside filters',()=>{
  const rows=[amendment,original,...['02','03','04'].map(ref=>({...original,ref})),
    {...original,owner:'other'}, {...original,ref:'05',number:'3'}];
  const index=indexDisclosures(rows);
  const filtered=matchingHistories([amendment],index);
  assert.equal(filtered.amendments,1);
  assert.equal(filtered.originals,0);
  assert.deepEqual(filtered.reused,[{owner:'newdept',number:'003',count:4}]);
  assert.deepEqual(filtered.references,[[original,amendment]]);
  const {notices,change}=describeHistory(filtered.references[0],index);
  assert.equal(change,4201500);
  assert.ok(notices.some(n=>n.includes('intermediate')));
  const whole=matchingHistories(rows,index);
  assert.equal(whole.numbers,3);
  assert.equal(whole.references.length,6);
});

test('blank numbers do not constitute reuse and ambiguous histories never calculate a change',()=>{
  for (const versions of [[amendment],[original,original,amendment],[original,{...amendment,value:''}],
    [original,amendment,{...amendment,version:'?'}]]) {
    const rows=versions.map(r=>({...r,number:undefined}));
    const index=indexDisclosures(rows);
    const totals=matchingHistories(rows,index);
    assert.equal(totals.missing,rows.length);
    assert.equal(totals.numbers,0);
    assert.deepEqual(totals.reused,[]);
    assert.equal(describeHistory(totals.references[0],index).change,null);
  }
});
test('numeric order, cents, decreases and zero changes',()=>{
  for (const [value,change] of [['0',-12.12],['12.12',0],['12.13',0.01]]) {
    const rows=[{...original,version:'10',value},{...original,version:'2'},{...original,value:'12.12'}];
    const index=indexDisclosures(rows);
    const [history]=matchingHistories(rows,index).references;
    assert.deepEqual(history.map(r=>r.version),['0','2','10']);
    assert.equal(describeHistory(history,index).change,change);
  }
});

import {awardRanking,charityLookup} from '../web/model.mjs';
test('Only single-agency results can lead to that buyer and charity searches require Canadian location',()=>{
  assert.equal(awardRanking([{owner:'pch'},{owner:'pch'}]).url,'https://coolcode.ca/contractpatterns/recipients/#buyer=pch&rank=value');
  assert.equal(awardRanking([{owner:'pch'},{owner:'cannor'}]),null);
  assert.equal(awardRanking([]),null);
  const row={recipient:'Fonds #1 & arts + culture',province:'QC',country:'CA'};
  const url=new URL(charityLookup(row));
  assert.equal(url.search,'');
  assert.deepEqual(Object.fromEntries(new URLSearchParams(url.hash.slice(1))),{query:row.recipient,region:'QC'});
  for(const fields of [{country:'US'},{province:'ON | QC'},{recipient:'N/A'},{recipient:'x'.repeat(131)}]){
    assert.equal(charityLookup({...row,...fields}),'');
  }
});
