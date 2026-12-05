// Scan measured archive records in the browser. The theorem vocabulary and
// parsed footprints are published by the same code as the local search engine.
(() => {
  'use strict';
  function methods(fp) {
    return Object.entries(fp.rules).concat(Object.entries(fp.algebra).map(([id, n]) => ['AR:' + id, n]));
  }
  function indexRecords(records) {
    const frequency = new Map(), entries = [];
    let referenceSize = 0;
    for (const row of records) {
      if (row.invalid_input) continue;
      const seen = new Set(), traces = [];
      for (const [config, run] of Object.entries(row.runs)) {
        if (run.footprint?.status !== 'parsed') continue;
        const uses = methods(run.footprint);
        uses.forEach(([id]) => seen.add(id));
        traces.push({config, run, uses, repertoire:uses.map(([id]) => id).sort().join('/')});
      }
      if (traces.length) referenceSize++;
      seen.forEach(id => frequency.set(id, (frequency.get(id) || 0) + 1));
      entries.push({row, traces});
    }
    return {entries, frequency, referenceSize};
  }
  function scanCollection(index, domain, algebra, kind) {
    const allowed = new Set(domain.rules);
    const setting = domain.id + (algebra === 'none' ? '_no_ar' : '') + '-';
    const measured = domain.archived && (algebra === 'all' || algebra === 'none');
    if (kind === 'merits' && !measured) throw Error('Šai kombinācijai nav sākotnējā eksperimenta mērījuma.');
    return index.entries.map(({row, traces}) => {
      const byPrint = new Map();
      for (const entry of traces) {
        const {config, run} = entry;
        const fp = run.footprint;
        if (kind === 'merits') {
          if (!config.startsWith(setting)) continue;
        } else {
          if (Object.keys(fp.algebra).some(id => algebra !== 'all' && id !== algebra)) continue;
          const rules = Object.keys(fp.rules);
          if (kind === 'izmanto' && !rules.some(id => allowed.has(id))) continue;
          if (kind === 'tikai' && !rules.every(id => allowed.has(id))) continue;
        }
        // Identical archived transcripts can occur under multiple policies.
        const group = byPrint.get(fp.signature);
        if (group) group.configs.push(config);
        else byPrint.set(fp.signature, {...entry, configs:[config]});
      }
      const paths = [...byPrint.values()].sort((a,b) =>
        (a.run.level ?? 99) - (b.run.level ?? 99) || a.run.footprint.steps - b.run.footprint.steps ||
        a.config.localeCompare(b.config));
      return {row, paths, hasTrace:traces.length>0, repertoireCount:new Set(paths.map(p=>p.repertoire)).size};
    });
  }
  function profile(index, path) {
    const uses = path.uses.map(([id,count]) => ({id, count, cases:index.frequency.get(id)}));
    uses.sort((a,b) => b.count-a.count || a.id.localeCompare(b.id));
    const total = uses.reduce((n,r) => n+r.count,0);
    const rarest = uses.reduce((least,r) => !least || r.cases < least.cases ? r : least, null);
    return {uses,total,repeats:total-uses.length,rarest,referenceSize:index.referenceSize};
  }
  globalThis.ZpdCollection = Object.freeze({indexRecords, scanCollection, profile, methods});
})();
