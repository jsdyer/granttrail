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
