// Scan measured archive records in the browser. The theorem vocabulary and
// parsed footprints are published by the same code as the local search engine.
(() => {
  'use strict';
  function methods(fp) {
    return Object.entries(fp.rules).concat(Object.entries(fp.algebra).map(([id, n]) => ['AR:' + id, n]));
  }

  // The chosen catalogue topics must cover every named rule. Topics overlap.
  // Compare covers by size, then by catalogue breadth and stable IDs.
  function themeCover(domains) {
    const topics = domains.filter(domain => !domain.archived)
      .map(domain => ({id:domain.id, label:domain.label, rules:new Set(domain.rules)}));
    const byRule = new Map();
    for (const topic of topics) for (const rule of topic.rules) {
      if (!byRule.has(rule)) byRule.set(rule, []);
      byRule.get(rule).push(topic);
    }
    const cache = new Map([['',[]]]);
    function cover(rules) {
      const key = rules.join(' ');
      if (cache.has(key)) return cache.get(key);
      const pivot = rules.reduce((least,rule) => byRule.get(rule).length < byRule.get(least).length ? rule : least);
      const options = byRule.get(pivot).map(topic =>
        [topic, ...cover(rules.filter(rule => !topic.rules.has(rule)))]
          .sort((a,b) => a.id.localeCompare(b.id)));
      const width = option => option.reduce((n,topic) => n + topic.rules.size, 0);
      const ids = option => option.map(topic => topic.id).join(' ');
      options.sort((a,b) => a.length-b.length || width(a)-width(b) || ids(a).localeCompare(ids(b)));
      cache.set(key,options[0]);
      return options[0];
    }
    return rules => {
      const known = rules.filter(rule => byRule.has(rule)).sort();
      const outside = rules.filter(rule => !byRule.has(rule)).sort();
      const selected = cover(known).map(({id,label}) => ({id,label}));
      return {themes:selected, outside, groupCount:selected.length + outside.length};
    };
  }

  function makeDifficultyProfile(domains) {
    const cover = themeCover(domains);
    return (footprint, level) => {
      const grouping = cover(Object.keys(footprint.rules));
      return {...grouping, algebraCount:Object.keys(footprint.algebra).length,
        auxiliaryPoints:level === 1 ? 0 : level === 2 ? 1 : null,
        chain:footprint.chain, steps:footprint.steps};
    };
  }

  const criteria = ['groupCount','algebraCount','auxiliaryPoints','chain'];
  function dominates(a,b) {
    if (!criteria.every(key => Number.isInteger(a[key]) && Number.isInteger(b[key]))) return false;
    return criteria.every(key => a[key] <= b[key]) && criteria.some(key => a[key] < b[key]);
  }
  function within(profile, limits) {
    return Object.entries(limits).every(([key,max]) =>
      Number.isInteger(profile[key]) && profile[key] <= max);
  }

  function indexRecords(records, domains = []) {
    const frequency = new Map(), entries = [];
    const difficulty = makeDifficultyProfile(domains);
    let referenceSize = 0;
    for (const row of records) {
      if (row.invalid_input) continue;
      const seen = new Set(), traces = [];
      for (const [config, run] of Object.entries(row.runs)) {
        if (run.footprint?.status !== 'parsed') continue;
        const uses = methods(run.footprint);
        uses.forEach(([id]) => seen.add(id));
        traces.push({config, run, uses, difficulty:difficulty(run.footprint,run.level),
          repertoire:uses.map(([id]) => id).sort().join('/')});
      }
      if (traces.length) referenceSize++;
      seen.forEach(id => frequency.set(id, (frequency.get(id) || 0) + 1));
      entries.push({row, traces});
    }
    return {entries, frequency, referenceSize};
  }
  function scanCollection(index, domain, algebra, kind, limits = {}) {
    const allowed = new Set(domain.rules);
    const setting = domain.id + (algebra === 'none' ? '_no_ar' : '') + '-';
    const measured = domain.archived && (algebra === 'all' || algebra === 'none');
    if (kind === 'merits' && !measured) throw Error('Šai kombinācijai nav sākotnējā eksperimenta mērījuma.');
    return index.entries.map(({row, traces}) => {
      const byPrint = new Map();
      for (const entry of traces) {
        const {config, run} = entry;
        const fp = run.footprint;
        if (!within(entry.difficulty,limits)) continue;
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
      const candidates = [...byPrint.values()];
      const paths = candidates.map(path => ({...path, pareto:
        criteria.every(key => Number.isInteger(path.difficulty[key]))
          ? candidates.every(other => !dominates(other.difficulty,path.difficulty)) : null}));
      paths.sort((a,b) => Number(b.pareto)-Number(a.pareto) ||
        a.difficulty.groupCount-b.difficulty.groupCount ||
        a.difficulty.chain-b.difficulty.chain || a.config.localeCompare(b.config));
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
  globalThis.ZpdCollection = Object.freeze({indexRecords, scanCollection, profile, methods, dominates, makeDifficultyProfile});
})();
