(() => {
  'use strict';
  const el = id => document.getElementById(id);
  const captions = {
    given:
        'The tick marks show the equal sides AB and DE. Since these sides are also parallel, they form opposite sides of parallelogram ABDE.',
    triangles:
        'ABDE is a parallelogram, so AE = BD. The parallel sides give two matching angles in triangles AEF and DBC.',
    goal: 'The two triangles are congruent. Their corresponding sides give AF = CD and BC = EF.'
  };
  for (const button of el('hexagon').querySelectorAll('button')) {
    button.onclick = () => {
      el('hexagon').dataset.step = button.dataset.step;
      for (const item of el('hexagon').querySelectorAll('button'))
        item.setAttribute('aria-pressed', item === button);
      el('hex-caption').textContent = captions[button.dataset.step];
    };
  }

  const records = JSON.parse(el('record-data').textContent);
  const examples = [
    [
      'Quadrilateral midpoints',
      'a b c d = quadrangle a b c d;\ne = midpoint e a b;\nf = midpoint f b c;\ng = midpoint g c d;\nh = midpoint h d a\n? para e f g h'
    ],
    ['Triangle midline', 'a b c = triangle a b c;\nm = midpoint m a b;\nn = midpoint n a c\n? para m n b c'],
    ['Two halves of a segment', 'a b = segment a b;\nm = midpoint m a b\n? cong a m m b'],
    ['A claim that fails', 'a b c = triangle a b c;\nm = midpoint m a b\n? coll a m c'],
    ['Equal sides on one drawing', 'a b c = triangle a b c ? cong a b a c']
  ];
  const searchExamples = [
    ['Equal radii of a circumcircle', 'p q r = triangle p q r;\nt = circle t p q r\n? cong t p t r'],
    ['Perpendicular foot', 'p q r = triangle p q r;\ns = foot s p q r\n? perp p s q r'],
    examples[1],
    examples[3]
  ];
  const startRecord = 'latvia/school/1999-00_50/grade10/p4';
  const initialShapes = {free: 1, segment: 2, triangle: 3, quadrangle: 4};
  const arities = {para: 4, cong: 4, coll: 3, midp: 3};
  const cap = name => name.toUpperCase();
  const segment = (a, b) => cap(a) + cap(b);
  function goalLabel(type, names) {
    const [a, b, c, d] = names;
    if (type === 'para' || type === 'cong')
      return segment(a, b) + (type === 'para' ? ' ∥ ' : ' = ') + segment(c, d);
    if (type === 'coll')
      return names.map(cap).join(', ') + ' collinear';
    return cap(a) + ' is the midpoint of ' + segment(b, c);
  }

  // Each free point is an independent vector. A common power-of-two denominator
  // makes all midpoint operations exact, even for nested constructions.
  function analyze(input) {
    if (input.length > 5000)
      throw Error('Use a construction under 5,000 characters.');
    const parts = input.trim().toLowerCase().split('?');
    if (parts.length !== 2 || !parts[0] || !parts[1].trim())
      throw Error('Separate the construction from one goal with a question mark (?).');
    const clauses = parts[0].split(';').map(s => s.trim()).filter(Boolean);
    if (clauses.length > 64)
      throw Error('Use at most 64 construction clauses.');
    const points = new Map(), free = [], edges = [], trace = [];
    const unit = 1n << BigInt(clauses.length);
    for (const clause of clauses) {
      const sides = clause.split('=').map(s => s.trim());
      if (sides.length !== 2 || !sides[0] || !sides[1])
        throw Error('Expected “point = construction” in: ' + clause);
      const names = sides[0].split(/\s+/), [op, ...args] = sides[1].split(/\s+/);
      for (const n of names) {
        if (!/^[a-z][a-z0-9_]{0,11}$/.test(n) || points.has(n) || names.filter(x => x === n).length > 1)
          throw Error(
              'Each point needs a unique name of up to 12 letters, digits or underscores, starting with a letter.');
      }
      if (Object.hasOwn(initialShapes, op)) {
        if (names.length !== initialShapes[op] || names.join(' ') !== args.join(' '))
          throw Error('List the same ' + initialShapes[op] + ' point names on both sides of ' + op + '.');
        for (const n of names) {
          points.set(n, new Map([[n, unit]]));
          free.push(n);
        }
        if (names.length > 1) {
          for (let i = 1; i < names.length; i++)
            edges.push([names[i - 1], names[i], 'given']);
          if (names.length > 2)
            edges.push([names.at(-1), names[0], 'given']);
        }
      } else if (op === 'midpoint') {
        const [n, a, b] = args;
        if (names.length !== 1 || args.length !== 3 || names[0] !== n || !points.has(a) || !points.has(b) ||
            a === b)
          throw Error('A midpoint needs two distinct, previously defined endpoints.');
        const v =
            new Map(free.map(k => [k, ((points.get(a).get(k) || 0n) + (points.get(b).get(k) || 0n)) / 2n]));
        points.set(n, v);
        edges.push([a, n, 'built'], [n, b, 'built']);
        trace.push(cap(n) + ' = (' + cap(a) + ' + ' + cap(b) + ') / 2');
      } else
        throw Error(
            '“' + op + '” is outside the midpoint checker. Use DD-AR search for Newclid constructions.');
    }
    const [type, ...args] = parts[1].trim().split(/\s+/);
    if (!Object.hasOwn(arities, type) || args.length !== arities[type])
      throw Error('Use one goal: para a b c d, cong a b c d, coll a b c, or midp m a b.');
    for (const n of args)
      if (!points.has(n))
        throw Error('The goal uses an undefined point: ' + n + '.');
    function diff(a, b) {
      return free.map(k => (points.get(b).get(k) || 0n) - (points.get(a).get(k) || 0n));
    }
    const [a, b, c, d] = args;
    const u = diff(a, b), v = d ? diff(c, d) : diff(a, c);
    if (!u.some(Boolean) || !v.some(Boolean))
      throw Error('The goal uses a segment with identical endpoints.');
    let proved, rule;
    if (type === 'para' || type === 'coll') {
      const pivot = u.findIndex(x => x !== 0n);
      proved = u.every((x, i) => x * v[pivot] === v[i] * u[pivot]);
      rule = 'The two direction vectors are proportional.';
    } else if (type === 'cong') {
      proved = u.every((x, i) => x === v[i]) || u.every((x, i) => x === -v[i]);
      rule = 'The segment vectors agree up to sign, so their lengths are equal.';
    } else {
      proved = u.every((x, i) => x === -v[i]);
      rule = 'The two endpoint vectors from the claimed midpoint are opposites.';
    }
    const describe = vec => vec.map((x, i) => x === 0n ? '' : String(x) + '·' + cap(free[i]))
                                .filter(Boolean)
                                .join(' + ')
                                .replaceAll('+ -', '− ') ||
        '0';
    trace.push(
        '', 'After substitution (common denominator ' + unit + '):',
        segment(a, b) + ' = (' + describe(u) + ') / ' + unit,
        (d ? segment(c, d) : segment(a, c)) + ' = (' + describe(v) + ') / ' + unit, '',
        proved ?
            rule :
            'The coefficient identity fails.');
    if (d)
      edges.push([a, b, 'goal'], [c, d, 'goal']);
    else
      edges.push([a, b, 'goal'], [a, c, 'goal']);
    const base = free.map((n, i) => {
      const theta = -Math.PI * .83 + i * 2 * Math.PI / free.length;
      return [Math.cos(theta) * (1 + .09 * (i % 2)), Math.sin(theta) * .72 + .05 * (i % 3)];
    });
    const coords = [...points.entries()].map(
        ([n, v]) =>
            [n,
             ...[0, 1].map(
                 j => free.reduce((z, k, i) => z + Number(v.get(k) || 0n) / Number(unit) * base[i][j], 0)),
             !free.includes(n)]);
    return {proved, goal: goalLabel(type, args), trace: trace.join('\n'), coords, edges, free: free.length};
  }

  const svg = el('drawing'), ns = 'http://www.w3.org/2000/svg';
  let lastFigure = null, mode = null, frames = [];
  let revision = 0, searchActive = false, serviceAvailable = false, serviceCheck = null;
  const drafts = new Map();
  function draw(coords = [], edges = [], empty = 'No coordinates were saved for this run.', activePoints = []) {
    lastFigure = [coords, edges, empty, activePoints];
    svg.replaceChildren();
    el('empty-figure').hidden = !!coords.length;
    el('empty-figure').textContent = empty;
    el('point-count').textContent = coords.length ? coords.length + ' points' : '';
    svg.setAttribute(
        'aria-label',
        coords.length ? 'Construction with points ' + coords.map(p => cap(p[0])).join(', ') : empty);
    if (!coords.length)
      return;
    const xs = coords.map(p => p[1]), ys = coords.map(p => p[2]);
    const positions = new Map(coords.map(([name, x, y]) => [name, [x, y]]));
    for (const [center, rim, kind] of edges) {
      if (kind !== 'circle' || !positions.has(center) || !positions.has(rim)) continue;
      const [x, y] = positions.get(center), [a, b] = positions.get(rim);
      const radius = Math.hypot(a-x, b-y);
      xs.push(x-radius, x+radius);
      ys.push(y-radius, y+radius);
    }
    const loX = Math.min(...xs), hiX = Math.max(...xs), loY = Math.min(...ys), hiY = Math.max(...ys);
    const scale = Math.min(490 / Math.max(.0001, hiX - loX), 245 / Math.max(.0001, hiY - loY));
    const available = new Map(coords.map(
        ([
          n, x, y, constructed
        ]) => [n, [310 + (x - (loX + hiX) / 2) * scale, 175 - (y - (loY + hiY) / 2) * scale, constructed]]));
    function node(tag, attr, label) {
      const n = document.createElementNS(ns, tag);
      for (const [k, v] of Object.entries(attr))
        n.setAttribute(k, v);
      if (label)
        n.textContent = label;
      svg.appendChild(n);
    }
    for (const [a, b, kind] of edges) {
      if (!available.has(a) || !available.has(b))
        continue;
      const [x, y] = available.get(a), [xx, yy] = available.get(b);
      if (kind === 'circle') node('circle', {cx:x, cy:y, r:Math.hypot(xx-x, yy-y), class:'construction-circle'});
      else node('line', {x1: x, y1: y, x2: xx, y2: yy, class: 'edge-' + kind});
    }
    for (const [n, [x, y, built]] of available) {
      if (activePoints.includes(n))
        node('circle', {cx: x, cy: y, r: 10, class: 'step-halo'});
      node('circle', {cx: x, cy: y, r: 5, class: built ? 'dot-built' : 'dot-given'});
      if (el('labels').checked)
        node(
            'text', {
              x: x + (x < 310 ? -10 : 10),
              y: y + (y < 175 ? -10 : 19),
              'text-anchor': x < 310 ? 'end' : 'start'
            },
            cap(n));
    }
  }
  function readings(entries) {
    el('readings').replaceChildren();
    for (const [label, value] of entries) {
      const box = document.createElement('div'), k = document.createElement('span'),
            v = document.createElement('strong');
      k.className = 'small-label';
      k.textContent = label;
      v.textContent = value;
      box.append(k, v);
      el('readings').appendChild(box);
    }
  }
  function state(value, kind, hasTrace = false) {
    frames = [];
    el('proof-viewer').hidden = true;
    const s = el('scan-state');
    s.textContent = value;
    s.dataset.kind = kind;
    el('transcript').hidden = !hasTrace;
  }
  function inspectRecord() {
    const row = records.find(x => x.id === el('example').value);
    const cfg = el('rules').value + (el('use-ar').checked ? '' : '_no_ar') + '-' + el('policy').value;
    const r = row.runs[cfg], proof = r.proof || '';
    const names = {
      proved: 'Recorded transcript',
      resource_limit: 'Resource limit',
      errors: 'Engine error',
      other_unproved: 'No proof found'
    };
    state(names[r.outcome], 'neutral', true);
    el('goal-text').textContent = row.input.split('?').at(-1).trim();
    const aux = (r.aux || []).flatMap(a => a.clauses || []);
    el('result-text').textContent = aux.length ?
        'Recorded auxiliary construction: ' + aux.join('; ') :
        r.reason || 'The solver returned a transcript using the given construction.';
    el('trace-title').textContent = proof ? 'Recorded proof transcript' : 'Recorded input and outcome';
    el('trace').textContent = row.input + '\n\n' + (proof || r.reason || names[r.outcome]);
    readings([['Solver time', r.seconds + ' s'], ['Peak memory', r.memory + ' MiB']]);
    drawTranscript(row.input, proof, aux);
  }
  function drawTranscript(input, proof, aux, originalFigure) {
    // In Newclid's Point.__str__, each suffix letter or underscore is escaped
    // with an underscore. Suffix digits are printed as Unicode subscripts.
    const rawName = printed => printed.replace(/_(.)|[₀-₉]/gu,
        (token, letter) => letter ?? String('₀₁₂₃₄₅₆₇₈₉'.indexOf(token))).toLowerCase();
    const printedPoints = [...proof.matchAll(/^- ([^\s(]+)\((-?[\d.]+),\s*(-?[\d.]+)\)/gm)];
    const coords = printedPoints.length ? printedPoints.map(
        m => [rawName(m[1]), Number(m[2]), Number(m[3]), false]) :
        (originalFigure || []).map(([name, x, y]) => [name, x, y, false]);
    const edges = [];
    const auxiliary = new Set(aux.flatMap(clause => clause.toLowerCase().split('=')[0].trim().split(/\s+/)));
    const built = new Set(auxiliary);
    const [setup, goals] = input.toLowerCase().split('?');
    const original = setup.split(';');
    let originalEdgeCount = 0;
    for (const [index, clause] of [...original, ...aux.map(c => c.toLowerCase())].entries()) {
      const [lhs, rhs] = clause.split('=').map(x => x.trim());
      if (!lhs || !rhs)
        continue;
      const pts = lhs.split(/\s+/);
      if (pts.length === 1 && rhs.split(/\s+/)[0] !== 'free') built.add(pts[0]);
      if (pts.length >= 3 && /triangle|quadrangle|parallelogram|square|trapezoid/.test(rhs)) {
        pts.forEach((n, i) => edges.push([n, pts[(i + 1) % pts.length], 'given']));
      }
      for (const call of rhs.split(',')) {
        const [op, x, a, b, c] = call.trim().split(/\s+/);
        if (op === 'segment') edges.push([x, a, 'given']);
        if (op === 'midpoint') edges.push([a, x, 'built'], [x, b, 'built']);
        if (op === 'foot') edges.push([a, x, 'built'], [b, c, 'given']);
        if (op === 'circle') edges.push([x, a, 'circle']);
        if (op === 'on_line') edges.push([a, b, 'given'], [x, a, 'built']);
      }
      if (index < original.length) originalEdgeCount = edges.length;
    }
    for (const line of goals.split(';')) {
      const [op, ...points] = line.trim().split(/\s+/);
      if (['cong', 'para', 'perp', 'eqangle', 'eqratio'].includes(op)) {
        for (let i = 1; i < points.length; i += 2) edges.push([points[i - 1], points[i], 'goal']);
      } else if (['coll', 'midp'].includes(op)) {
        edges.push([points[0], points[1], 'goal'], [points[0], points[2], 'goal']);
      }
    }
    coords.forEach(p => p[3] = built.has(p[0]));
    draw(coords, edges, 'This run returned no diagram coordinates.');
    if (!coords.length || !proof.includes('# Proof:')) return;
    const body = proof.split('# Proof:')[1].split('# Appendix:')[0];
    const steps = [...body.matchAll(/^\s*(\d+)\.\s*\|\s*(.*?)\s*=\((.*?)\)>\s*(.+)$/gm)];
    if (!steps.length && !auxiliary.size) return;
    const names = new Map(printedPoints.map(m => [m[1], rawName(m[1])]));
    const baseEdges = edges.filter(e => e[2] !== 'goal');
    const originalCoords = originalFigure?.length ? originalFigure.map(([n,x,y]) => [n,x,y,built.has(n)]) :
        coords.filter(p => !auxiliary.has(p[0]));
    frames = [{label:'Original figure', coords:originalCoords,
      edges:[...edges.slice(0, originalEdgeCount), ...edges.filter(e => e[2] === 'goal')],
      active:[], caption:'Input construction\n' + setup.trim()}];
    if (auxiliary.size) frames.push({label:'Added construction', coords, edges, active:[...auxiliary],
      caption:aux.join('\n')});
    for (const [, number, premises, rule, conclusion] of steps) {
      const active = new Set(), stepEdges = [];
      // Geometry objects concatenate printed point names (e.g. AB, A₁B).
      // Ignore reference numbers, rule names and ordinary English words.
      const facts = (premises + ' ' + conclusion).replace(/\[[^\]]*\]/g, '');
      for (const block of facts.match(/[A-Za-z_₀-₉]+/gu) || []) {
        const tokens = block.match(/[A-Z](?:_.|[₀-₉])*/gu) || [];
        if (tokens.join('') !== block || !tokens.every(n => names.has(n))) continue;
        const ids = tokens.map(n => names.get(n));
        ids.forEach(n => active.add(n));
        if (ids.length === 2) stepEdges.push([...ids, 'step']);
      }
      frames.push({label:'Step ' + number + ' · ' + rule, coords, edges:[...baseEdges, ...stepEdges],
        active:[...active], caption:premises + '\n' + rule + ' ⇒ ' + conclusion});
    }
    openFrames('Explore the transcript');
  }

  function openFrames(label) {
    const selector = el('proof-frame');
    selector.labels[0].textContent = label;
    selector.replaceChildren(...frames.map((frame, i) => new Option(frame.label, String(i))));
    el('proof-viewer').hidden = false;
    displayFrame(0);
  }

  function displayFrame(index) {
    const frame = frames[index];
    if (!frame) return;
    el('proof-frame').selectedIndex = index;
    el('previous-frame').disabled = index === 0;
    el('next-frame').disabled = index === frames.length - 1;
    el('frame-caption').textContent = frame.caption;
    draw(frame.coords, frame.edges, '', frame.active);
  }
  el('proof-frame').onchange = e => displayFrame(e.target.selectedIndex);
  el('previous-frame').onclick = () => displayFrame(el('proof-frame').selectedIndex - 1);
  el('next-frame').onclick = () => displayFrame(el('proof-frame').selectedIndex + 1);
  function checkMidpoints() {
    const input = el('construction-input').value;
    const calculation = analyze(input);
    const certificate = ZpdAffine.verify(input);
    if (certificate.proved !== calculation.proved)
      throw Error('The two exact calculations disagree. This goal requires review.');
    const refuted = certificate.status === 'counterexample';
    state(certificate.proved ? 'Verified' : refuted ? 'Counterexample' : 'Inconclusive',
          certificate.proved ? 'pass' : 'neutral', true);
    el('goal-text').textContent = calculation.goal;
    el('result-text').textContent = certificate.proved ?
        'Two exact calculations verify this identity. ' + certificate.assumptions :
        refuted ? 'The figure shows a construction where the stated goal fails. ' + certificate.assumptions :
                  'The check produced no verified counterexample. ' + certificate.assumptions;
    el('trace-title').textContent = refuted ? 'Counterexample coordinates and calculation' : 'Exact calculation and assumptions';
    el('trace').textContent = [input, calculation.trace, certificate.trace].join('\n\n');
    readings([['Free points', calculation.free], ['Midpoints', calculation.coords.length - calculation.free]]);
    const coords = refuted ? certificate.witness.coords : calculation.coords, edges = calculation.edges;
    frames = [{label:'Full construction', coords, edges, active:[], caption:calculation.goal}];
    const visible = new Set();
    for (const clause of input.toLowerCase().split('?')[0].split(';').filter(s => s.trim())) {
      const [lhs, rhs] = clause.split('=').map(s => s.trim());
      const points = lhs.split(/\s+/);
      points.forEach(n => visible.add(n));
      frames.push({label:rhs.split(/\s+/)[0] + ' · ' + points.map(cap).join(', '),
        coords:coords.filter(([n]) => visible.has(n)), edges:edges.filter(e => e[2] !== 'goal'),
        active:rhs.split(/\s+/).slice(1), caption:clause.trim()});
    }
    frames.push({label:refuted ? 'Counterexample' : 'Goal calculation', coords, edges,
      active:certificate.goal.split(' ').slice(1),
      caption:refuted ? certificate.witness.residual : calculation.trace.split('\n').at(-1)});
    if (certificate.matchingDrawing) {
      frames.push({label:'Second drawing · goal holds', coords:certificate.matchingDrawing.coords, edges,
        active:certificate.goal.split(' ').slice(1), caption:'Same construction. ' + certificate.matchingDrawing.residual});
    }
    openFrames('Explore the calculation');
  }

  const searchLabels = {
    transcript: 'Transcript returned',
    goal_without_transcript: 'Goal reached, proof unavailable',
    resource_limit: 'Resource limit',
    saturated: 'Deduction exhausted',
    search_exhausted: 'Search exhausted',
    construction_failed: 'Construction failed',
    engine_error: 'Engine error'
  };

  function ruleCounts(counts) {
    if (counts == null) return 'Unavailable';
    return Object.entries(counts).map(([rule, count]) => rule + ' × ' + count).join(', ') || 'None recorded';
  }
  function showSearchResult(r) {
    if (!Object.hasOwn(searchLabels, r.status))
      throw Error('The local server returned an unknown search outcome.');
    const aux = (r.aux || []).flatMap(a => a.clauses);
    const limits = r.limits;
    const policy = r.policy === 'deduction' ? 'Deduction only' : 'Deduction + one auxiliary point';
    const parts = [
      'Input\n' + r.input, 'Goal\n' + r.goal, 'Outcome\n' + r.reason,
      'Policy\n' + policy + ', rule set ' + r.rule_set + ', algebraic reasoning ' + (r.ar ? 'on' : 'off') + '. Up to ' + limits.max_depth +
        ' auxiliary points, ' + limits.max_ddar_calls + ' deduction calls, ' + limits.time_s +
        ' s for search, ' + limits.load_s + ' s for loading, ' + limits.cpu_s + ' CPU s, ' +
        limits.memory_mb + ' MiB.',
      'Rules in the transcript\n' + ruleCounts(r.rules_in_proof),
      'Rules fired in the reported deduction run\n' + ruleCounts(r.rules_fired),
      'Added constructions in returned solution\n' + (aux.join('; ') || 'None recorded'),
    ];
    if (Number.isFinite(r.ddar_calls)) parts.push('Deduction calls used\n' + r.ddar_calls);
    if (r.proof) parts.push('Solver transcript\n' + r.proof);
    const certificate = r.goal_certificate;
    const checked = certificate?.status === 'verified';
    if (checked) {
      parts.push(['Independent proof of the input goal', certificate.method, ...certificate.assumptions,
          ...(certificate.parameters ? ['Free real parameters: ' + (certificate.parameters.join(', ') || 'none')] : []),
          ...certificate.steps, certificate.goal, certificate.criterion + ' = ' + certificate.residuals.join(', ')
        ].join('\n'));
    } else if (certificate) {
      parts.push('Independent goal check\n' + certificate.reason);
    }
    if (r.transcript_check) {
      parts.push('Independent step replay\n' + (r.independently_verified ?
          r.transcript_check.steps.map(s => 'Step ' + s.step + ' · ' + s.rule + ' from [' + s.premise + '] ⇒ ' + s.conclusion)
            .concat(['Goal follows from ' + r.transcript_check.goal_reference]).join('\n') : r.transcript_check.reason));
    }
    const outcome = r.independently_verified ? (r.within_easy_limits ? 'Solved · easy under selected limits' : 'Solved') :
        searchLabels[r.status];
    state(outcome, r.independently_verified ? 'pass' : 'neutral', true);
    el('goal-text').textContent = r.goal;
    el('result-text').textContent = r.independently_verified ?
        'Each numbered deduction and the input goal passed independent checks.' : checked ?
        'An independent proof verifies the input goal on nondegenerate figures. ' +
        (r.proof ? 'The solver transcript is available separately.' : r.reason) : r.status === 'transcript' ?
        'Newclid returned a deduction transcript. Its steps still require independent verification.' : r.reason;
    el('trace-title').textContent = checked ? 'Independent proof and search record' :
        r.proof ? 'Input, rules and solver transcript' : 'Input, rules and stopping reason';
    el('trace').textContent = parts.join('\n\n');
    const measurements = [];
    if (Number.isFinite(r.wall_time)) measurements.push(['Solver time', r.wall_time.toFixed(2) + ' s']);
    if (Number.isFinite(r.peak_memory_mb)) measurements.push(['Peak memory', Math.round(r.peak_memory_mb) + ' MiB']);
    readings(measurements);
    drawTranscript(r.input, r.proof || '', aux, r.original_figure);
  }
  function updateSearchControls() {
    if (mode !== 'engine') return;
    el('scan').disabled = searchActive || !serviceAvailable;
    el('engine-start').hidden = serviceAvailable || !!serviceCheck;
    el('engine-service').textContent = serviceAvailable ?
        (searchActive && el('scan-state').textContent === 'Ready' ? 'The previous search is finishing.' : '') :
        serviceCheck ? 'Checking for the local solver…' : 'DD-AR requires the local scanner server.';
  }
  async function checkService() {
    if (!serviceCheck && !serviceAvailable && ['http:', 'https:'].includes(location.protocol)) {
      serviceCheck = (async () => {
        try {
          const response = await fetch('/api/scanner-info', {
            cache: 'no-store', headers: {Accept: 'application/json'}, signal: AbortSignal.timeout(6000)
          });
          if (response.ok && response.headers.get('Content-Type')?.includes('application/json')) {
            const info = await response.json();
            serviceAvailable = info.available === true && ['deduction', 'one_point'].every(p => info.policies?.includes(p));
          }
        } catch {
          serviceAvailable = false;
        }
      })();
      updateSearchControls();
      await serviceCheck;
      serviceCheck = null;
    }
    updateSearchControls();
  }
  async function search() {
    if (!serviceAvailable || searchActive) return;
    const input = el('construction-input').value;
    const policy = el('engine-policy').value;
    const domain = el('engine-domain').value, ar = el('engine-ar').checked;
    const current = ++revision;
    const started = Date.now();
    searchActive = true;
    state('Searching', 'neutral');
    updateSearchControls();
    el('goal-text').textContent = input.split('?').at(1)?.trim() || 'Checking input';
    el('result-text').textContent = el('engine-policy').selectedOptions[0].textContent;
    draw([], [], 'The diagram will appear if the solver returns coordinates.');
    readings([['Elapsed', '0 s']]);
    const tick = setInterval(() => {
      if (current === revision) readings([['Elapsed', Math.floor((Date.now() - started) / 1000) + ' s']]);
    }, 1000);
    try {
      const response = await fetch('/api/scan', {
        method: 'POST', headers: {'Content-Type': 'application/json', Accept: 'application/json'},
        body: JSON.stringify({construction: input, policy, domain, ar}), signal: AbortSignal.timeout(90000)
      });
      const json = await response.json();
      if (current !== revision) return;
      if (!response.ok) {
        const label = response.status === 400 ? 'Check input' : response.status === 429 ? 'Solver busy' : 'Search failed';
        showError(label, json.error || 'The solver could not process this request.');
        return;
      }
      showSearchResult(json);
    } catch (error) {
      if (current === revision) showError('Search failed', 'Could not read the solver response. ' + error.message);
    } finally {
      clearInterval(tick);
      searchActive = false;
      updateSearchControls();
    }
  }
  function showError(label, message) {
    state(label, 'error');
    el('goal-text').textContent = label;
    el('result-text').textContent = message;
    readings([]);
    el('trace').textContent = '';
    draw([], [], 'No figure is available for this input.');
  }
  function scan() {
    if (mode === 'engine') return search();
    try {
      if (mode === 'records') inspectRecord();
      else checkMidpoints();
    } catch (error) {
      showError('Check input', error.message);
    }
  }
  function pending() {
    revision++;
    state('Ready', 'neutral');
    updateSearchControls();
    el('goal-text').textContent = 'Awaiting scan';
    const prompt = {
      live: 'Run the scan to check the edited construction.',
      engine: 'Start a search on the construction shown above.',
      records: 'Load this configuration to inspect its recorded outcome.'
    };
    el('result-text').textContent = prompt[mode];
    readings([]);
    el('trace').textContent = '';
    el('transcript').open = false;
    draw([], [], 'The next scan will update this view.');
  }
  function chooseExample() {
    if (mode !== 'records') {
      const choices = mode === 'engine' ? searchExamples : examples;
      el('construction-input').value = choices[Number(el('example').value)][1];
    }
    pending();
    if (mode !== 'engine') scan();
  }
  function setMode(next, reset = false) {
    if (next === mode && !reset) return;
    if (mode && mode !== 'records') {
      drafts.set(mode, {text: el('construction-input').value, example: el('example').value});
    }
    if (reset) drafts.delete(next);
    mode = next;
    const engine = mode === 'engine', recorded = mode === 'records';
    for (const choice of ['live', 'engine', 'records'])
      el('use-' + choice).setAttribute('aria-pressed', mode === choice);
    el('live-fields').hidden = recorded;
    el('record-fields').hidden = !recorded;
    el('engine-fields').hidden = !engine;
    el('midpoint-help').hidden = engine;
    el('construction-input').setAttribute('aria-describedby', engine ? 'engine-help' : 'input-help');
    el('scan').disabled = false;
    el('scan').querySelector('span').textContent = engine ? 'Start search' : recorded ? 'Load record' : 'Run scan';
    el('example').replaceChildren();
    if (recorded) {
      for (const row of records) el('example').add(new Option(row.label, row.id));
      if (records.some(r => r.id === startRecord)) el('example').value = startRecord;
      el('rules').value = 'circles';
      el('policy').value = 'combined';
      el('use-ar').checked = true;
      pending();
      scan();
      return;
    }
    const choices = engine ? searchExamples : examples;
    choices.forEach(([label], i) => el('example').add(new Option(label, String(i))));
    const custom = new Option('Edited construction', 'custom');
    custom.disabled = true;
    el('example').add(custom);
    const previous = drafts.get(mode);
    el('example').value = previous?.example || '0';
    el('construction-input').value = previous?.text ?? choices[0][1];
    if (engine && reset) {
      el('engine-policy').value = 'deduction';
      el('engine-domain').value = 'full';
      el('engine-ar').checked = true;
    }
    pending();
    if (engine) checkService();
    else scan();
  }
  for (const choice of ['live', 'engine', 'records']) el('use-' + choice).onclick = () => setMode(choice);
  el('use-records').disabled = !records.length;
  el('example').onchange = chooseExample;
  el('reset').onclick = () => setMode(mode, true);
  el('scan').onclick = scan;
  el('construction-input').oninput = () => {
    el('example').value = 'custom';
    pending();
  };
  el('construction-input').onkeydown = e => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
      e.preventDefault();
      scan();
    }
  };
  for (const key of ['policy', 'rules', 'use-ar', 'engine-policy', 'engine-domain', 'engine-ar'])
    el(key).onchange = pending;
  el('labels').onchange = () => {
    if (lastFigure)
      draw(...lastFigure);
  };
  setMode('live');
})();
