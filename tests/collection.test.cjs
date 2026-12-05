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
  const index = ZpdCollection.indexRecords(records);
  const domain = name => domains.find(row => row.id === name);
  const scan = (name, algebra, kind) => ZpdCollection.scanCollection(index, domain(name), algebra, kind)
    .filter(row => row.paths.length);
  assert.equal(index.entries.length, 64);
  assert.equal(index.referenceSize, 20);
  assert.equal(scan('full', 'all', 'merits').length, 19);
  assert.equal(scan('circles', 'all', 'merits').length, 11);
  assert.throws(() => scan('circle_angle_method', 'angles', 'merits'));
  assert.equal(scan('circle_angle_method', 'all', 'tikai').length, 11);
  const angleOnly = scan('circle_angle_method', 'angles', 'tikai');
  assert.equal(angleOnly.length, 6);
  assert.ok(angleOnly.every(row => new Set(row.paths.map(p => p.run.footprint.signature)).size === row.paths.length));
  const row = angleOnly.find(r => r.row.id === 'latvia/school/1999-00_50/grade10/p4');
  const profile = ZpdCollection.profile(index, row.paths[0]);
  assert.deepEqual(Object.fromEntries(profile.uses.slice(0,3).map(m => [m.id, m.count])), {r13:4, r72:4, 'AR:angles':2});
  assert.equal(profile.repeats, 8);
  assert.equal(profile.referenceSize, 20);
});
