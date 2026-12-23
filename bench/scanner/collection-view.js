(() => {
  'use strict';
  const el = id => document.getElementById(id);
  const api = globalThis.ZpdCollection, viewer = globalThis.ZpdArchive;
  const catalog = JSON.parse(el('domain-data').textContent);
  const index = api.indexRecords(viewer.records,catalog.domains);
  const params = new URLSearchParams(location.search);
  const topic = el('collection-topic'), algebra = el('collection-algebra'), kind = el('collection-kind');
  const search = el('collection-search'), includeAll = el('collection-all');
  const limitInputs = [
    {key:'groupCount', param:'grupas', input:el('limit-groups')},
    {key:'algebraCount', param:'ar-skaits', input:el('limit-algebra')},
    {key:'auxiliaryPoints', param:'punkti', input:el('limit-points')},
    {key:'chain', param:'kede', input:el('limit-chain')},
  ];
  for (const {param,input} of limitInputs) {
    const value = params.get(param);
    if (input.options ? [...input.options].some(option => option.value === value) :
      value !== null && /^\d+$/.test(value) && Number.isSafeInteger(Number(value))) input.value=value;
  }
  function selectedLimit(input) {
    const value = Number(input.value);
    return input.value !== '' && input.validity.valid && Number.isSafeInteger(value) ? value : null;
  }
  el('collection-limits').open = limitInputs.some(({input})=>input.value !== '');
  let results = [], active, pathIndex = 0, selection;
  function element(tag,text,className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }
  function selectOptions(input, values, preferred) {
    input.replaceChildren();
    const groups = new Map();
    for (const opt of values) {
      let parent = input;
      if (opt.group) {
        if (!groups.has(opt.group)) {
          const group = element('optgroup'); group.label = opt.group; input.append(group); groups.set(opt.group,group);
        }
        parent = groups.get(opt.group);
      }
      parent.append(new Option(opt.label,opt.id));
    }
    if (values.some(row => row.id === preferred)) input.value = preferred;
  }
  selectOptions(topic,catalog.domains,params.get('tema') || 'full');
  selectOptions(algebra,catalog.algebra,params.get('algebra') || 'all');
  selectOptions(el('engine-domain'),catalog.domains,'full');
  selectOptions(el('engine-algebra'),catalog.algebra,'all');
  function domain() { return catalog.domains.find(d=>d.id===topic.value); }
  function allowMode() {
    const measured = domain().archived && ['all','none'].includes(algebra.value);
    kind.options[0].disabled = !measured;
    if (!measured && kind.value==='merits') kind.value='tikai';
  }
  allowMode();
  if ([...kind.options].some(o=>!o.disabled && o.value===params.get('atlase'))) kind.value=params.get('atlase');
  if (params.get('skats')==='prezentacija') document.documentElement.classList.add('stage-view');
  function ruleName(id) {
    if (id==='AR:angles') return 'Leņķu algebra';
    if (id==='AR:ratios') return 'Garumu attiecību algebra';
    return viewer.ruleLabel(id);
  }
  function groupCountText(n) {
    return n + (n === 1 ? ' grupa' : ' grupas');
  }
  function status(item) {
    if (item.paths.length) {
      const d = item.paths[0].difficulty;
      return groupCountText(d.groupCount)+', ķēde '+d.chain;
    }
    if (selection.kind==='merits') return 'Šajā režīmā soļu nav';
    return item.hasTrace ? 'Pieraksts neatbilst atlasei' : 'Arhīvā soļu nav';
  }
  function linkFor(item,path) {
    const url = new URL(location.href);
    url.searchParams.set('tema',selection.domain.id);
    url.searchParams.set('algebra',selection.algebra);
    url.searchParams.set('atlase',selection.kind);
    for (const {param,input} of limitInputs) {
      const value = selectedLimit(input);
      if (value !== null) url.searchParams.set(param,String(value));
      else url.searchParams.delete(param);
    }
    url.searchParams.set('ieraksts',item.row.id);
    if (path) url.searchParams.set('cels',path.run.footprint.signature);
    else url.searchParams.delete('cels');
    if (!item.paths.length) url.searchParams.set('parejie','ja'); else url.searchParams.delete('parejie');
    url.hash='atlase';
    return url;
  }
  function list(filtered) {
    const holder = el('collection-rows');
    holder.replaceChildren();
    for (const item of filtered) {
      const li=element('li'), button=element('button');
      button.type='button';
      button.setAttribute('aria-current',String(item===active));
      button.dataset.item=item.row.id;
      const label=item.row.label.split(' · ');
      button.append(element('strong',item.row.title),element('small',label.slice(1,-1).join(' · ')+' · '+status(item)));
      button.onclick=()=>{active=item;pathIndex=0;list(filtered);detail();holder.querySelector('[aria-current=true]').focus({preventScroll:true});};
      li.append(button);holder.append(li);
    }
    const empty=el('collection-empty');
    empty.hidden=!!filtered.length;
    empty.textContent=search.value ? 'Pēc ievadītā teksta ierakstu nav.' : 'Šiem nosacījumiem atbilstoša pieraksta nav. Maini tēmu, algebru vai atlases veidu.';
  }
  function visible(preferred, signature) {
    const text=search.value.toLocaleLowerCase('lv').trim();
    const matches=results.filter(item=>(includeAll.checked || item.paths.length) &&
      (!text || (item.row.title+' '+item.row.label+' '+item.row.statement).toLocaleLowerCase('lv').includes(text)));
    active=matches.find(item=>item.row.id===preferred) || matches[0];
    pathIndex=Math.max(0, active?.paths.findIndex(path=>path.run.footprint.signature===signature) ?? 0);
    list(matches);detail();
  }
  function showDomain() {
    const {domain,algebra} = selection;
    el('domain-name').textContent = domain.label;
    const mode = catalog.algebra.find(row => row.id === algebra);
    el('domain-description').textContent = domain.description + ' ' + mode.description;
    const list = el('domain-statements');list.replaceChildren();
    for (const id of domain.rules) {
      const row = element('li'), statement = catalog.statements[id];
      row.append(element('strong',ruleName(id)));
      if (statement) row.append(element('code',statement.join(' → ')));
      list.append(row);
    }
  }
  el('temas-likumi').ontoggle = () => {if (el('temas-likumi').open) showDomain();};
  function scan(id, signature) {
    const selected = domain();
    const limits = Object.fromEntries(limitInputs.map(({key,input})=>[key,selectedLimit(input)])
      .filter(([,value])=>value !== null));
    selection={domain:selected,algebra:algebra.value,kind:kind.value};
    if (el('temas-likumi').open) showDomain();
    results=api.scanCollection(index,selected,algebra.value,kind.value,limits);
    results.sort((a,b)=>Number(!!b.paths.length)-Number(!!a.paths.length) || a.row.label.localeCompare(b.row.label,'lv',{numeric:true}));
    const total=results.length, count=results.filter(r=>r.paths.length).length;
    el('collection-count').textContent=count+' no '+total+' ierakstiem'+(kind.value==='merits'?' ar atrastiem soļiem':' atbilst atlasei');
    el('collection-description').textContent=kind.value==='merits' ?
      'Sākotnējais eksperiments. Redzami saglabātie ceļi trīs meklēšanas veidos.' :
      kind.value==='tikai' ? 'Pārskatīti saglabātie soļi. Visas tajos nosauktās teorēmas un algebras paņēmieni ir atļauti atlasē.' :
        'Pārskatīti saglabātie soļi. Katrā atlasītajā ceļā lietota vismaz viena šīs tēmas teorēma un tikai atļautā algebra.';
    el('collection-form').removeAttribute('data-pending');
    document.querySelector('.scan-coverage i').style.width=(total?100*count/total:0)+'%';
    el('collection-download').disabled=!total;
    visible(id,signature);
  }
  function detail() {
    const card=el('collection-card');
    for (const id of ['collection-route','collection-student-scores','collection-difficulty','collection-methods','collection-metrics','collection-figure','collection-link-status']) el(id).replaceChildren();
    for (const id of ['collection-inspect','collection-details']) el(id).hidden=true;
    el('collection-link').hidden=!active;
    card.removeAttribute('data-item');
    if (!active) {
      el('collection-choice').textContent='';el('collection-subject').textContent='Nav atlasīta uzdevuma';
      el('collection-statement').textContent='Izvēlies citu tēmu vai iekļauj pārējos ierakstus, lai aplūkotu to iznākumus.';
      return;
    }
    const row=active.row, path=active.paths[pathIndex];
    card.dataset.item=row.id;
    el('collection-choice').textContent=row.label;
    el('collection-subject').textContent=row.title;
    el('collection-statement').textContent=row.statement;
    const source=element('a','Oriģināls');source.href=row.source_url;source.className='official-source';
    el('collection-statement').append(document.createTextNode(' '),source);
    if (row.observed_scores) {
      const observed = row.observed_scores;
      const scores = el('collection-student-scores');
      const scoreSource = element('a','Punktu avots');
      scoreSource.href = observed.source;
      const format = new Intl.NumberFormat('lv',{maximumFractionDigits:2});
      scores.append(element('h4','Dalībnieku rezultāti'),
        element('p','Vidēji '+format.format(observed.mean)+' no '+observed.max_points+
          ' punktiem. Pilns vērtējums '+format.format(observed.full_marks_percent)+' % no '+observed.participants+
          ' dalībniekiem. '),scoreSource);
    }
    if (!path) {
      el('collection-methods').append(element('p',active.hasTrace ?
        'Citā režīmā ir saglabāts risinājuma pieraksts. Maini atlasi, lai to apskatītu.' :
        'Šajā eksperimentā risinājuma soļus neieguva. Bez tiem paņēmienu biežumu un dažādību nevar aprēķināt.'));
      return;
    }
    const footprint=path.run.footprint, p=api.profile(index,path);
    const route=el('collection-route');
    if (active.paths.length>1) {
      const label=element('label','Izvēlētais pieraksts '), menu=element('select');
      for (const [i,r] of active.paths.entries()) {
        const label = (i+1)+'. ceļš, '+groupCountText(r.difficulty.groupCount)+', ķēde '+r.difficulty.chain;
        menu.add(new Option(label+(r.pareto?' (Pareto)':''),String(i)));
      }
      menu.value=String(pathIndex);
      menu.onchange=()=>{pathIndex=Number(menu.value);detail();el('collection-route').querySelector('select')?.focus();};
      label.append(menu);route.append(label);
    } else route.append(element('span','Viens atbilstošs risinājuma pieraksts'));
    if (path.pareto && active.paths.length > 1)
      route.append(element('span','Pareto ceļš starp parādītajiem pierakstiem'));
    const d = path.difficulty;
    const difficulty = el('collection-difficulty');
    difficulty.append(element('h4','Risinājuma sarežģītības profils'));
    const measures = element('dl',undefined,'difficulty-measures');
    for (const [label,value] of [
      ['Teorēmu grupas',d.groupCount], ['Algebras veidi',d.algebraCount],
      ['Palīgpunkti',d.auxiliaryPoints], ['Garākā ķēde',d.chain],
    ]) {
      const metric = element('div');
      metric.append(element('dt',label),element('dd',value ?? '—'));
      measures.append(metric);
    }
    difficulty.append(measures);
    const groups = d.themes.map(t=>t.label).concat(d.outside.map(id=>ruleName(id)+' (ārpus kataloga)'));
    if (groups.length) difficulty.append(element('p',groups.join(', '),'difficulty-groups'));
    const fig=viewer.figure(row,path);
    if (fig) el('collection-figure').append(fig);
    const chart=el('collection-methods');
    chart.append(element('h4','Biežāk izmantotie paņēmieni'));
    const bars=element('ul',undefined,'method-bars');
    for (const method of p.uses.slice(0,3)) {
      const li=element('li'), title=element('div');
      if (method.id.startsWith('AR:')) li.className='algebra';
      title.append(element('span',ruleName(method.id)),element('strong','× '+method.count));
      const bar=element('i');bar.style.width=(100*method.count/p.uses[0].count)+'%';bar.setAttribute('aria-hidden','true');
      li.append(title,bar);bars.append(li);
    }
    if (p.uses.length) chart.append(bars);
    else chart.append(element('p','Pierakstā nav nosaukta neviena teorēma vai algebras metode.'));
    const metrics=el('collection-metrics');
    metrics.append(element('p','Atšķirīgi paņēmieni: '+p.uses.length+'. Kopā '+p.total+' teorēmu un algebras lietojumi, no tiem '+p.repeats+' ir jau lietota paņēmiena atkārtojumi. Vienu teorēmu var pamatoti izmantot vairākos soļos.'));
    metrics.append(element('p','Garākā pamatojuma ķēde: '+footprint.chain+' soļi. No '+footprint.steps+' numurētajiem soļiem '+footprint.goal_steps+' ir saistīti ar mērķi caur pierakstā norādītajām atsaucēm.'));
    if (p.rarest) metrics.append(element('p','Retāk sastopamais paņēmiens šajā ceļā: '+ruleName(p.rarest.id)+'. Tas parādās '+p.rarest.cases+' no '+p.referenceSize+' arhīva ierakstiem ar nolasāmiem soļiem, vērtējot visus sākotnējos režīmus.'));
    metrics.append(element('p','Atšķirīgu pierakstu skaits atlasē: '+active.paths.length+'. Atšķirīgu paņēmienu kopu skaits: '+active.repertoireCount+'. Vienādu pierakstu, kurš atkārtojies vairākos režīmos, ieskaita vienreiz.'));
    metrics.append(element('p','Teorēmu grupu skaits ir mazākais kataloga tēmu skaits, kas aptver visas pierakstā nosauktās teorēmas. Katru nekategorizētu likumu skaita atsevišķi. Pareto ceļam parādītajos pierakstos nav cita ceļa ar mazāku kādu rādītāju, kuram visi pārējie rādītāji būtu tikpat mazi vai mazāki.'));
    const all=element('ul');for (const m of p.uses) all.append(element('li',ruleName(m.id)+' × '+m.count));metrics.append(all);
    metrics.append(element('p','Skaitļi raksturo saglabātos soļus. Matemātiskā pamatojuma pārbaude un grūtības skolēnam ir atsevišķi vērtējumi.'));
    el('collection-inspect').hidden=false;el('collection-details').hidden=false;
    el('collection-inspect').onclick=()=>viewer.open(row,path);
  }
  function csv() {
    const header=['Ieraksta ID','Uzdevums','Olimpiādes ieraksts','Oriģinālavots','Tēma','Algebra','Atlase','Iznākums',
      'Atbilstošie pieraksti','Paņēmienu kopas','Izvēlētā ceļa paņēmieni','Atkārtojumi','Garākā pamatojuma ķēde','Atvērt atlasē',
      'Teorēmu grupu skaits','Teorēmu grupas','Algebras veidu skaits','Palīgpunkti','Pareto ceļš',
      'Dalībnieki','Vidējie punkti','Maksimālie punkti','Pilns vērtējums (%)','Punktu avots'];
    const rows=results.map(item=>{
      const path=item===active ? item.paths[pathIndex] : item.paths[0];
      const p=path ? api.profile(index,path) : null;
      const d=path?.difficulty, observed=item.row.observed_scores;
      return [item.row.id,item.row.title,item.row.label,item.row.source_url,selection.domain.id,selection.algebra,selection.kind,
        status(item),item.paths.length,item.repertoireCount,p?.uses.map(m=>ruleName(m.id)+' × '+m.count).join(' | ') || '',
        p?.repeats ?? '',d?.chain ?? '',linkFor(item,path).href,
        d?.groupCount ?? '',d?.themes.map(t=>t.label).concat(d.outside.map(ruleName)).join(' | ') ?? '',
        d?.algebraCount ?? '',d?.auxiliaryPoints ?? '',path?.pareto == null ? '' : (path.pareto ? 'jā' : 'nē'),
        observed?.participants ?? '',observed?.mean ?? '',observed?.max_points ?? '',observed?.full_marks_percent ?? '',
        observed?.source ?? ''];
    });
    const quote=s=>'"'+String(s).replaceAll('"','""')+'"';
    const blob=new Blob(['\uFEFF'+[header,...rows].map(r=>r.map(quote).join(',')).join('\r\n')+'\r\n'],{type:'text/csv;charset=utf-8'});
    const url=URL.createObjectURL(blob), a=element('a');a.href=url;a.download='skenera-atlase-'+selection.domain.id+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
  }
  el('collection-form').onsubmit=e=>{e.preventDefault();scan(active?.row.id);};
  function onControl() {
    allowMode();scan(active?.row.id);
  }
  topic.onchange=onControl;algebra.onchange=onControl;kind.onchange=onControl;
  for (const {input} of limitInputs) input.onchange=onControl;
  includeAll.onchange=()=>visible(active?.row.id);search.oninput=()=>visible(active?.row.id);
  el('collection-download').onclick=csv;
  el('collection-link').onclick=async()=>{
    if (!active) return;
    const url=linkFor(active,active.paths[pathIndex]).href;
    try{await navigator.clipboard.writeText(url);el('collection-link-status').textContent='Saite nokopēta.';}
    catch{const input=element('input');input.type='text';input.readOnly=true;input.value=url;el('collection-link-status').replaceChildren(input);input.select();}
  };
  if (params.get('parejie')==='ja') includeAll.checked=true;
  scan(params.get('ieraksts'),params.get('cels'));
  if (params.get('skats') === 'prezentacija' && window.parent !== window)
    window.parent.postMessage('zpd-scanner-ready',location.protocol === 'file:' ? '*' : location.origin);
})();
