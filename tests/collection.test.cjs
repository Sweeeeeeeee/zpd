const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
require('../bench/scanner/collection.js');

test('archived search and theorem compatibility remain distinct on the published collection', () => {
  const page = fs.readFileSync(path.join(__dirname, '../docs/results/index.html'), 'utf8');
  function embedded(id) {
    return JSON.parse(page.match(new RegExp('<script id="' + id + '" type="application/json">([^<]+)</script>'))[1]);
  }
  const domains = embedded('domain-data').domains;
  const records = embedded('record-data');
  const index = ZpdCollection.indexRecords(records,domains);
  const domain = name => domains.find(row => row.id === name);
  const scan = (name, algebra, kind) => ZpdCollection.scanCollection(index, domain(name), algebra, kind)
    .filter(row => row.paths.length);
  assert.equal(index.entries.length, 64);
  assert.equal(index.referenceSize, 20);
  assert.equal(scan('full', 'all', 'merits').length, 19);
  assert.equal(scan('circles', 'all', 'merits').length, 11);
  assert.throws(() => scan('circle_angle_method', 'angles', 'merits'));
  assert.equal(scan('circle_angle_method', 'all', 'tikai').length, 11);
  const allHistoricalPaths = index.entries.flatMap(({traces}) =>
    [...new Map(traces.map(path => [path.run.footprint.signature, path])).values()]);
  assert.equal(allHistoricalPaths.length, 25);
  assert.equal(allHistoricalPaths.filter(path => path.difficulty.groupCount === 1).length, 17);
  assert.equal(allHistoricalPaths.filter(path => path.difficulty.groupCount === 2).length, 8);
  const angleOnly = scan('circle_angle_method', 'angles', 'tikai');
  assert.equal(angleOnly.length, 6);
  assert.ok(angleOnly.every(row => new Set(row.paths.map(p => p.run.footprint.signature)).size === row.paths.length));
  const row = angleOnly.find(r => r.row.id === 'latvia/school/1999-00_50/grade10/p4');
  const profile = ZpdCollection.profile(index, row.paths[0]);
  assert.deepEqual(Object.fromEntries(profile.uses.slice(0,3).map(m => [m.id, m.count])), {r13:4, r72:4, 'AR:angles':2});
  assert.equal(profile.repeats, 8);
  assert.equal(profile.referenceSize, 20);
  assert.deepEqual(row.paths[0].difficulty, {
    themes: [{id:'circle_angle_method',label:'Leņķu metode riņķa līnijā'}],
    outside:[], groupCount:1, algebraCount:1, auxiliaryPoints:1, chain:7, steps:16,
  });
  const limited = ZpdCollection.scanCollection(index, domain('circle_angle_method'), 'angles', 'tikai',
    {groupCount:1,auxiliaryPoints:0,chain:4});
  assert.equal(limited.find(item=>item.row.id===row.row.id).paths.length,0);
  assert.equal(records.filter(item=>item.observed_scores).length,3);
});

test('a shorter chain and a smaller theory repertoire can be competing objectives', () => {
  const a={groupCount:1,algebraCount:1,auxiliaryPoints:0,chain:6};
  const b={groupCount:2,algebraCount:1,auxiliaryPoints:0,chain:3};
  assert.equal(ZpdCollection.dominates(a,b),false);
  assert.equal(ZpdCollection.dominates(b,a),false);
  assert.equal(ZpdCollection.dominates({...a,chain:3},b),true);
  assert.equal(ZpdCollection.dominates(a,{...a,auxiliaryPoints:null}),false);
});
