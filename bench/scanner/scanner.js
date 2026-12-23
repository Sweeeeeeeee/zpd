(() => {
  'use strict';
  const el = id => document.getElementById(id);
  const captions = {
    given:
        'Svītriņas apzīmē vienādās malas AB un DE. Tās ir arī paralēlas, tāpēc ABDE ir paralelograms.',
    triangles:
        'ABDE ir paralelograms, tāpēc AE = BD. No malu paralelitātes trijstūros AEF un DBC iegūst arī divus vienādu leņķu pārus.',
    goal: 'Abi trijstūri ir vienādi, tāpēc vienādi ir arī to atbilstošo malu garumi. Tātad AF = CD un BC = EF.'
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
  const proofRules = {
    r03:'Ievilkto leņķu vienādība', r04:'Ievilktā četrstūra pazīme',
    r06:'Trijstūra viduslīnija', r07:'Talēsa teorēma', r13:'Vienādsānu trijstūra pamata leņķi',
    r14:'Vienādsānu trijstūra pazīme', r17:'Centra leņķis un ievilktais leņķis',
    r26:'Paralelograma diagonāles', r28:'Paralēlas taisnes ar kopīgu punktu sakrīt',
    r34:'Trijstūru līdzība pēc diviem leņķiem', r36:'Trijstūru vienādība pēc diviem leņķiem un malas',
    r37:'Trijstūru vienādība pēc diviem leņķiem un malas', r52:'Līdzīgu trijstūru īpašības',
    r53:'Līdzīgu trijstūru īpašības', r54:'Viduspunkta definīcija', r55:'Viduspunkta vienādie attālumi',
    r56:'Viduspunkts uz taisnes', r61:'Trijstūru līdzība pēc trim malām',
    r63:'Trijstūru līdzība pēc divām malām un ietvertā leņķa',
    r66:'Trijstūru vienādība pēc divām malām un ietvertā leņķa',
    r72:'Vienas riņķa līnijas rādiusi ir vienādi', r73:'Riņķa līnijas noteikšana pēc vienādiem rādiusiem',
    r77:'Vienādu trijstūru atbilstošie elementi', r78:'Vienādu trijstūru atbilstošie elementi',
    r79:'Garumu vienādības dalīšana', r82:'Nogriežņi uz vienas taisnes'
  };
  function proofRuleLabel(rule) {
    if (rule === 'AR Deduction') return 'Algebriskie pārveidojumi';
    const id = rule.split(' ')[0];
    return proofRules[id] ? proofRules[id] + ' (' + id + ')' : rule;
  }
  function proofFactLabel(fact) {
    return fact.replace(/(\S+) is the circumcenter of the circle ●(\S+)/g, '$1 ir trijstūra $2 apvilktās riņķa līnijas centrs')
      .replace(/(\S+) is the midpoint of (\S+)/g, '$1 ir nogriežņa $2 viduspunkts')
      .replace(/(▲\S+) has the same orientation as (▲\S+)/g, '$1 un $2 ir vienādi orientēti')
      .replace(/(▲\S+) has the opposite orientation (?:as|to) (▲\S+)/g, '$1 un $2 ir pretēji orientēti')
      .replace(/ are not collinear\b/g, ' neatrodas uz vienas taisnes')
      .replace(/ are collinear\b/g, ' atrodas uz vienas taisnes');
  }
  const examples = [
    [
      'Četrstūra malu viduspunkti',
      'a b c d = quadrangle a b c d;\ne = midpoint e a b;\nf = midpoint f b c;\ng = midpoint g c d;\nh = midpoint h d a\n? para e f g h'
    ],
    ['Trijstūra viduslīnija', 'a b c = triangle a b c;\nm = midpoint m a b;\nn = midpoint n a c\n? para m n b c'],
    ['Nogriežņa abas puses', 'a b = segment a b;\nm = midpoint m a b\n? cong a m m b'],
    ['Apgalvojums ar pretpiemēru', 'a b c = triangle a b c;\nm = midpoint m a b\n? coll a m c'],
    ['Vienādas malas vienā zīmējumā', 'a b c = triangle a b c ? cong a b a c']
  ];
  const searchExamples = [
    ['Apvilktās riņķa līnijas rādiusi', 'p q r = triangle p q r;\nt = circle t p q r\n? cong t p t r'],
    ['Perpendikula pamats', 'p q r = triangle p q r;\ns = foot s p q r\n? perp p s q r'],
    examples[1],
    examples[3]
  ];
  const examplesFromArchive = {
    '#sessturis': ['latvia/open/2021-22_47/grade09/p3', 'no_similarity', 'deduction'],
    '#hordas-viduspunkts': ['latvia/school/1999-00_50/grade10/p4', 'circles', 'combined'],
  };
  const initialShapes = {free: 1, segment: 2, triangle: 3, quadrangle: 4};
  const arities = {para: 4, cong: 4, coll: 3, midp: 3};
  const cap = name => name.toUpperCase().replace(/\d/g, digit => '₀₁₂₃₄₅₆₇₈₉'[Number(digit)]);
  const segment = (a, b) => cap(a) + cap(b);
  function goalLabel(type, names) {
    const [a, b, c, d] = names;
    if (type === 'para' || type === 'cong')
      return segment(a, b) + (type === 'para' ? ' ∥ ' : ' = ') + segment(c, d);
    if (type === 'coll')
      return names.map(cap).join(', ') + ' atrodas uz vienas taisnes';
    return cap(a) + ' ir viduspunkts nogrieznim ' + segment(b, c);
  }

  // Each free point is an independent vector. A common power-of-two denominator
  // makes all midpoint operations exact, even for nested constructions.
  function analyze(input) {
    if (input.length > 5000)
      throw Error('Konstrukcijas garums nedrīkst pārsniegt 5000 rakstzīmju.');
    const parts = input.trim().toLowerCase().split('?');
    if (parts.length !== 2 || !parts[0] || !parts[1].trim())
      throw Error('Atdali konstrukciju un vienu pierādāmo apgalvojumu ar jautājuma zīmi.');
    const clauses = parts[0].split(';').map(s => s.trim()).filter(Boolean);
    if (clauses.length > 64)
      throw Error('Ievadi ne vairāk kā 64 konstrukcijas.');
    const points = new Map(), free = [], edges = [], trace = [];
    const unit = 1n << BigInt(clauses.length);
    for (const clause of clauses) {
      const sides = clause.split('=').map(s => s.trim());
      if (sides.length !== 2 || !sides[0] || !sides[1])
        throw Error('Šeit vajadzīgs pieraksts «punkts = konstrukcija»: ' + clause);
      const names = sides[0].split(/\s+/), [op, ...args] = sides[1].split(/\s+/);
      for (const n of names) {
        if (!/^[a-z][a-z0-9_]{0,11}$/.test(n) || points.has(n) || names.filter(x => x === n).length > 1)
          throw Error(
              'Punkta nosaukumu sāc ar burtu. Izmanto līdz 12 burtiem, cipariem vai pasvītrojumiem un neatkārto nosaukumu.');
      }
      if (Object.hasOwn(initialShapes, op)) {
        if (names.length !== initialShapes[op] || names.join(' ') !== args.join(' '))
          throw Error('Atkārto tos pašus ' + initialShapes[op] + ' punktu nosaukumus abās pusēs konstrukcijā ' + op + '.');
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
          throw Error('Viduspunktam jānorāda divi dažādi, iepriekš definēti galapunkti.');
        const v =
            new Map(free.map(k => [k, ((points.get(a).get(k) || 0n) + (points.get(b).get(k) || 0n)) / 2n]));
        points.set(n, v);
        edges.push([a, n, 'built'], [n, b, 'built']);
        trace.push(cap(n) + ' = (' + cap(a) + ' + ' + cap(b) + ') / 2');
      } else
        throw Error(
            '“' + op + '” nevar pārbaudīt viduspunktu režīmā. Izvēlies pierādījuma meklēšanu.');
    }
    const [type, ...args] = parts[1].trim().split(/\s+/);
    if (!Object.hasOwn(arities, type) || args.length !== arities[type])
      throw Error('Norādi vienu mērķi (para a b c d, cong a b c d, coll a b c vai midp m a b).');
    for (const n of args)
      if (!points.has(n))
        throw Error('Mērķī izmantots nedefinēts punkts ' + n + '.');
    function diff(a, b) {
      return free.map(k => (points.get(b).get(k) || 0n) - (points.get(a).get(k) || 0n));
    }
    const [a, b, c, d] = args;
    const u = diff(a, b), v = d ? diff(c, d) : diff(a, c);
    if (!u.some(Boolean) || !v.some(Boolean))
      throw Error('Mērķī norādīts nogrieznis, kura galapunkti sakrīt.');
    let proved, rule;
    if (type === 'para' || type === 'coll') {
      const pivot = u.findIndex(x => x !== 0n);
      proved = u.every((x, i) => x * v[pivot] === v[i] * u[pivot]);
      rule = 'Abu nogriežņu virziena vektori ir proporcionāli.';
    } else if (type === 'cong') {
      proved = u.every((x, i) => x === v[i]) || u.every((x, i) => x === -v[i]);
      rule = 'Abu nogriežņu vektori sakrīt vai ir pretēji, tādēļ nogriežņi ir vienādi gari.';
    } else {
      proved = u.every((x, i) => x === -v[i]);
      rule = 'Vektori no viduspunkta uz abiem galapunktiem ir pretēji.';
    }
    const describe = vec => vec.map((x, i) => x === 0n ? '' : String(x) + '·' + cap(free[i]))
                                .filter(Boolean)
                                .join(' + ')
                                .replaceAll('+ -', '− ') ||
        '0';
    trace.push(
        '', 'Pēc ievietošanas (kopējais saucējs ' + unit + '):',
        segment(a, b) + ' = (' + describe(u) + ') / ' + unit,
        (d ? segment(c, d) : segment(a, c)) + ' = (' + describe(v) + ') / ' + unit, '',
        proved ?
            rule :
            'Koeficientu vienādība neizpildās.');
    if (d)
      edges.push([a, b, 'goal'], [c, d, 'goal']);
    else
      edges.push([a, b, 'goal'], [a, c, 'goal']);
    // Use an irregular example so the drawing does not suggest extra symmetries.
    const base = free.length === 4 ? [[-1.10, -.58], [.48, -.82], [.94, .64], [-.72, .35]] : free.map((n, i) => {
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
  let serviceState = 'unknown';
  const offline = location.protocol === 'file:';
  const drafts = new Map();
  function draw(coords = [], edges = [], empty = 'Šim mēģinājumam nav saglabātu koordinātu.', activePoints = []) {
    lastFigure = [coords, edges, empty, activePoints];
    el('empty-figure').hidden = !!coords.length;
    el('empty-figure').textContent = empty;
    el('point-count').textContent = coords.length ? coords.length + ' punkti' : '';
    paintFigure(svg, coords, edges, activePoints, el('labels').checked, empty);
  }
  function constructionCircle(edge, positions) {
    const [a, b, kind, c] = edge;
    if (!['circle','diameter','circumcircle'].includes(kind) || !positions.has(a) || !positions.has(b)) return null;
    const [ax, ay] = positions.get(a), [bx, by] = positions.get(b);
    let x = ax, y = ay, radius = Math.hypot(ax-bx, ay-by);
    if (kind === 'diameter') {
      x = (ax+bx)/2; y = (ay+by)/2; radius /= 2;
    } else if (kind === 'circumcircle') {
      if (!positions.has(c)) return null;
      const [cx, cy] = positions.get(c);
      const ux = bx-ax, uy = by-ay, vx = cx-ax, vy = cy-ay;
      const det = 2*(ux*vy-uy*vx), u2 = ux*ux+uy*uy, v2 = vx*vx+vy*vy;
      if (Math.abs(det) <= 1e-10*Math.max(u2,v2)) return null;
      x += (u2*vy-v2*uy)/det; y += (ux*v2-vx*u2)/det;
      radius = Math.hypot(x-ax,y-ay);
    }
    return Number.isFinite(radius) && radius > 0 ? [x,y,radius] : null;
  }
  function paintFigure(target, coords, edges, activePoints, labels, empty) {
    target.replaceChildren();
    target.setAttribute('aria-label', coords.length ? 'Figūra ar punktiem ' + coords.map(p => cap(p[0])).join(', ') : empty);
    if (!coords.length) return;
    const xs = coords.map(p => p[1]), ys = coords.map(p => p[2]);
    const positions = new Map(coords.map(([name, x, y]) => [name, [x, y]]));
    const span = Math.max(Math.max(...xs)-Math.min(...xs), Math.max(...ys)-Math.min(...ys));
    const circles = new Map();
    for (const edge of edges) {
      const circle = constructionCircle(edge, positions);
      if (!circle || circles.has(circle.join(','))) continue;
      circles.set(circle.join(','), circle);
      const [x, y, radius] = circle;
      // A nearly straight arc may have a very distant center. Keep its named points legible.
      if (radius <= 3*span) {
        xs.push(x-radius, x+radius);
        ys.push(y-radius, y+radius);
      }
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
      target.appendChild(n);
    }
    for (const [x, y, radius] of circles.values()) {
      node('circle', {cx:310+(x-(loX+hiX)/2)*scale, cy:175-(y-(loY+hiY)/2)*scale,
        r:radius*scale, class:'construction-circle'});
    }
    for (const [a, b, kind] of edges) {
      if (['circle','diameter','circumcircle'].includes(kind)) continue;
      if (!available.has(a) || !available.has(b))
        continue;
      const [x, y] = available.get(a), [xx, yy] = available.get(b);
      node('line', {x1: x, y1: y, x2: xx, y2: yy, class: 'edge-' + kind});
    }
    for (const [n, [x, y, built]] of available) {
      if (activePoints.includes(n))
        node('circle', {cx: x, cy: y, r: 10, class: 'step-halo'});
      node('circle', {cx: x, cy: y, r: 5, class: built ? 'dot-built' : 'dot-given'});
      if (labels)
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
  function levelLabel(level) {
    return {1: 'Soļi dotajā figūrā', 2: 'Soļi ar vienu palīgpunktu'}[level] || 'Soļu nav';
  }
  function archiveSetting() {
    return el('rules').value + (el('use-ar').checked ? '' : '_no_ar');
  }
  function selectWitness(row) {
    const filter = el('level-filter').value;
    if (filter !== '1' && filter !== '2') return;
    const setting = archiveSetting();
    const options = el('policy');
    if (row.runs[setting + '-' + options.value].level === Number(filter)) return;
    const policy = ['deduction', 'heuristics', 'combined'].find(
        name => row.runs[setting + '-' + name].level === Number(filter));
    options.value = policy;
  }
  function filterArchive(preferred) {
    const setting = archiveSetting(), filter = el('level-filter').value;
    const rows = records.filter(row => filter === 'all' ||
        (!row.invalid_input && String(row.levels[setting] ?? 'unknown') === filter));
    const choices = el('example');
    choices.replaceChildren(...rows.map(row => new Option(row.label, row.id)));
    if (rows.some(row => row.id === preferred)) choices.value = preferred;
    choices.disabled = el('scan').disabled = rows.length === 0;
    el('archive-count').textContent = 'Atlasīto ierakstu skaits: ' + rows.length;
    pending();
    if (rows.length) {
      selectWitness(rows.find(row => row.id === choices.value));
      inspectRecord();
    } else {
      el('archive-statement').textContent = '';
      el('archive-source').hidden = true;
      state('Nav atbilstību', 'neutral');
      el('goal-text').textContent = 'Nav atlasītu uzdevumu';
      el('result-text').textContent = 'Šajos meklējumos tādu ierakstu nav. Izvēlies citu līmeni vai teorēmu kopu.';
      draw([], [], 'Nav atlasīta uzdevuma.');
    }
  }
  function describeAuxiliary(clause) {
    const [names, rhs] = clause.split('=').map(part => part.trim());
    if (!rhs) return clause;
    const calls = rhs.split(',').map(call => call.trim().split(/\s+/));
    const [op, point, a, b, c] = calls[0];
    if (point !== names || !a || !b) return clause;
    const label = cap(point);
    if (calls.length === 1 && op === 'circle' && c)
      return label + ' ir trijstūra ' + cap(a + b + c) + ' apvilktās riņķa līnijas centrs.';
    const midpoint = calls.length === 1 && op === 'midpoint';
    const onBisector = calls.length === 2 && op === 'on_line'
        && calls[1].join(' ') === ['on_bline', point, a, b].join(' ');
    if (midpoint || onBisector) return label + ' ir nogriežņa ' + cap(a + b) + ' viduspunkts.';
    return clause;
  }
  function inspectRecord() {
    const row = records.find(x => x.id === el('example').value);
    el('archive-statement').textContent = row.statement;
    const source = el('archive-source');
    source.hidden = false;
    source.href = (location.protocol === 'file:' ? '../../' : 'https://github.com/Sweeeeeeeee/zpd/blob/main/') + row.source_path;
    const cfg = el('rules').value + (el('use-ar').checked ? '' : '_no_ar') + '-' + el('policy').value;
    const r = row.runs[cfg], proof = r.proof || '';
    const names = {
      proved: 'Saglabāti risinājuma soļi',
      resource_limit: 'Sasniegts resursu ierobežojums',
      errors: 'Risinātāja kļūda',
      other_unproved: 'Pierādījumu neatrada'
    };
    state(row.invalid_input ? 'Kļūdains uzdevuma pieraksts' : names[r.outcome], row.invalid_input ? 'error' : 'neutral', true);
    el('goal-text').textContent = row.input.split('?').at(-1).trim().split(';').map(clause => {
      const [type, ...points] = clause.trim().split(/\s+/);
      return arities[type] === points.length ? goalLabel(type, points) : clause.trim();
    }).join(' un ');
    const aux = (r.aux || []).flatMap(a => a.clauses || []);
    el('result-text').textContent = aux.length ?
        aux.map(describeAuxiliary).join(' ') :
        proof ? 'Risinātājs ieguva izvedumu no sākotnēji dotās konstrukcijas.' : 'Apturēšanas iemesls saglabāts mēģinājuma pierakstā.';
    if (row.invalid_input) {
      el('result-text').textContent = 'Oriģinālā dots 60° leņķis. Šajā pierakstā iespējami arī 120°, un tad apgalvojums nav spēkā. Saglabāto mēģinājumu var apskatīt arhīvā.';
    }
    el('trace-title').textContent = proof ? 'Saglabātie risinājuma soļi' : 'Saglabātā ievade un rezultāts';
    el('trace').textContent = row.input + '\n\n' + (proof || r.reason || names[r.outcome]);
    const setting = archiveSetting();
    readings([['Mazāk palīgpunktu šajā jomā', row.invalid_input ? 'Izslēgts no vērtējuma' : levelLabel(row.levels[setting])],
              ['Izvēlētajā mēģinājumā', row.invalid_input ? 'Izslēgts no vērtējuma' : levelLabel(r.level)],
              ['Šī mēģinājuma laiks', r.seconds + ' s']]);
    drawTranscript(row.input, proof, aux, undefined, row.id);
  }
  function traceGeometry(input, proof, aux, originalFigure, sourceId) {
    // In Newclid's Point.__str__, each suffix letter or underscore is escaped
    // with an underscore. Suffix digits are printed as Unicode subscripts.
    const rawName = printed => printed.replace(/_(.)|[₀-₉]/gu,
        (token, letter) => letter ?? String('₀₁₂₃₄₅₆₇₈₉'.indexOf(token))).toLowerCase();
    const printedPoints = [...proof.matchAll(/^- ([^\s(]+)\((-?[\d.]+),\s*(-?[\d.]+)\)/gm)];
    const coords = printedPoints.length ? printedPoints.map(
        m => [rawName(m[1]), Number(m[2]), Number(m[3]), false]) :
        (originalFigure || []).map(([name, x, y]) => [name, x, y, false]);
    const edges = [];
    // The contest statement names a second circle centered at O₂ through A.
    // Its other intersection is encoded by a reflection in this archived input.
    if (sourceId === 'latvia/open/1976-77_04/grade10/p1') edges.push(['o2', 'a', 'circle']);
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
        if (op === 'on_circle') edges.push([a, b, 'circle']);
        if (op === 'on_dia') edges.push([a, b, 'diameter']);
        if (op === 'on_circum') edges.push([a, b, 'circumcircle', c]);
        if (op === 'intersection_cc') edges.push([a, c, 'circle'], [b, c, 'circle']);
        if (op === 'intersection_lc') edges.push([b, c, 'circle'], [a, c, 'given']);
        if (op === 'on_line') edges.push([a, b, 'given'], [x, a, 'built']);
        if (op === 'on_pline') edges.push([x, a, 'built'], [b, c, 'given']);
        if (op === 'parallelogram' && pts.length === 1)
          edges.push([x, a, 'built'], [a, b, 'given'], [b, c, 'given'], [c, x, 'built']);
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
    return {coords, edges, auxiliary, built, originalEdgeCount, setup, printedPoints, rawName};
  }
  function drawTranscript(input, proof, aux, originalFigure, sourceId) {
    const {coords, edges, auxiliary, built, originalEdgeCount, setup, printedPoints, rawName} =
        traceGeometry(input, proof, aux, originalFigure, sourceId);
    draw(coords, edges, 'Šim mēģinājumam nav zīmējuma koordinātu.');
    if (!coords.length || !proof.includes('# Proof:')) return;
    const body = proof.split('# Proof:')[1].split('# Appendix:')[0];
    const steps = [...body.matchAll(/^\s*(\d+)\.\s*\|\s*(.*?)\s*=\((.*?)\)>\s*(.+)$/gm)];
    if (!steps.length && !auxiliary.size) return;
    const names = new Map(printedPoints.map(m => [m[1], rawName(m[1])]));
    const baseEdges = edges.filter(e => e[2] !== 'goal');
    const originalCoords = originalFigure?.length ? originalFigure.map(([n,x,y]) => [n,x,y,built.has(n)]) :
        coords.filter(p => !auxiliary.has(p[0]));
    frames = [{label:'Sākotnējā figūra', coords:originalCoords,
      edges:[...edges.slice(0, originalEdgeCount), ...edges.filter(e => e[2] === 'goal')],
      active:[], caption:'Sākotnējā konstrukcija\n' + setup.trim()}];
    if (auxiliary.size) frames.push({label:'Pievienotā konstrukcija', coords, edges, active:[...auxiliary],
      caption:aux.map(describeAuxiliary).join('\n')});
    for (const [, number, premises, rule, conclusion] of steps) {
      const active = new Set(), stepEdges = [];
      // Geometry objects concatenate printed point names (e.g. AB, A₁B).
      // Ignore reference numbers, rule names and ordinary English words.
      const facts = (premises + ' ' + conclusion).replace(/\[[^\]]*\]/g, '');
      for (const match of facts.matchAll(/▲((?:[A-Z](?:_.|[₀-₉])*){3})(?![A-Za-z_₀-₉])/gu)) {
        const triangle = match[1].match(/[A-Z](?:_.|[₀-₉])*/gu).map(n => names.get(n));
        if (triangle.every(Boolean))
          triangle.forEach((point, i) => stepEdges.push([point, triangle[(i + 1) % 3], 'step']));
      }
      for (const block of facts.match(/[A-Za-z_₀-₉]+/gu) || []) {
        const tokens = block.match(/[A-Z](?:_.|[₀-₉])*/gu) || [];
        if (tokens.join('') !== block || !tokens.every(n => names.has(n))) continue;
        const ids = tokens.map(n => names.get(n));
        ids.forEach(n => active.add(n));
        if (ids.length === 2) stepEdges.push([...ids, 'step']);
      }
      frames.push({label:'Solis ' + number + ' · ' + proofRuleLabel(rule), coords, edges:[...baseEdges, ...stepEdges],
        active:[...active], caption:proofFactLabel(premises) + '\n' + proofRuleLabel(rule) + ' ⇒ ' + proofFactLabel(conclusion)});
    }
    openFrames('Risinājuma soļi');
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
      throw Error('Abi precīzie aprēķini atšķiras. Mērķis jāpārbauda atsevišķi.');
    const refuted = certificate.status === 'counterexample';
    state(certificate.proved ? 'Pierādīts' : refuted ? 'Pretpiemērs' : 'Nav izšķirts',
          certificate.proved ? 'pass' : 'neutral', true);
    el('goal-text').textContent = calculation.goal;
    el('result-text').textContent = certificate.proved ?
        'Divi neatkarīgi aprēķini apstiprina sakarību visām figūrām, kas atbilst pārbaudes nosacījumiem.' :
        refuted ? 'Zīmējumā dotie nosacījumi ir spēkā, bet apgalvojums neizpildās.' :
                  'Pārbaudītu pretpiemēru neatrada.';
    el('trace-title').textContent = refuted ? 'Pretpiemēra koordinātas un aprēķins' : 'Aprēķins un tā pieņēmumi';
    el('trace').textContent = [input, calculation.trace, certificate.trace].join('\n\n');
    readings([['Brīvie punkti', calculation.free], ['Viduspunkti', calculation.coords.length - calculation.free]]);
    const coords = refuted ? certificate.witness.coords : calculation.coords, edges = calculation.edges;
    frames = [{label:'Visa figūra', coords, edges, active:[], caption:calculation.goal}];
    const visible = new Set();
    for (const clause of input.toLowerCase().split('?')[0].split(';').filter(s => s.trim())) {
      const [lhs, rhs] = clause.split('=').map(s => s.trim());
      const points = lhs.split(/\s+/);
      points.forEach(n => visible.add(n));
      frames.push({label:rhs.split(/\s+/)[0] + ' · ' + points.map(cap).join(', '),
        coords:coords.filter(([n]) => visible.has(n)), edges:edges.filter(e => e[2] !== 'goal'),
        active:rhs.split(/\s+/).slice(1), caption:clause.trim()});
    }
    frames.push({label:refuted ? 'Pretpiemērs' : 'Mērķa pārbaude', coords, edges,
      active:certificate.goal.split(' ').slice(1),
      caption:refuted ? certificate.witness.residual : calculation.trace.split('\n').at(-1)});
    if (certificate.matchingDrawing) {
      frames.push({label:'Otrs zīmējums — apgalvojums izpildās', coords:certificate.matchingDrawing.coords, edges,
        active:certificate.goal.split(' ').slice(1), caption:'Tie paši nosacījumi. ' + certificate.matchingDrawing.residual});
    }
    openFrames('Aprēķina soļi');
  }

  const searchLabels = {
    invalid_input: 'Ievades pierakstā ir kļūda',
    timeout: 'Beidzies meklēšanai atvēlētais laiks',
    transcript: 'Iegūti risinājuma soļi',
    goal_without_transcript: 'Mērķis sasniegts, soļu pieraksts nav pieejams',
    resource_limit: 'Sasniegts resursu ierobežojums',
    saturated: 'Ar dotajiem punktiem meklēšana apstājusies',
    search_exhausted: 'Meklēšana pabeigta bez pierādījuma',
    construction_failed: 'Figūru neizdevās uzbūvēt',
    engine_error: 'Risinātāja kļūda'
  };

  function ruleCounts(counts) {
    if (counts == null) return 'Nav datu';
    return Object.entries(counts).map(([rule, count]) => rule + ' × ' + count).join(', ') || 'Nav reģistrēts';
  }
  function certificateText(line) {
    const terms = {
      'Exact coordinates': 'Precīzs koordinātu aprēķins',
      'Perpendicular-bisector identity': 'Vidusperpendikula īpašība',
      'Construction-length chain': 'Konstrukcijā dotu vienādu garumu ķēde',
      'The first two vertices are distinct. A Euclidean similarity places them at (0, 0) and (1, 0).':
          'Pirmās divas virsotnes ir atšķirīgas. Ar līdzības pārveidojumu tās novieto punktos (0, 0) un (1, 0).',
      'The source triangle is acute. The identity is tested on all nondegenerate triangles for which the constructions are defined.':
          'Uzdevumā dots šaurleņķu trijstūris. Sakarību pārbauda visiem nedeģenerētiem trijstūriem, kuriem iespējams izpildīt norādītās konstrukcijas.',
      'Reflection places the equilateral triangle above its first side. The supported constructions and goals are invariant under reflection of the whole figure.':
          'Vajadzības gadījumā atspoguļo visu figūru, lai vienādmalu trijstūris atrastos virs pirmās malas. Atbalstītās konstrukcijas un mērķi atspoguļojumā saglabājas.',
      'The original triangle is nondegenerate.': 'Sākotnējais trijstūris ir nedeģenerēts.',
      'The rational circle parametrization omits one point. The identity extends there by continuity whenever the subsequent constructions are defined.':
          'Viena riņķa līnijas punkta vērtību iegūst ar nepārtrauktību, ja tajā ir definētas turpmākās konstrukcijas.',
      'Use nondegenerate figures with distinct named points and defined lines.':
          'Figūra nav deģenerēta, nosauktie punkti ir atšķirīgi un taisnes ir definētas.',
      'The input construction holds and both lines in the goal have distinct endpoints.':
          'Izpildās ievades nosacījumi. Katru mērķī minēto taisni nosaka divi atšķirīgi punkti.',
      'The input construction holds and the goal segments have distinct endpoints.':
          'Izpildās ievades nosacījumi. Katra mērķī minētā nogriežņa galapunkti ir atšķirīgi.',
      'Difference of the two squared distances': 'Abu attālumu kvadrātu starpība',
      'Squared length of the first segment minus squared length of the second': 'Nogriežņu garumu kvadrātu starpība',
      'Twice the proposed midpoint minus the sum of the endpoints, coordinate by coordinate':
          'Divkāršotas viduspunkta koordinātas mīnus galapunktu koordinātu summa',
      'Dot product of the two direction vectors': 'Virziena vektoru skalārais reizinājums',
      'Determinant of the two pairs of dot and cross products, comparing angles modulo π':
          'Determinants leņķu salīdzināšanai pēc pusapgrieziena moduļa',
      'Difference of the cross-products of squared segment lengths': 'Nogriežņu garumu kvadrātu krustreizinājumu starpība',
      'Determinant of the two direction vectors (parallel directions include coincident lines)':
          'Virziena vektoru determinants (taisnes var arī sakrist)',
      'Determinant of the two vectors from the first point': 'No pirmā punkta vilkto vektoru determinants'
    };
    return terms[line] || line.replace(/ must be noncollinear for (.+)\.$/, ' nedrīkst atrasties uz vienas taisnes konstrukcijā $1.')
        .replace(/^The two lines defining (\w+) must meet at a unique point\.$/, 'Taisnēm, kas nosaka punktu $1, ir tieši viens krustpunkts.')
        .replace(/^(\w+) and (\w+) are distinct$/, 'Punkti $1 un $2 ir atšķirīgi')
        .replace(' by the input midpoint definition.', ' pēc viduspunkta definīcijas.')
        .replace(' by expansion.', ' pēc iekavu atvēršanas.').replace(' by ', ' pēc konstrukcijas ');
  }
  let liveDifficulty;
  function showSearchResult(r) {
    if (!Object.hasOwn(searchLabels, r.status))
      throw Error('Risinātājs atgrieza neatpazītu rezultātu.');
    const aux = (r.aux || []).flatMap(a => a.clauses);
    const limits = r.limits;
    const policy = r.policy === 'deduction' ? 'Tikai dotie punkti' : 'Atļauts viens palīgpunkts';
    const parts = [
      'Ievade\n' + r.input, 'Mērķis\n' + r.goal, 'Meklēšanas iznākums\n' + searchLabels[r.status],
      'Meklēšanas iestatījumi\n' + policy + ', likumu kopa ' + r.rule_set + ', algebriskie pārveidojumi ' + ({all:'leņķiem un attiecībām', none:'izslēgti', angles:'tikai leņķiem', ratios:'tikai garumu attiecībām'}[r.ar_mode] || (r.ar ? 'ieslēgti' : 'izslēgti')) + '. Ierobežojumi: ' + limits.max_depth +
        ' palīgpunkti, ' + limits.max_ddar_calls + ' dedukcijas mēģinājumi, ' + limits.time_s +
        ' s meklēšanai, ' + limits.load_s + ' s ielādei, ' + limits.cpu_s + ' CPU s, ' +
        limits.memory_mb + ' MiB.',
      'Izvedumā izmantotie likumi\n' + ruleCounts(r.rules_in_proof),
      'Visi mēģinājumā lietotie likumi\n' + ruleCounts(r.rules_fired),
      'Meklēšanas zarā pievienotās konstrukcijas\n' + (aux.join('; ') || 'Nav reģistrēts'),
    ];
    if (Number.isFinite(r.ddar_calls)) parts.push('Dedukcijas mēģinājumu skaits\n' + r.ddar_calls);
    const certificate = r.goal_certificate;
    const checked = certificate?.status === 'verified';
    if (checked) {
      parts.push(['Ievades mērķa neatkarīgais pierādījums', certificateText(certificate.method),
          ...certificate.assumptions.map(certificateText),
          ...(certificate.parameters ? ['Brīvie reālie parametri: ' + (certificate.parameters.join(', ') || 'nav')] : []),
          ...certificate.steps.map(certificateText), certificate.goal, certificateText(certificate.criterion) + ' = ' + certificate.residuals.join(', '),
          ...(certificate.noncollinear || []).map(check => check.points.join(', ') +
              ' ir nekolineāri. ' + (check.witness ? 'Punktu ' + check.witness.join(', ') +
                ' determinants ' : 'Determinants ') + check.determinant + ' ir atšķirīgs no nulles. ' +
              check.conditions.map(certificateText).join(' '))
        ].join('\n'));
    } else if (certificate) {
      const outcomes = {outside_scope:'Koordinātu pārbaudītājs neatbalsta šo konstrukciju vai mērķi.',
        limit:'Pārsniegta neatkarīgā aprēķina robeža.', unavailable:'Aprēķinu neizdevās pabeigt.',
        inapplicable:'Figūrai vai mērķim nevar piemērot šo aprēķinu.',
        unverified:'Mērķa sakarībai aprēķinātā izteiksme nav identiski nulle.'};
      parts.push('Neatkarīgā mērķa pārbaude\n' + (outcomes[certificate.status] || 'Mērķis nav apstiprināts.'));
    }
    const auxiliaryCheck = r.auxiliary_certificate;
    if (auxiliaryCheck?.status === 'verified') {
      const definitions = {
        midpoint: 'Divu atšķirīgu galapunktu koordinātu vidējais nosaka vienu viduspunktu.',
        circle: 'Trijstūra malu vidusperpendikuli krustojas vienā apvilktās riņķa līnijas centrā.',
        foot: 'Punktam ārpus taisnes ir viena ortogonālā projekcija uz šo taisni.'
      };
      parts.push('Palīgpunkta pastāvēšanas pamatojums\n' + auxiliaryCheck.clause + '\n' +
          (definitions[auxiliaryCheck.construction] || auxiliaryCheck.justification));
    }
    if (r.transcript_check) {
      parts.push('Neatkarīgā soļu pārbaude\n' + (r.independently_verified ?
          r.transcript_check.steps.map(s => {
            const references = (s.premises ?? [s.premise]).map(ref => '[' + ref + ']').join(', ');
            return 'Solis ' + s.step + ' · ' + s.rule + ' no ' + references + ' ⇒ ' + s.conclusion;
          })
            .concat(['Mērķis izriet no ' + r.transcript_check.goal_reference]).join('\n') :
          !r.proof ? 'Nav soļu izdrukas.' : aux.length && auxiliaryCheck?.status !== 'verified' ?
              'Palīgpunkta pastāvēšana un soļi jāpārbauda atsevišķi.' :
          checked ? 'Pārbaudītājam neizdevās atkārtot visus izdrukātos soļus.' : 'Vispirms vajadzīgs neatkarīgs sākuma figūras mērķa pamatojums.'));
    }
    parts.push('Dzinēja sākotnējais ziņojums\n' + r.reason);
    if (r.proof) parts.push('Dzinēja sākotnējais izvedums\n' + r.proof);
    if (certificate?.reason) parts.push('Koordinātu pārbaudītāja sākotnējais ziņojums\n' + certificate.reason);
    if (r.proof && r.transcript_check?.reason) parts.push('Soļu pārbaudītāja sākotnējais ziņojums\n' + r.transcript_check.reason);
    const outcome = r.independently_verified ? (r.within_easy_limits ? 'Pierādīts izvēlētajās robežās' : 'Pierādīts') :
        searchLabels[r.status];
    state(outcome, r.independently_verified ? 'pass' : 'neutral', true);
    el('goal-text').textContent = r.goal;
    el('result-text').textContent = r.independently_verified ?
        'Atsevišķi pārbaudīts gan katra soļa pamatojums, gan sākotnējais apgalvojums.' : checked ?
        'Sākotnējais apgalvojums atsevišķi pierādīts nedeģenerētām figūrām. ' +
        (r.proof ? 'Risinātāja soļus var aplūkot atsevišķi.' : 'Soļu pieraksts nav pieejams.') : r.status === 'transcript' ?
        'Newclid ieguva izvedumu. Tā soļu pamatojums vēl jāpārbauda.' : 'Meklēšanas apstākļus un apturēšanas iemeslu var apskatīt pierakstā.';
    el('trace-title').textContent = checked ? 'Neatkarīgais pierādījums un meklēšanas pieraksts' :
        r.proof ? 'Ievade, likumi un izvedums' : 'Ievade, likumi un meklēšanas apturēšanas iemesls';
    el('trace').textContent = parts.join('\n\n');
    const measurements = [];
    if (Number.isFinite(r.wall_time)) measurements.push(['Izpildes laiks', r.wall_time.toFixed(2) + ' s']);
    if (Number.isFinite(r.peak_memory_mb)) measurements.push(['Lielākais atmiņas patēriņš', Math.round(r.peak_memory_mb) + ' MiB']);
    if (r.footprint?.status === 'parsed') {
      liveDifficulty ??= ZpdCollection.makeDifficultyProfile(JSON.parse(el('domain-data').textContent).domains);
      const profile = liveDifficulty(r.footprint,r.trace_level);
      const uses = globalThis.ZpdCollection.methods(r.footprint);
      const total = uses.reduce((sum,[,count]) => sum + count, 0);
      measurements.unshift(['Teorēmu grupas', profile.groupCount], ['Algebras veidi', profile.algebraCount],
        ['Pievienotie punkti', profile.auxiliaryPoints ?? 'Nav zināms'], ['Garākā pamatojuma ķēde', profile.chain],
        ['Atšķirīgi paņēmieni', uses.length], ['Atkārtotas lietošanas reizes', total - uses.length]);
      const themes = profile.themes.map(theme => theme.label).concat(profile.outside.map(proofRuleLabel));
      if (themes.length) el('result-text').append(document.createTextNode(' Teorēmu grupas: ' + themes.join(', ') + '.'));
      const names = uses.map(([id,n]) => {
        const label = id === 'AR:angles' ? 'Leņķu algebra' : id === 'AR:ratios' ? 'Garumu attiecību algebra' : proofRuleLabel(id);
        return label + ' × ' + n;
      });
      if (names.length) el('result-text').append(document.createTextNode(' Izmantotie paņēmieni: ' + names.join(', ') + '.'));
    } else measurements.unshift(['Ceļa profils', 'Soļi nav pieejami']);
    readings(measurements);
    drawTranscript(r.input, r.proof || '', aux, r.original_figure);
  }
  function updateSearchControls() {
    if (mode !== 'engine') return;
    el('scan').disabled = searchActive || !!serviceCheck || (offline && !serviceAvailable);
    el('engine-start').hidden = serviceAvailable || !!serviceCheck || !offline;
    el('engine-service').textContent = serviceAvailable ?
        (searchActive && el('scan-state').textContent === 'Gatavs' ? 'Vēl tiek pabeigta iepriekšējā meklēšana.' : '') :
        serviceCheck ? 'Savienojas ar risinātāju…' : offline ? 'Šim režīmam vajadzīgs skenera serveris.' : serviceState === 'warming' ? 'Risinātājs vēl ielādē ģeometrijas bibliotēku. Pēc brīža spied meklēšanas pogu.' : 'Risinātājs pašlaik nav sasniedzams. Spied meklēšanas pogu, lai mēģinātu vēlreiz.';
  }
  async function checkService() {
    if (!serviceCheck && !serviceAvailable && ['http:', 'https:'].includes(location.protocol)) {
      serviceCheck = (async () => {
        try {
          const response = await fetch('/api/scanner-info', {
            cache: 'no-store', headers: {Accept: 'application/json'}, signal: AbortSignal.timeout(12000)
          });
          if (response.ok && response.headers.get('Content-Type')?.includes('application/json')) {
            const info = await response.json();
            serviceState = info.state || 'unknown';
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
  async function requestScan(construction, policy, domain, ar) {
    const response = await fetch('/api/scan', {
      method: 'POST', headers: {'Content-Type': 'application/json', Accept: 'application/json'},
      body: JSON.stringify({construction, policy, domain, ar}), signal: AbortSignal.timeout(90000)
    });
    const data = response.headers.get('Content-Type')?.includes('application/json') ? await response.json() : {};
    return {response, data};
  }
  async function search() {
    if (searchActive) return;
    if (!serviceAvailable) await checkService();
    if (!serviceAvailable || searchActive) return;
    const input = el('construction-input').value;
    const policy = el('engine-policy').value;
    const domain = el('engine-domain').value, ar = el('engine-algebra').value;
    const current = ++revision;
    const started = Date.now();
    searchActive = true;
    state('Meklē pierādījumu', 'neutral');
    updateSearchControls();
    el('goal-text').textContent = input.split('?').at(1)?.trim() || 'Pārbauda ievadi';
    el('result-text').textContent = el('engine-policy').selectedOptions[0].textContent;
    draw([], [], 'Zīmējums parādīsies, ja risinātājs iegūs koordinātas.');
    readings([['Pagājušais laiks', '0 s']]);
    const tick = setInterval(() => {
      if (current === revision) readings([['Pagājušais laiks', Math.floor((Date.now() - started) / 1000) + ' s']]);
    }, 1000);
    try {
      const {response, data: json} = await requestScan(input, policy, domain, ar);
      if (current !== revision) return;
      if (!response.ok) {
        const label = response.status === 400 ? 'Pārbaudi ievadi' : response.status === 429 ? 'Risinātājs ir aizņemts' : 'Meklēšana neizdevās';
        showError(label, json.error || (response.status === 429 ? 'Pagaidi brīdi un mēģini vēlreiz.' : 'Risinātājs nevarēja apstrādāt šo pieprasījumu.'));
        return;
      }
      showSearchResult(json);
    } catch (error) {
      if (current === revision) showError('Meklēšana neizdevās', 'Neizdevās nolasīt risinātāja atbildi. ' + error.message);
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
    draw([], [], 'Šai ievadei nav zīmējuma.');
  }
  function scan() {
    if (mode === 'engine') return search();
    try {
      if (mode === 'records') inspectRecord();
      else checkMidpoints();
    } catch (error) {
      showError('Pārbaudi ievadi', error.message);
    }
  }
  function pending() {
    revision++;
    state('Gatavs', 'neutral');
    updateSearchControls();
    el('goal-text').textContent = 'Gaida pārbaudi';
    const prompt = {
      live: 'Lai pārbaudītu ievadīto konstrukciju, spied «Pārbaudīt».',
      engine: 'Sāc ievadītās konstrukcijas pārbaudi.',
      records: 'Ielādē ierakstu, lai apskatītu rezultātu ar šiem iestatījumiem.'
    };
    el('result-text').textContent = prompt[mode];
    readings([]);
    el('trace').textContent = '';
    el('transcript').open = false;
    draw([], [], 'Zīmējums parādīsies pēc pārbaudes.');
  }
  function chooseExample() {
    if (mode === 'records') {
      selectWitness(records.find(row => row.id === el('example').value));
    } else {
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
    el('archive-filter').hidden = !recorded;
    el('example').disabled = false;
    el('engine-fields').hidden = !engine;
    el('midpoint-help').hidden = engine;
    el('construction-input').setAttribute('aria-describedby', engine ? 'engine-help' : 'input-help');
    el('scan').disabled = false;
    el('scan').querySelector('span').textContent = engine ? 'Meklēt pierādījumu' : recorded ? 'Ielādēt ierakstu' : 'Pārbaudīt';
    el('example').replaceChildren();
    if (recorded) {
      const [id, rules, policy] = examplesFromArchive[location.hash] || examplesFromArchive['#sessturis'];
      el('rules').value = rules;
      el('policy').value = policy;
      el('use-ar').checked = true;
      el('level-filter').value = 'all';
      filterArchive(id);
      return;
    }
    const choices = engine ? searchExamples : examples;
    choices.forEach(([label], i) => el('example').add(new Option(label, String(i))));
    const custom = new Option('Lietotāja konstrukcija', 'custom');
    custom.disabled = true;
    el('example').add(custom);
    const previous = drafts.get(mode);
    el('example').value = previous?.example || '0';
    el('construction-input').value = previous?.text ?? choices[0][1];
    if (engine && reset) {
      el('engine-policy').value = 'deduction';
      el('engine-domain').value = 'full';
      el('engine-algebra').value = 'all';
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
  for (const key of ['rules', 'use-ar', 'level-filter'])
    el(key).onchange = () => filterArchive(el('example').value);
  el('policy').onchange = () => { if (!el('example').disabled) inspectRecord(); };
  for (const key of ['engine-policy', 'engine-domain', 'engine-algebra'])
    el(key).onchange = pending;
  el('labels').onchange = () => {
    if (lastFigure)
      draw(...lastFigure);
  };
  globalThis.ZpdArchive = Object.freeze({
    records, ruleLabel: proofRuleLabel, requestScan,
    outcomeLabel: status => Object.hasOwn(searchLabels, status) ? searchLabels[status] : String(status),
    figure(row, path) {
      const auxiliary = path.run.aux.flatMap(a => a.clauses);
      const {coords, edges} = traceGeometry(row.input, path.run.proof, auxiliary, undefined, row.id);
      if (!coords.length) return null;
      const picture = document.createElementNS(ns,'svg');
      picture.setAttribute('viewBox','0 0 620 350');
      picture.setAttribute('role','img');
      paintFigure(picture, coords, edges, [], true, '');
      return picture;
    },
    open(row,path) {
      el('single-workbench').open = true;
      setMode('records');
      const [setting, policy] = path.config.split('-');
      el('rules').value = setting.replace(/_no_ar$/, '');
      el('use-ar').checked = !setting.endsWith('_no_ar');
      el('policy').value = policy;
      el('level-filter').value = 'all';
      filterArchive(row.id);
      el('scanner').scrollIntoView();
      el('proof-frame').focus({preventScroll:true});
    }
  });
  function openArchiveExample() {
    if (!Object.hasOwn(examplesFromArchive, location.hash) || !records.length) return false;
    el('single-workbench').open = true;
    setMode('records', true);
    el('scanner').scrollIntoView();
    return true;
  }
  window.addEventListener('hashchange', openArchiveExample);
  if (!openArchiveExample()) setMode('live');
})();
