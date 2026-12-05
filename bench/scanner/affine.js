// Replay a midpoint construction from its text, independently of the live scanner.
(() => {
  'use strict';

  const shapeSize = new Map([['free', 1], ['segment', 2], ['triangle', 3], ['quadrangle', 4]]);
  const goalSize = new Map([['para', 4], ['coll', 3], ['cong', 4], ['midp', 3]]);
  const upper = name => name.toUpperCase();
  const minus = (a, b) => [a[0] - b[0], a[1] - b[1]];
  const cross = (a, b) => a[0] * b[1] - a[1] * b[0];
  const norm2 = a => a[0] * a[0] + a[1] * a[1];
  const same = (a, b) => a[0] === b[0] && a[1] === b[1];

  function parse(input) {
    if (typeof input !== 'string' || input.length > 5000)
      throw Error('Konstrukcijas garums nedrīkst pārsniegt 5000 rakstzīmju.');
    const parts = input.trim().toLowerCase().split('?');
    if (parts.length !== 2)
      throw Error('Starp konstrukciju un pierādāmo apgalvojumu liec jautājuma zīmi.');
    const clauses = parts[0].split(';').map(s => s.trim()).filter(Boolean);
    if (!clauses.length || clauses.length > 64)
      throw Error('Ievadi no vienas līdz 64 konstrukcijām.');
    const steps = [], free = [], source = new Map();
    for (const clause of clauses) {
      const sides = clause.split('=').map(s => s.trim());
      if (sides.length !== 2 || !sides[0] || !sides[1])
        throw Error('Pa kreisi no vienādības zīmes ieraksti jauno punktu nosaukumus.');
      const names = sides[0].split(/\s+/), [op, ...args] = sides[1].split(/\s+/);
      if (new Set(names).size !== names.length ||
          names.some(n => !/^[a-z][a-z0-9_]{0,11}$/.test(n) || source.has(n)))
        throw Error('Katram punktam vajadzīgs atšķirīgs nosaukums līdz 12 rakstzīmēm, kas sākas ar burtu.');
      let parents = [];
      if (shapeSize.has(op)) {
        if (names.length !== shapeSize.get(op) || names.join(' ') !== args.join(' '))
          throw Error('Atkārto punktu nosaukumus tādā pašā secībā aiz ' + op + '.');
        free.push(...names);
      } else if (op === 'midpoint') {
        if (names.length !== 1 || args.length !== 3 || names[0] !== args[0] ||
            !source.has(args[1]) || !source.has(args[2]))
          throw Error('Viduspunktam jānorāda divi iepriekš definēti galapunkti.');
        parents = args.slice(1);
      } else {
        throw Error('Šī pārbaude neatbalsta konstrukciju «' + op + '».');
      }
      steps.push({op, names, parents});
      for (const n of names) source.set(n, steps.length);
    }
    const [op, ...args] = parts[1].trim().split(/\s+/);
    if (goalSize.get(op) !== args.length || args.some(n => !source.has(n)))
      throw Error('Norādi vienu mērķi (para, cong, coll vai midp) ar atbilstošu skaitu definētu punktu.');
    return {steps, free, source, op, args, unit: 1n << BigInt(steps.filter(s => s.op === 'midpoint').length)};
  }

  // Eliminate constructed points backwards from a requested segment. Each
  // path contains at most one division by two per midpoint in the input.
  function segmentForm(problem, start, end) {
    const weights = new Map();
    function add(name, value) { weights.set(name, (weights.get(name) || 0n) + value); }
    add(end, problem.unit);
    add(start, -problem.unit);
    for (let i = problem.steps.length - 1; i >= 0; i--) {
      const {names, parents} = problem.steps[i];
      if (!parents.length) continue;
      const half = (weights.get(names[0]) || 0n) / 2n;
      for (const parent of parents) add(parent, half);
    }
    return problem.free.map(n => weights.get(n) || 0n);
  }

  function fraction(n, d) {
    // All denominators in this language are powers of two.
    while (d > 1n && n % 2n === 0n) { n /= 2n; d /= 2n; }
    return String(n) + (d === 1n ? '' : '/' + d);
  }

  function expression(problem, coefficients) {
    const terms = [];
    coefficients.forEach((v, i) => {
      if (v !== 0n) terms.push(fraction(v, problem.unit) + '·' + upper(problem.free[i]));
    });
    return terms.join(' + ').replaceAll(' + -', ' − ') || '0';
  }

  function goalPairs(op, args) {
    const [a, b, c, d] = args;
    return op === 'para' || op === 'cong' ? [[a, b], [c, d]] : [[a, b], [a, c], [b, c]];
  }

  // Expand the actual Cartesian goal, including the metric for congruence.
  // The result is a polynomial in independent x and y coordinates.
  function identity(problem, u, v) {
    const {free, op, unit} = problem;
    if (op === 'midp') {
      const i = u.findIndex((value, k) => value + v[k] !== 0n);
      return i < 0 ? [true, 'Katram brīvajam punktam abās koordinātās ir spēkā U + V = 0.'] :
          [false, 'Koeficients pie ' + upper(free[i]) + ' izteiksmē U + V ir ' + fraction(u[i] + v[i], unit) + '.'];
    }
    const metric = op === 'cong';
    for (let i = 0; i < free.length; i++) {
      for (let j = metric ? i : i + 1; j < free.length; j++) {
        const n = metric ? (i === j ? 1n : 2n) * (u[i] * u[j] - v[i] * v[j]) :
                           u[i] * v[j] - u[j] * v[i];
        if (n !== 0n) {
          const pair = upper(free[i]) + (metric ? ' · ' : ' × ') + upper(free[j]);
          return [false, 'Koeficients pie (' + pair + ') ir ' + fraction(n, unit * unit) + '.'];
        }
      }
    }
    return [true, metric ? 'Izteiksmē U · U − V · V visi koeficienti ir nulle, tātad garumu kvadrāti ir vienādi.' :
                           'Izteiksmē U × V visi koeficienti ir nulle, tāpēc determinants ir nulle visās pieļaujamās figūrās.'];
  }

  // Each candidate is replayed with integer arithmetic and all the declared
  // nondegeneracy conditions are checked before it can count as a witness.
  function witnessDrawing(problem, pairs, goalHolds) {
    const {steps, op, args, unit} = problem;
    const corners = goalHolds ? [[0, 0], [4, 0], [0, 4], [-1, 2]] : [[0, 0], [4, 0], [5, 3], [0, 4]];
    let randomState = 2609;
    function random(max) {
      randomState = (Math.imul(randomState, 1664525) + 1013904223) >>> 0;
      return Math.floor(randomState / 4294967296 * max);
    }
    for (let attempt = 0; attempt < (goalHolds ? 4 : 48); attempt++) {
      const points = new Map(), built = new Set(), usedFree = new Set();
      let ok = true, group = 0;
      for (const {op: construction, names, parents} of steps) {
        if (construction === 'midpoint') {
          const [a, b] = parents.map(n => points.get(n));
          if (same(a, b)) { ok = false; break; }
          points.set(names[0], [(a[0] + b[0]) / 2n, (a[1] + b[1]) / 2n]);
          built.add(names[0]);
          continue;
        }
        // Separate groups horizontally so many independent declarations do
        // not exhaust the witness budget through accidental point collisions.
        const ox = attempt ? group * 30 + random(5) : group * 7;
        const oy = attempt ? random(25) - 12 : group % 3;
        const vertices = names.map((n, i) => {
          const x = ox + (attempt ? 3 * corners[i][0] + random(5) - 2 : corners[i][0]);
          const y = oy + (attempt ? 3 * corners[i][1] + random(5) - 2 : corners[i][1]);
          const key = x + ',' + y;
          if (usedFree.has(key)) ok = false;
          usedFree.add(key);
          const p = [BigInt(x) * unit, BigInt(y) * unit];
          points.set(n, p);
          return p;
        });
        group++;
        if (vertices.length >= 3) {
          // Strictly convex vertices in declaration order also give a valid simple quadrangle.
          const turns = vertices.map((p, i) => {
            const q = vertices[(i + 1) % vertices.length], r = vertices[(i + 2) % vertices.length];
            return cross(minus(q, p), minus(r, q));
          });
          if (!turns.every(t => t > 0n) && !turns.every(t => t < 0n)) ok = false;
        }
        if (!ok) break;
      }
      if (!ok || pairs.some(([a, b]) => same(points.get(a), points.get(b)))) continue;
      const [a, b, c, d] = args.map(n => points.get(n));
      const u = minus(b, a), v = d ? minus(d, c) : minus(c, a);
      let residual;
      if (op === 'midp') {
        const x = u[0] + v[0], y = u[1] + v[1];
        if ((x === 0n && y === 0n) !== goalHolds) continue;
        residual = 'U + V = (' + fraction(x, unit) + ', ' + fraction(y, unit) + ')';
      } else {
        const metric = op === 'cong';
        const value = metric ? norm2(u) - norm2(v) : cross(u, v);
        if ((value === 0n) !== goalHolds) continue;
        residual = (metric ? 'U · U − V · V = ' : 'U × V = ') + fraction(value, unit * unit);
      }
      const exact = [], coords = [];
      for (const [name, [x, y]] of points) {
        exact.push([name, fraction(x, unit), fraction(y, unit)]);
        coords.push([name, Number(x) / Number(unit), Number(y) / Number(unit), built.has(name)]);
      }
      return {exact, coords, residual};
    }
    return null;
  }

  function verify(input) {
    const problem = parse(input), {steps, source, op, args} = problem;
    const goal = [op, ...args].join(' ');
    const assumptions = 'Brīvās virsotnes var atrasties dažādās plaknes vietās. Nogriežņu galapunkti ir atšķirīgi. ' +
        'Trijstūra virsotnes neatrodas uz vienas taisnes, bet četrstūris ir vienkāršs un nedeģenerēts. ' +
        ((op === 'coll' || op === 'midp') ? 'Trīs mērķī norādītie punkti ir atšķirīgi. ' : '') +
        (op === 'para' ? 'Paralelitātes pārbaude salīdzina virzienus un pieļauj arī sakrītošas taisnes.' : '');
    const lines = [assumptions.trim(), ''];
    const refs = names => [...new Set(names.map(n => source.get(n)))].map(i => '[' + i + ']').join(', ');
    function requireSegment(a, b) {
      const form = segmentForm(problem, a, b);
      if (form.every(v => v === 0n))
        throw Error(upper(a) + ' un ' + upper(b) + ' pēc konstrukcijas sakrīt. Šeit vajadzīgi atšķirīgi punkti.');
      return form;
    }
    steps.forEach(({op: construction, names, parents}, i) => {
      const label = '[' + (i + 1) + '] ';
      if (parents.length) {
        requireSegment(...parents);
        lines.push(label + upper(names[0]) + ' = (' + parents.map(upper).join(' + ') +
                   ') / 2 pēc viduspunkta definīcijas no ' + refs(parents) + '.');
      } else {
        lines.push(label + 'Dota konstrukcija ' + construction + ' ar punktiem ' + names.map(upper).join(', ') + '.');
      }
    });
    const pairs = goalPairs(op, args);
    const [u, v] = pairs.map(([a, b]) => requireSegment(a, b));
    const label = pair => upper(pair[1]) + ' − ' + upper(pair[0]);
    lines.push('', 'Ievieto ' + refs(args) + ' apgalvojumā ' + goal + '.',
               'U = ' + label(pairs[0]) + ' = ' + expression(problem, u),
               'V = ' + label(pairs[1]) + ' = ' + expression(problem, v));
    if (op === 'para' || op === 'coll') lines.push('Jāpierāda, ka determinants U × V ir nulle.');
    if (op === 'cong') lines.push('Jāpierāda, ka garumu kvadrātu starpība U · U − V · V ir nulle.');
    if (op === 'midp') lines.push('Pēc viduspunkta definīcijas jāpierāda U + V = 0.');
    const [proved, arithmetic] = identity(problem, u, v);
    lines.push(arithmetic);
    const witness = proved ? null : witnessDrawing(problem, pairs, false);
    const matchingDrawing = witness ? witnessDrawing(problem, pairs, true) : null;
    if (witness) {
      lines.push('', 'Pretpiemērs ar precīzām koordinātām');
      for (const [name, x, y] of witness.exact) lines.push(upper(name) + ' = (' + x + ', ' + y + ')');
      lines.push(witness.residual);
      if (matchingDrawing) {
        lines.push('', 'Otrā pieļaujamā zīmējumā apgalvojums izpildās.');
        for (const [name, x, y] of matchingDrawing.exact) lines.push(upper(name) + ' = (' + x + ', ' + y + ')');
        lines.push(matchingDrawing.residual);
      }
    } else if (!proved) {
      lines.push('Atļautajā mēģinājumu skaitā derīgu pretpiemēru neatrada.');
    }
    return {proved, status: proved ? 'verified' : witness ? 'counterexample' : 'inconclusive',
            goal, assumptions: assumptions.trim(), trace: lines.join('\n'), witness, matchingDrawing};
  }

  globalThis.ZpdAffine = Object.freeze({verify});
})();
