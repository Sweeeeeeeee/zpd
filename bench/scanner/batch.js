// Each line is a separate problem; a bad line cannot hide results for the others.
(() => {
  'use strict';
  const el=id=>document.getElementById(id);
  const input=el('collection-input'), status=el('batch-status'), output=el('batch-output');
  const limit=100, byteLimit=256000;
  let revision=0;
  function clear(){revision++;status.textContent='';output.replaceChildren();el('collection-verify').disabled=false;}
  input.addEventListener('input',clear);
  el('collection-format').onclick=()=>{
    if (input.value.trim()) {input.focus();status.textContent='Lai ievietotu paraugu, vispirms iztīri ievades lauku.';return;}
    input.value='a b = segment a b; m = midpoint m a b ? cong a m m b\na b c = triangle a b c; m = midpoint m a b ? coll a m c';
    clear();input.focus();
  };
  el('collection-file').onchange=async e=>{
    const file=e.target.files[0];if (!file) return;
    if (file.size>byteLimit){status.textContent='Datne pārsniedz 256 kB.';e.target.value='';return;}
    clear();const current=revision;
    try{const text=await file.text();if(current===revision){input.value=text;status.textContent='Datne ielādēta. Spied «Pārbaudīt sarakstu».';}}
    catch{if(current===revision) status.textContent='Datni neizdevās nolasīt.';}
    e.target.value='';
  };
  el('collection-verify').onclick=async()=>{
    clear();
    const lines=input.value.split(/\r?\n/).map((text,index)=>({text:text.trim(),number:index+1})).filter(line=>line.text);
    if (!lines.length || lines.length>limit || input.value.length>byteLimit) {
      status.textContent='Ievadi no 1 līdz 100 uzdevumiem, katru savā rindā (līdz 256 kB kopā).';return;
    }
    const current=revision, counts={verified:0,counterexample:0,other:0};
    el('collection-verify').disabled=true;
    for (const [i,line] of lines.entries()) {
      if (current!==revision) return;
      const li=document.createElement('li'), card=document.createElement('details'), title=document.createElement('summary'), proof=document.createElement('pre');
      let verdict;
      try {
        const result=globalThis.ZpdAffine.verify(line.text);
        verdict={verified:'Apgalvojums pamatots',counterexample:'Atrasts pretpiemērs',inconclusive:'Rezultāts nav noteikts'}[result.status];
        counts[result.status==='inconclusive'?'other':result.status]++;
        proof.textContent=line.text+'\n\n'+result.trace;
      } catch(error) {
        counts.other++;verdict='Pārbaude nav piemērojama';proof.textContent=line.text+'\n\n'+error.message;
      }
      title.textContent=line.number+'. rinda · '+verdict;
      card.append(title,proof);li.append(card);output.append(li);
      status.textContent='Pārbaudīti '+(i+1)+' no '+lines.length+' uzdevumiem.';
      await new Promise(resolve=>setTimeout(resolve,0));
    }
    if (current!==revision) return;
    status.textContent='Pamatoti: '+counts.verified+' · ar pretpiemēru: '+counts.counterexample+' · bez vērtējuma: '+counts.other+'. Atver rindu, lai apskatītu pamatojumu.';
    el('collection-verify').disabled=false;
  };
})();

// Read the same report that the command-line collection scan writes. Only
// display a profile when the saved transcript parser supplied usable counts.
(() => {
  'use strict';
  const fileInput = document.getElementById('report-file');
  const status = document.getElementById('report-status');
  const output = document.getElementById('report-results');
  const catalog = JSON.parse(document.getElementById('domain-data').textContent);
  const difficulty = ZpdCollection.makeDifficultyProfile(catalog.domains);
  const domainLabels = new Map(catalog.domains.map(row => [row.id, row.label]));
  const algebraLabels = new Map(catalog.algebra.map(row => [row.id, row.label]));
  function node(tag, text) {
    const element = document.createElement(tag);
    if (text !== undefined) element.textContent = text;
    return element;
  }
  function counts(table) {
    return table && typeof table === 'object' && !Array.isArray(table) &&
      Object.values(table).every(n => Number.isSafeInteger(n) && n > 0 && n < 1000000);
  }
  function footprint(record) {
    const f = record.result.footprint;
    if (f?.status !== 'parsed' || !counts(f.rules) || !counts(f.algebra) ||
        !Number.isSafeInteger(f.steps) || !Number.isSafeInteger(f.chain) || f.chain < 1 || f.chain > f.steps) return null;
    return f;
  }
  function groupRows(data) {
    if (!Array.isArray(data?.results) || !data.results.length || data.results.length > 20000)
      throw Error('Datnē jābūt no 1 līdz 20 000 skenera rezultātu rindām.');
    const groups = new Map();
    for (const row of data.results) {
      if (!row || !['id','domain','ar_mode','policy'].every(k => typeof row[k] === 'string' && row[k].length > 0) ||
          typeof row.result?.status !== 'string') throw Error('Rindā trūkst uzdevuma, meklēšanas iestatījumu vai rezultāta.');
      const key = JSON.stringify([row.domain,row.ar_mode,row.policy]);
      if (!groups.has(key)) groups.set(key,new Map());
      const group = groups.get(key);
      if (group.has(row.id)) throw Error('Vienā režīmā atkārtojas tas pats uzdevuma identifikators.');
      group.set(row.id,row);
    }
    return groups;
  }
  const methodLabel = id => id === 'AR:angles' ? 'Leņķu algebra' : id === 'AR:ratios' ?
    'Garumu attiecību algebra' : globalThis.ZpdArchive.ruleLabel(id);
  function show(groups, target = output, imported = true) {
    const select = node('select'), label = node('label','Mērījuma iestatījumi '), list = node('ol'), summary = node('p');
    const sharedMethods = node('p');
    for (const key of groups.keys()) {
      const [domain,algebra,policy] = JSON.parse(key);
      select.add(new Option([domainLabels.get(domain) || domain, algebraLabels.get(algebra) || algebra,
        {deduction:'Dotie punkti',one_point:'Viena palīgpunkta meklēšana'}[policy] || policy].join(' · '),key));
    }
    const paging = node('div'), previous = node('button','Iepriekšējie'), next = node('button','Nākamie'), position = node('span');
    previous.type = next.type = 'button';paging.className='report-paging';paging.append(previous,position,next);
    let offset = 0;
    const pageSize = 25;
    label.append(select);target.replaceChildren(label,summary,sharedMethods,list,paging);
    function draw() {
      const rows = [...groups.get(select.value).values()];
      const found = rows.filter(r => footprint(r));
      const frequencies = new Map();
      for (const row of found) for (const [id] of ZpdCollection.methods(footprint(row)))
        frequencies.set(id,(frequencies.get(id) || 0) + 1);
      summary.textContent = 'Nolasāmi risinājuma soļi: ' + found.length + ' no ' + rows.length +
        ' uzdevumiem. ' + (imported ? 'Datnē norādīti neatkarīgi pārbaudīti pierādījumi: ' : 'Neatkarīgi pārbaudīti pierādījumi: ') +
        rows.filter(row => row.result.independently_verified === true).length + '.';
      sharedMethods.hidden = found.length < 2 || !frequencies.size;
      if (!sharedMethods.hidden) {
        const shared = [...frequencies.values()].filter(count => count > 1).length;
        let highest = 0;
        for (const count of frequencies.values()) highest = Math.max(highest, count);
        const leaders = [...frequencies].filter(([,count]) => count === highest);
        sharedMethods.textContent = 'Dažādi paņēmieni visā atlasē: ' + frequencies.size + '. ' +
          (shared ? 'Vairākos uzdevumos sastopamo paņēmienu skaits: ' + shared + '.' : 'Katrs paņēmiens sastopams tikai vienā uzdevumā.');
        if (highest > 1 && leaders.length === 1)
          sharedMethods.textContent += ' Visbiežāk sastopamais paņēmiens ir ' + methodLabel(leaders[0][0]) +
            ' (' + highest + ' no ' + found.length + ' uzdevumiem ar soļiem).';
      }
      list.replaceChildren();list.start = offset + 1;
      paging.hidden = rows.length <= pageSize;
      previous.disabled = offset === 0;
      next.disabled = offset + pageSize >= rows.length;
      position.textContent = (offset + 1) + '–' + Math.min(rows.length,offset + pageSize) + ' no ' + rows.length;
      for (const row of rows.slice(offset,offset + pageSize)) {
        const fp = footprint(row), li = node('li'), card = node('details');
        card.append(node('summary',row.id + ' · ' + (fp ? 'Ir risinājuma soļi' : 'Nav nolasāmu soļu')));
        if (fp) {
          const profile = difficulty(fp,row.result.trace_level);
          const methods = ZpdCollection.methods(fp).sort((a,b) => b[1] - a[1]);
          const repeats = methods.reduce((sum,pair) => sum + pair[1] - 1,0);
          card.append(node('p','Teorēmu grupas: ' + profile.groupCount + '. Algebras veidi: ' + profile.algebraCount +
            '. Pievienotie punkti: ' + (profile.auxiliaryPoints ?? 'nav zināms') + '. Garākā pamatojuma ķēde: ' + profile.chain + '.'));
          const themes = profile.themes.map(theme => theme.label).concat(profile.outside.map(methodLabel));
          if (themes.length) card.append(node('p',themes.join(', ')));
          card.append(node('p','Dažādi paņēmieni: ' + methods.length + '. Atkārtojumi: ' + repeats + '.'));
          const detail = node('ul');
          for (const [id,n] of methods) detail.append(node('li',methodLabel(id) + ' × ' + n +
            ' · izmantots ' + frequencies.get(id) + ' no ' + found.length + ' uzdevumiem ar soļiem šajā režīmā.'));
          card.append(detail);
        } else card.append(node('p',ZpdArchive.outcomeLabel(row.result.status) + '.'));
        if (row.result.error) card.append(node('p',row.result.error));
        if (row.result.proof) card.append(node('pre',row.result.proof));
        li.append(card);list.append(li);
      }
    }
    select.onchange = () => {offset = 0;draw();};
    previous.onclick = () => {offset -= pageSize;draw();};
    next.onclick = () => {offset += pageSize;draw();};
    draw();
  }
  let revision = 0;
  fileInput.onchange = async () => {
    const current = ++revision, file = fileInput.files[0];
    output.replaceChildren();status.textContent = '';
    if (!file) return;
    try {
      if (file.size > 8 * 1024 * 1024) throw Error('Datne pārsniedz 8 MiB.');
      const groups = groupRows(JSON.parse(await file.text()));
      if (revision !== current) return;
      show(groups);status.textContent = 'Atvērta datne ' + file.name + '.';
    } catch (error) {
      if (revision === current) status.textContent = error instanceof SyntaxError ? 'Datnes saturs nav derīgs JSON.' : error.message;
    }
  };
  if (!['http:', 'https:'].includes(location.protocol)) return;
  const el = id => document.getElementById(id);
  const server = el('batch-server'), input = el('collection-input'), progress = el('batch-progress');
  const domain = el('batch-domain'), algebra = el('batch-algebra'), policy = el('batch-policy');
  const send = el('batch-send'), stop = el('batch-stop'), save = el('batch-save');
  for (const [select, original] of [[domain, el('collection-topic')], [algebra, el('collection-algebra')]]) {
    for (const child of original.children) select.append(child.cloneNode(true));
    select.value = original.value;
  }
  server.hidden = false;
  let batch, running = false, stopRequested = false, resumeWait;
  function setRunning(value) {
    running = value;
    for (const field of [send, domain, algebra, policy, el('collection-file'), el('collection-format')]) field.disabled = value;
    input.readOnly = value;
    stop.hidden = !value;
    stop.disabled = false;
  }
  stop.onclick = () => {
    stopRequested = true;
    if (resumeWait) resumeWait();
    stop.disabled = true;
    progress.textContent = 'Pēc pašreizējās rindas skenējums apstāsies. Apstrādātās rindas varēs saglabāt.';
  };
  save.onclick = () => {
    const blob = new Blob([JSON.stringify({results:batch.results}, null, 2)], {type:'application/json'});
    const link = node('a');
    link.href = URL.createObjectURL(blob);
    link.download = 'mans-geometrijas-skenejums.json';
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1500);
  };
  send.onclick = async () => {
    if (running) return;
    const rows = input.value.split(/\r?\n/).map((text,index) => ({text:text.trim(),number:index+1})).filter(row => row.text);
    if (rows.length === 0 || rows.length > 5 || rows.some(row => row.text.length > 5000)) {
      progress.textContent = 'Ievadi no viena līdz pieciem uzdevumiem. Vienā rindā var būt līdz 5000 rakstzīmēm.';
      return;
    }
    const settings = {domain:domain.value, ar_mode:algebra.value, policy:policy.value};
    const key = JSON.stringify([rows,settings]);
    if (!batch || batch.key !== key || batch.results.length === rows.length) {
      batch = {key, results:[]};
      el('batch-profile').replaceChildren();
      save.hidden = true;
    }
    setRunning(true);
    stopRequested = false;
    let message = '';
    let busyRetries = 0;
    try {
      while (batch.results.length < rows.length && !stopRequested) {
        const row = rows[batch.results.length];
        progress.textContent = 'Skeneris izskata ' + row.number + '. rindu. Apstrādāti ' + batch.results.length + ' no ' + rows.length + '.';
        const {response,data} = await ZpdArchive.requestScan(row.text, settings.policy, settings.domain, settings.ar_mode);
        if (response.status === 429 && busyRetries < 2 && !stopRequested) {
          busyRetries++;
          progress.textContent = 'Skeneris ir aizņemts. Pēc brīža tas automātiski mēģinās vēlreiz apstrādāt ' + row.number + '. rindu.';
          await new Promise(resolve => {
            const timer = setTimeout(resolve, 12000);
            resumeWait = () => {clearTimeout(timer);resolve();};
          });
          resumeWait = undefined;
          continue;
        }
        if (!response.ok && response.status !== 400) {
          message = data.error || (response.status === 429 ? 'Skeneris ir aizņemts. Pēc brīža vari turpināt.' : 'Serveris pašlaik nevar pabeigt šo rindu.');
          break;
        }
        if (response.ok && typeof data.status !== 'string') {
          message = 'Serveris atgrieza nesaprotamu atbildi.';
          break;
        }
        const result = response.ok ? data : {status:'invalid_input',input:row.text,error:data.error || 'Pārbaudi rindas pierakstu.'};
        const goal = row.text.split('?').at(-1).trim().slice(0,80);
        batch.results.push({id:row.number + '. rinda · ' + goal, ...settings, result});
        busyRetries = 0;
        show(groupRows(batch), el('batch-profile'), false);
        save.hidden = false;
      }
    } catch {
      message = 'Pārtrūka savienojums ar skeneri. Pašreizējo rindu var nosūtīt atkārtoti.';
    } finally {
      setRunning(false);
      const finished = batch.results.length === rows.length;
      progress.textContent = [message, finished ? 'Skenējums pabeigts.' : 'Skenējums apturēts.',
        'Apstrādāti ' + batch.results.length + ' no ' + rows.length + ' uzdevumiem.'].filter(Boolean).join(' ');
      send.textContent = finished ? 'Nosūtīt sarakstu vēlreiz' : 'Turpināt skenējumu';
    }
  };
})();
