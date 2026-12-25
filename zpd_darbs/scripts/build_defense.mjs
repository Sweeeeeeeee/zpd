import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = fileURLToPath(new URL('../..', import.meta.url));
const buildDir = process.argv[2];
const runtime = process.env.ZPD_NODE_MODULES;
const skill = process.env.ZPD_PRESENTATION_SKILL;
if (!buildDir || !runtime || !skill) {
  throw new Error('Provide an output directory, ZPD_NODE_MODULES and ZPD_PRESENTATION_SKILL');
}
const { Presentation, PresentationFile, SpreadsheetFile, FileBlob } = await import(
  pathToFileURL(path.join(runtime, '@oai/artifact-tool/dist/artifact_tool.mjs')).href
);
const { default: JSZip } = await import(pathToFileURL(path.join(runtime, 'jszip/lib/index.js')).href);
const { defineLayoutSlot, fillLayoutSlot } = await import(
  pathToFileURL(path.join(skill, 'container_tools/native_layout_slots.mjs')).href
);
const { makeSpeakerNotesParagraphs } = await import(
  pathToFileURL(path.join(skill, 'container_tools/artifact_tool_utils.mjs')).href
);

const navy = '#142B3A';
const ink = '#182F40';
const teal = '#007867';
const amber = '#9F472A';
const slate = '#536878';
const mist = '#EAF2F4';
const font = 'Arial';
const blank = { style: 'solid', fill: 'none', width: 0 };
const archive = 'https://github.com/Sweeeeeeeee/zpd/tree/main/';
const modelRecord = 'results/difficulty/dec17/windows-batch.json';
const scannerRecord = 'results/difficulty/dec19/';
const circleRecord = 'results/difficulty/dec09-low-resource/summary.json';
const recoveryRecord = 'results/difficulty/dec23/scanner-budget-analysis.json';
const demoRecord = 'results/difficulty/dec17-evening/convex-hexagon-demo.json';
const lang = {
  lv: {
    title: 'Vieglu ģeometrijas\nrisinājumu skeneris',
    school: 'RTU Inženierzinātņu vidusskola',
    field: 'Dabaszinātņu nozaru grupa, datorzinātne un informātika',
    author: 'Darba autors  Aleksandrs Adrians Bičkovs',
    supervisor: 'Darba vadītājs  Artūrs Ķempelis',
    place: 'Rīga, 2026',
    headings: ['Ko nozīmē viegls risinājums?', 'Pārbaudīts piemērs ar sešstūri',
      'Hipotēze par riņķa līniju likumiem', 'Pārbaudītie pierādījumi', 'Neatrastās palīgkonstrukcijas',
      'Dalībnieku punkti un uzdevuma vieta', 'Secinājumi'],
    questions: ['Pierādījuma meklēšana', 'Palīgkonstrukcijas ieteikums', 'Dalībnieku punkti'],
    meanings: ['Vai noteiktā laikā atrastie soļi iztur pārbaudi?',
      'Vai starp četriem priekšlikumiem ir paraugs?',
      'Kādus punktus ieguva viena dalībnieku grupa?'],
    proof: ['AB = DE un pretējās malas ir paralēlas.',
      'Skeneris izmantoja trijstūru AEF un DBC līdzību. Abi mērķi pārbaudīti.'],
    goals: 'BC = EF     CD = FA',
    hypothesis: 'Vai ar riņķa līniju likumiem biežāk pietiek ar vienu tēmu?',
    circleRows: ['Abas likumu kopas', 'Tikai riņķa līniju kopa', 'Tikai pilnā kopa', 'Neviena kopa'],
    circleHeaders: ['Pilna soļu virkne ar ne vairāk kā vienu tēmu', 'Ieraksti'],
    circleLimit: 'Riņķa līniju kopa deva 7 izdrukas, pilnā kopa 5. Nevienu pilnu virkni pārbaudītājs neapstiprināja.',
    cohorts: ['Izlase', 'Pieņemti', 'Doti punkti', '+ palīgpunkts', 'Atgūšana'],
    cohortNames: ['Latvija', 'USAMO'],
    budget: 'Vienāds zīmējums un 15 sekundes katram mērķim.',
    paired: 'Atsevišķā dedukcijas pārbaudē līdz 3 sekundēm atvēlēja soļu atgūšanai. Apstiprināja vēl divus Latvijas kopumus.',
    chartName: 'Nesakritība visos 63 kontrolpunktos',
    bins: ['1 punkts', '2 punkti', '3 vai vairāk'],
    modelScope: 'Nevienā no 63 pārbaudēm paraugs nebija starp 4 ieteikumiem.',
    scoreOrder: 'Vieta atbilda punktu secībai',
    fullMarks: 'Pilni punkti 2008. gada 1. un 6. uzdevumā no tiem pašiem 535 dalībniekiem',
    human: 'Skenera pārbaudīto pierādījumu pārklājums bija par mazu pāru sakārtošanai.',
    takeaways: ['Skeneris salīdzina konkrētus risinājuma ceļus.',
      'Modeļi retāk atkārtoja vairāku punktu konstrukcijas.',
      'Par grūtību dalībniekiem liecina viņu iegūtie punkti.'],
    thanks: 'Paldies par uzmanību!',
    footers: ['Darba metodes. Trinh u. c. (2024) un Sicca u. c. (2024).',
      'LU NMS. 2022. gada Atklātā olimpiāde, 9. klases 3. uzdevums.',
      'Izstrādes arhīvs. No 64 ierakstiem atlasīti 32 ar riņķa līniju, hordu vai pieskari.',
      'Latvijas un USAMO izlase. Saucējs ietver arī pirms meklēšanas noraidītos kopumus.',
      'GenesisGeo testa kopa, Windows kontrolpunkti, 2026. gada decembris.',
      'IMO oficiālie rezultāti un LU NMS neklātienes nodarbību rezultāti.',
      'Darba dati un izpildes piemēri pieejami zpd.aniwe.me.'],
    cues: [
      '0:25. Skolotājs vēlas piemēru, kurā pietiek ar skolēniem zināmajām teorēmām. Uzdevuma tekstā šīs teorēmas var būt pat nepieminētas. Darba mērķis ir izveidot skeneri, kas meklē pašos risinājumos, un noskaidrot, ko šāda meklēšana atklāj par grūtību.',
      '0:40. Skeneris meklē soļus un salīdzina teorēmu tēmas, algebru, palīgpunktus un pamatojuma ķēdes garumu. Viena tēma var dot garu ķēdi. Modeļa pārbaudē jautājums ir cits. Vai tas iesaka zināmu palīgkonstrukciju? Dalībnieku grūtību raksturo viņu punkti konkrētā uzdevumā.',
      '0:50. Šis ir Latvijas 2022. gada Atklātās olimpiādes devītās klases trešais uzdevums. Ejam pa sešstūra robežu. Visu sešu malu vektoru summa ir nulle. Vektori AB un DE ir vienāda garuma un pretēji vērsti, tāpēc to summa ir nulle. Pārējo divu pāru summas atrodas uz neparalēlām taisnēm. Lai to summa būtu nulle, katrai jābūt nullei. Skeneris abus mērķus apstiprināja ar savu soļu virkni.',
      '0:55. Hipotēze paredzēja, ka šaurāka likumu kopa biežāk dos pilnu izvedumu ar ne vairāk kā vienu tēmu. Atlasi noteica pirms mērījuma pēc trīs vārdu celmiem. Abām kopām bija vienādi punkti, viens kodols un 15 sekundes katram mērķim. Ar specializētajiem likumiem izdevās septiņi ieraksti, ar pilno kopu pieci. Abi papildu gadījumi deva izdrukas. Neatkarīgā pārbaude nevienu pilnu virkni neapstiprināja. Tāpēc šis rezultāts attiecas uz izdrukām šajā izlasē.',
      '1:00. Jaunajā izlasē pārbaudīja 30 uzdevumu kopumus. Pieņēma 24 kopumus ar 26 mērķiem. Kopumu ieskaita tikai tad, ja pārbaudītājs apstiprina katru tā mērķi. Ar dotajiem punktiem un ar atļautu palīgpunktu apstiprināja tos pašus trīs Latvijas kopumus. Arī 30 sekundes šo skaitu nemainīja. Atsevišķi pārbaudīja, vai no apļveida atkarībām var atgūt derīgus soļus. Tam veltīja līdz trim sekundēm no tām pašām 15. Apstiprināja vēl trīs mērķus divos kopumos. ASV izlasē nevienā režīmā nebija apstiprināta kopuma.',
      '0:55. Katram paraugam pārbaudīja četrus ieteikumus no katra no 63 kontrolpunktiem. Ja kaut viens ieteikums sakrita ar paraugu, to šeit vairs neskaitīja. Viena punkta grupā palika 49 no 1479, bet trīs vai vairāk punktu grupā 54 no 115. Cits derīgs palīgpunkts var nesakrist ar paraugu. Garāka apmācība vidēji palīdzēja, taču atsevišķā 186 grūti atgūstamu paraugu grupā ieguvumu nevarēja konstatēt.',
      '0:55. Sešos olimpiādes un divpadsmit mājasdarbu pāros agrākajam uzdevumam bija augstāks vidējais vērtējums. Pāriem ir kopīgi uzdevumi. Piemēram, 2008. gadā pirmajā uzdevumā pilnus punktus ieguva 321 dalībnieks, sestajā tikai 12 no tiem pašiem 535. Skenerim trūka pārbaudītu ceļu, lai šos pārus sakārtotu. Atsevišķā septiņu gadu pārbaudē, prognozējot grupu vidējos punktus, kļūda saruka no 1,21 līdz 0,51, kad uzdevuma vietai pievienoja otras dienas punktu grupu.',
      '0:35. Skeneris noder, lai atrastu risinājumu ar vajadzīgo paņēmienu. Jāskatās, vai pie tā ir arī pārbaudīts pamatojums. Modeļa sakritība rāda, cik bieži tas atkārto zināmu konstrukciju. Lai spriestu par skolēnu grūtībām, vajadzīgi viņu pašu rezultāti. Pirms aizstāvēšanas papildini runu ar paša pārbaudītu ieguldījuma un MI lietojuma piemēru.',
    ],
  },
  en: {
    title: 'A Scanner for Finding Simple\nSolutions to Geometry Problems',
    school: 'RTU Engineering High School',
    field: 'Natural sciences, computer science and informatics',
    author: 'Author  Aleksandrs Adrians Bičkovs',
    supervisor: 'Supervisor  Artūrs Ķempelis',
    place: 'Riga, 2026',
    headings: ['What makes a solution simple?', 'A verified hexagon example',
      'The circle rule hypothesis', 'Verified proofs', 'Missed auxiliary constructions',
      'Contestant marks and problem position', 'Conclusions'],
    questions: ['Proof search', 'Auxiliary proposal', 'Contestant scores'],
    meanings: ['Do the steps found within the budget pass replay?',
      'Does the reference appear among four suggestions?',
      'What marks did the same group of contestants earn?'],
    proof: ['AB = DE and opposite sides are parallel.',
      'The scanner used similar triangles AEF and DBC to verify both goals.'],
    goals: 'BC = EF     CD = FA',
    hypothesis: 'Do circle rules find more routes using at most one topic?',
    circleRows: ['Both rule sets', 'Circle rules only', 'Full set only', 'Neither set'],
    circleHeaders: ['Complete transcript using at most one topic', 'Entries'],
    circleLimit: 'Circle rules gave 7 transcripts and the full set gave 5. None passed independent replay.',
    cohorts: ['Cohort', 'Admitted', 'Given points', '+ one point', 'Recovery'],
    cohortNames: ['Latvia', 'USAMO'],
    budget: 'Same starting figure and 15 seconds per goal.',
    paired: 'A separate deduction run used up to 3 seconds for step recovery. Two more Latvian groups passed verification.',
    chartName: 'References missed by all 63 checkpoints',
    bins: ['1 point', '2 points', '3 or more'],
    modelScope: 'No top-four match in any of the 63 model evaluations.',
    scoreOrder: 'Position agreed with score order',
    fullMarks: 'Full marks on problems 1 and 6 among the same 535 contestants in 2008',
    human: 'The scanner had too few verified proofs to rank the pairs.',
    takeaways: ['The scanner compares specific solution routes.',
      'The models matched fewer multi-point references.',
      'Contestant difficulty needs evidence from scores.'],
    thanks: 'Thank you',
    footers: ['Study methods. Trinh et al. (2024) and Sicca et al. (2024).',
      'LU NMS. 2022 Latvian Open, Grade 9, problem 3.',
      'Development archive. 32 of 64 entries mentioned a circle, chord or tangent.',
      'Latvian and USAMO cohorts. Denominators include groups rejected before search.',
      'GenesisGeo test split, Windows checkpoints, December 2026.',
      'Official IMO scores and LU NMS correspondence mathematics scores.',
      'Study records and working examples at zpd.aniwe.me.'],
    cues: [
      '0:25. A teacher wants a problem that students can solve with the theorems they already know. The problem statement may never mention those theorems. The aim was to build a scanner that searches the solutions themselves and to find out what this search can tell us about difficulty.',
      '0:40. The scanner compares theorem topics, algebra, auxiliary points and the length of the reasoning chain. A single topic can still require a long chain. A model faces a different question. Can it suggest a known construction? The scores tell us how a particular group of contestants performed.',
      '0:50. This is the third Grade 9 problem from the 2022 Latvian Open. Walk around the hexagon. The six edge vectors sum to zero. AB and DE have equal lengths and opposite directions, so they cancel. The sums for the other two pairs lie along nonparallel lines. They can add to zero only if each sum is zero. The scanner verified both goals through its own derivation.',
      '0:55. The hypothesis predicted that a narrower rule set would more often produce a complete transcript using at most one topic. Three word stems defined the selection before measurement. Both methods used the same points, one core and 15 seconds per goal. Circle rules produced seven qualifying entries and the full set produced five. The two additional transcripts did not pass independent replay. In fact, no complete transcript passed in this comparison. The result concerns transcripts on this sample.',
      '1:00. The new sample contained 30 problem groups. The scanner accepted 24 groups with 26 goals. A group counts only if every goal passes verification. Both policies verified the same three Latvian groups. Doubling the time to 30 seconds made no difference. A separate deduction run used up to three of the original 15 seconds to recover steps from circular dependencies. Three additional goals passed in two groups. No USAMO group passed in any of these runs.',
      '0:55. Each of the 63 checkpoints proposed four candidates per reference. A single match removed the reference from this count. The one-point group had 49 misses out of 1479. The group with at least three points had 54 out of 115. A different valid construction can still count as a miss. Longer training improved matching overall. For a separate set of 186 difficult references, the evidence for an improvement was inconclusive.',
      '0:55. In six olympiad pairs and twelve homework pairs, the earlier task had the higher mean. These pairs share problems. In 2008, 321 contestants earned full marks on problem one and only 12 on problem six, out of the same 535. The scanner had too few verified routes to rank the pairs. In a separate seven-year study, adding the other day’s score band to position reduced the mean absolute error for group scores from 1.21 to 0.51 points.',
      '0:35. The scanner helps find a route that uses a particular method. Check whether the route has an independently verified proof. A model match measures how often the model reproduces a known construction. To assess difficulty for students, we need their results. Before the defence, add a verified example of your own contribution and the AI assistance used.',
    ],
  },
};

const record = JSON.parse(await fs.readFile(path.join(root, modelRecord), 'utf8'));
const coverages = ['one', 'two', 'three_plus'].map(bin => record.coverage_across_checkpoints[bin]);
const summaries = await Promise.all(['latvian', 'usamo'].map(async name =>
  JSON.parse(await fs.readFile(path.join(root, scannerRecord, name + '-policy-final-summary.json'), 'utf8'))
));
const circles = JSON.parse(await fs.readFile(path.join(root, circleRecord), 'utf8')).primary_pairs;
const recovery = JSON.parse(await fs.readFile(path.join(root, recoveryRecord), 'utf8')).traceback_recovery.deduction;
const verified = summaries.map(({ groups, counts }, i) => {
  const extra = recovery[['latvian', 'usamo'][i]];
  if (extra.baseline_groups.length !== counts.both + counts.loss) {
    throw new Error('Recovery baseline differs from the original deduction result');
  }
  return [groups - counts.excluded, counts.both + counts.loss, counts.both + counts.gain,
    extra.recovery_groups.length].map(value => `${value}/${groups}`);
});

const pos = (left, top, width, height) => ({ left, top, width, height });
const textStyle = (size, color, bold, alignment = 'left') => ({
  typeface: font, fontSize: `${size}pt`, color, bold, alignment,
  autoFit: 'none', verticalAlignment: 'middle', wrap: 'square', insets: 0,
});
function text(page, name, value, box, size, { color = ink, bold = false, align = 'left' } = {}) {
  const shape = page.shapes.add({ name, geometry: 'textbox', position: box, fill: 'none', line: blank });
  shape.text = value;
  shape.text.style = textStyle(size, color, bold, align);
  return shape;
}
function rect(page, name, box, fill) {
  return page.shapes.add({ name, geometry: 'rect', position: box, fill, line: blank });
}

function createLayout(presentation, name, style, bounds) {
  const master = presentation.masters.add(name + ' master');
  const layout = presentation.layouts.add(name);
  layout.setParentLayoutId(master.id);
  const title = defineLayoutSlot(layout, {
    name: 'Title', type: 'title', index: 0, position: bounds, style,
  });
  return { layout, title };
}

function hexagon(page) {
  // A convex hexagon built from opposite edge vectors. It matches the stated
  // parallel and equality constraints and diagrams the two goals.
  const vertices = [[54,167], [147,31], [330,45], [450,182], [357,318], [174,304]];
  const position = pos(89, 190, 500, 356);
  const edgeColors = [teal, amber, navy, teal, amber, navy];
  for (const [i, [x, y]] of vertices.entries()) {
    const [ex, ey] = vertices[(i + 1) % vertices.length];
    page.shapes.add({
      name: `Side ${'ABCDEF'[i]}${'ABCDEF'[(i + 1) % vertices.length]}`,
      geometry: 'custom', position, fill: 'none',
      line: { style: 'solid', fill: edgeColors[i], width: 4 },
      customPaths: [{
        width: 500, height: 356,
        commands: [{ moveTo: { x, y } }, { lineTo: { x: ex, y: ey } }],
      }],
    });
    const labelDx = i === 0 || i === 1 || i === 5 ? -32 : 12;
    const labelDy = i === 1 || i === 2 ? -32 : -13;
    text(page, `Vertex ${'ABCDEF'[i]}`, 'ABCDEF'[i], pos(89 + x + labelDx, 190 + y + labelDy, 34, 30),
      21, { color: navy, bold: true });
  }
}
function table(page, rows, columnWidths, height) {
  const exhibit = page.tables.add({
    rows: rows.length, columns: rows[0].length, left: 80, top: 227,
    width: 1120, height, columnWidths, values: rows,
  });
  for (const [i, row] of rows.entries()) {
    for (const j of row.keys()) {
      const cell = exhibit.getCell(i, j);
      cell.fill = i === 0 ? navy : i % 2 ? mist : '#FFFFFF';
      cell.text.style = textStyle(i === 0 ? 23 : 28, i === 0 ? '#FFFFFF' : navy, i === 0,
        j === 0 ? 'left' : 'right');
    }
  }
  exhibit.borders.assign({ style: 'solid', fill: '#D5E3E7', width: 1 });
}

async function makeDeck(code, wording) {
  const deck = Presentation.create({ slideSize: { width: 1280, height: 720 } });
  const cover = createLayout(deck, 'Cover', textStyle(44, '#FFFFFF', true), pos(77, 156, 1120, 205));
  const body = createLayout(deck, 'Study results', textStyle(40, navy, true), pos(79, 56, 1124, 88));
  const first = deck.slides.add({ layoutId: cover.layout.id });
  first.background.fill = navy;
  fillLayoutSlot(first, cover.title, wording.title);
  rect(first, 'Accent', pos(78, 140, 80, 5), '#4ED3B8');
  text(first, 'School', wording.school, pos(78, 67, 1090, 52), 28, { color: '#DDECF0' });
  text(first, 'Subject area', wording.field, pos(80, 385, 1100, 49), 23, { color: '#DDECF0' });
  text(first, 'Author', wording.author, pos(80, 463, 1100, 48), 28, { color: '#FFFFFF' });
  text(first, 'Supervisor', wording.supervisor, pos(80, 520, 1100, 48), 28, { color: '#FFFFFF' });
  text(first, 'Place and year', wording.place, pos(80, 628, 1100, 32), 17, { color: '#DDECF0' });

  const content = wording.headings.map((head, i) => {
    if (head.endsWith('.')) throw new Error(`Trailing period in title ${head}`);
    const page = deck.slides.add({ layoutId: body.layout.id });
    page.background.fill = '#FFFFFF';
    fillLayoutSlot(page, body.title, head);
    text(page, 'Source', wording.footers[i], pos(80, 653, 1120, 32), 11, { color: slate });
    return page;
  });
  const [questions, proof, hypothesis, pairs, model, marks, end] = content;

  for (const [i, question] of wording.questions.entries()) {
    const y = 189 + i * 139;
    rect(questions, `Separator ${i + 1}`, pos(80, y, 1120, 2), '#D5E3E7');
    text(questions, `Measure ${i + 1}`, question, pos(80, y + 17, 1040, 46), 28, { bold: true, color: teal });
    text(questions, `Question ${i + 1}`, wording.meanings[i], pos(80, y + 64, 1120, 57), 28);
  }

  hexagon(proof);
  text(proof, 'Given conditions', wording.proof[0], pos(650, 200, 520, 96), 28);
  text(proof, 'Goals', wording.goals, pos(650, 322, 503, 66), 31, { color: teal, bold: true });
  text(proof, 'Verified result', wording.proof[1], pos(650, 405, 520, 158), 28);

  text(hypothesis, 'Hypothesis', wording.hypothesis, pos(80, 153, 1120, 65), 28);
  const circleCounts = [circles.both, circles.circles_only, circles.full_only, circles.neither];
  table(hypothesis, [wording.circleHeaders,
    ...wording.circleRows.map((label, i) => [label, String(circleCounts[i])])], [910, 210], 292);
  text(hypothesis, 'Independent replay', wording.circleLimit, pos(80, 532, 1120, 105), 28);

  text(pairs, 'Matched budget', wording.budget, pos(80, 153, 1120, 65), 28);
  table(pairs, [wording.cohorts, ...wording.cohortNames.map((name, i) => [name, ...verified[i]])],
    [170, 208, 256, 269, 217], 202);
  text(pairs, 'Outcome', wording.paired, pos(80, 458, 1120, 150), 28);

  const chartStyle = { typeface: font, fontSize: '22pt', color: navy };
  model.charts.add('bar', {
    position: pos(80, 216, 1120, 346),
    barOptions: { direction: 'column', grouping: 'clustered', gapWidth: 105 },
    categories: wording.bins.map((label, i) => `${label}  (${coverages[i].always_missed}/${coverages[i].rows})`),
    series: [{ name: wording.chartName, values: coverages.map(bin => bin.always_missed / bin.rows), fill: teal }],
    hasLegend: false,
    dataLabels: { showValue: true, showLegendKey: false, showCategoryName: false, showSeriesName: false,
      showPercent: false, showBubbleSize: false, position: 'outEnd', numberFormatCode: '0.0%', textStyle: chartStyle },
    xAxis: { textStyle: chartStyle },
    yAxis: { min: 0, max: 0.6, majorUnit: 0.2, numberFormatCode: '0%', textStyle: chartStyle,
      majorGridlines: { style: 'solid', fill: '#D5E3E7', width: 1 } },
  });
  text(model, 'Population', wording.modelScope, pos(80, 154, 1120, 52), 28, { color: slate });

  const panels = [
    ['18/18', wording.scoreOrder],
    ['321 un 12', wording.fullMarks],
  ];
  if (code === 'en') panels[1][0] = '321 and 12';
  for (const [i, [stat, description]] of panels.entries()) {
    const x = 80 + 571 * i;
    rect(marks, `Comparison rule ${i + 1}`, pos(x, 224, 549, 2), '#D5E3E7');
    text(marks, `Result ${i + 1}`, stat, pos(x, 240, 549, 103), i === 0 ? 67 : 48, { bold: true, color: teal });
    text(marks, `Result label ${i + 1}`, description, pos(x, 348, 549, 134), 28);
  }
  text(marks, 'Interpretation', wording.human, pos(80, 497, 1120, 112), 28, { color: navy });

  for (const [i, line] of wording.takeaways.entries()) {
    text(end, `Conclusion ${i + 1}`, line, pos(80, 174 + i * 109, 1120, 83), 31);
  }
  text(end, 'Acknowledgment', wording.thanks, pos(80, 526, 1120, 67), 28, { color: teal, bold: true });

  const sources = [
    [archive + 'zpd_darbs/darbs/zpd.tex'],
    ['https://doi.org/10.1038/s41586-023-06747-5', 'https://arxiv.org/abs/2411.11938'],
    [archive + demoRecord, 'https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/AMO/2020-2030/_2022_AMO_uzdevumi.pdf#page=5'],
    [archive + circleRecord],
    [archive + scannerRecord + 'latvian-policy-final-summary.json', archive + scannerRecord + 'usamo-policy-final-summary.json', archive + recoveryRecord],
    [archive + modelRecord, archive + 'results/difficulty/dec23/small-budget-difficulty.json'],
    ['https://www.imo-official.org/results/individual/year/2008/', archive + 'results/latvia-audit/official-scores/nnv-2025-round5/', archive + 'results/difficulty/dec23/imo-score-prediction.md'],
    [archive + 'zpd_darbs/darbs/zpd.tex', 'https://zpd.aniwe.me/'],
  ];
  for (const [i, slide] of deck.slides.items.entries()) {
    slide.speakerNotes.text = makeSpeakerNotesParagraphs({ cues: [wording.cues[i]], sources: sources[i] });
  }
  const pptx = await PresentationFile.exportPptx(deck);
  const file = path.join(buildDir, `zpd-aizstavesana-${code}.pptx`);
  // The native chart exporter leaves its embedded workbook's font unspecified.
  // Format the source cells and preserve the original chart's range references.
  const packageFile = await JSZip.loadAsync(pptx.data);
  const [book] = packageFile.file(/\/embeddings\/[^/]+\.xlsx$/);
  const spreadsheet = await SpreadsheetFile.importXlsx(new FileBlob(await book.async('uint8array')));
  const sheet = spreadsheet.worksheets.getItem('Chart Data');
  sheet.getRange('A6').values = [[archive + modelRecord]];
  sheet.getRange('A1:B6').format.font.name = font;
  sheet.getRange('B2:B4').setNumberFormat('0.0%');
  const formatted = await SpreadsheetFile.exportXlsx(spreadsheet);
  packageFile.file(book.name, formatted.data);
  await fs.writeFile(file, await packageFile.generateAsync({type: 'nodebuffer', compression: 'DEFLATE'}));
}

await fs.mkdir(buildDir, { recursive: true });
for (const [code, wording] of Object.entries(lang)) {
  await makeDeck(code, wording);
}
