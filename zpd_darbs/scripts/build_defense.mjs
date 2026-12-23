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
const { Presentation, PresentationFile } = await import(
  pathToFileURL(path.join(runtime, '@oai/artifact-tool/dist/artifact_tool.mjs')).href
);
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
const archive = 'https://github.com/Sweeeeeeeee/zpd/tree/ee47f7a5/';
const modelRecord = 'results/difficulty/dec17/windows-batch.json';
const scannerRecord = 'results/difficulty/dec19/';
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
      'Abos režīmos tie paši pierādījumi', 'Palīgkonstrukcijas ar vairākiem punktiem',
      'Dalībnieku punkti un uzdevuma vieta', 'Secinājumi'],
    questions: ['Pierādījuma meklēšana', 'Palīgkonstrukcijas ieteikums', 'Dalībnieku punkti'],
    meanings: ['Vai noteiktā laikā atrastie soļi iztur pārbaudi?',
      'Vai starp četriem priekšlikumiem ir paraugs?',
      'Kādus punktus ieguva viena dalībnieku grupa?'],
    proof: ['AB = DE un pretējās malas ir paralēlas.',
      'Skeneris pārbaudīja abus mērķus, izmantojot dotos punktus.'],
    goals: 'BC = EF     CD = FA',
    cohorts: ['Uzdevumu kopumi', 'Pieņemti', 'Doti punkti', 'Atļauts palīgpunkts'],
    cohortNames: ['Latvija', 'USAMO'],
    budget: 'Katra mērķa abiem mēģinājumiem vienāds zīmējums un 15 sekundes.',
    paired: 'Nevienam pieņemtajam mērķim nebija atšķirīga pārbaudes iznākuma.',
    chartName: 'Nesakritība visos 63 kontrolpunktos',
    bins: ['1 punkts', '2 punkti', '3 vai vairāk'],
    modelScope: 'Paraugs neparādījās nevienā no 63 modeļu pārbaudēm.',
    scoreOrder: 'Vieta atbilda punktu secībai',
    fullMarks: 'Pilni punkti 2008. gadā no tiem pašiem 535 dalībniekiem',
    human: 'Skenera pārbaudīto pierādījumu pārklājums bija par mazu pāru sakārtošanai.',
    takeaways: ['Skeneris salīdzina konkrētus risinājuma ceļus.',
      'Vairāku punktu paraugi modeļiem sagādāja lielākas grūtības.',
      'Dalībnieku grūtībai vajadzīgi atsevišķi pierādījumi no punktu datiem.'],
    thanks: 'Paldies par uzmanību!',
    footers: ['Darba metodes. Trinh u. c. (2024) un Sicca u. c. (2024).',
      'LU NMS. 2022. gada Atklātā olimpiāde, 9. klases 3. uzdevums.',
      'Avotos pārskatītā Latvijas un USAMO atlase, 2026. gada decembris.',
      'GenesisGeo testa kopa, Windows kontrolpunkti, 2026. gada decembris.',
      'IMO oficiālie rezultāti un LU NMS neklātienes nodarbību rezultāti.',
      'Darba dati un izpildes piemēri pieejami zpd.aniwe.me.'],
    cues: [
      '0:20. Iepazīstini ar mērķi un nosauc vienu situāciju, kurā skolotājam noder meklēt jau zināmu paņēmienu.',
      '0:50. Viena figūra var dot vairākus risinājumus. Parādi, kāpēc ķēdes garums un teorēmu skaits ir atsevišķi rādītāji, un kāpēc punktu dati ir vēl viens mērījums.',
      '0:55. Virzies apkārt sešstūrim. Pretējie AB un DE vektori savstarpēji kompensējas. Pārējās divas summas ir dažādos neparalēlos virzienos. Skenera ceļu apraksti kā atsevišķu pārbaudītu izvedumu.',
      '1:10. Saucēji tabulā sākas ar visiem avotā pārskatītajiem uzdevumu kopumiem. Bojātu sākuma figūru vai neatbilstošu formālo ievadi skaita kā izslēgtu pirms meklēšanas. Paskaidro atšķirību starp izdruku un pārbaudītu pierādījumu.',
      '1:00. Stabiņu dalītāji ir etalonu skaits katrā grupā. Vienai rindai pietiktu ar vienu sakritību kādā no pārbaudēm, lai tā vairs neietilptu mērījumā. Derīgs atšķirīgs palīgpunkts var palikt ārpus precīzās sakritības.',
      '1:00. Paskaidro, ka 18 pāri ir seši olimpiāžu salīdzinājumi un divas mājasdarbu lapas ar sešiem pāriem katrā. Pāri dala uzdevumus. 2008. gada piemēros 321 un 12 ir pilnu punktu saņēmēji no vieniem un tiem pašiem 535 cilvēkiem.',
      '0:35. Rezumē, kur mērījums palīdz izvēlēties uzdevumu un kur sistēma atturas. Sagatavojies paskaidrot savu ieguldījumu un MI palīgdarbības ar paša pārbaudītiem piemēriem.',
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
      'Both policies verified the same proofs', 'Auxiliary constructions with several points',
      'Contestant marks and problem position', 'Conclusions'],
    questions: ['Proof search', 'Auxiliary proposal', 'Contestant scores'],
    meanings: ['Do the steps found within the budget pass replay?',
      'Does the reference appear among four suggestions?',
      'What marks did the same group of contestants earn?'],
    proof: ['AB = DE and opposite sides are parallel.',
      'The scanner verified both goals using the given points.'],
    goals: 'BC = EF     CD = FA',
    cohorts: ['Problem groups', 'Admitted', 'Given points', 'One point allowed'],
    cohortNames: ['Latvia', 'USAMO'],
    budget: 'Identical starting figure and 15 seconds per goal for each policy.',
    paired: 'Every admitted goal had the same verification outcome in both arms.',
    chartName: 'References missed by all 63 checkpoints',
    bins: ['1 point', '2 points', '3 or more'],
    modelScope: 'None of the 63 evaluations proposed the reference construction.',
    scoreOrder: 'Position agreed with score order',
    fullMarks: 'Full marks in 2008 among the same 535 contestants',
    human: 'Verified proof coverage was too low for the scanner to rank the pairs.',
    takeaways: ['The scanner compares specific solution routes.',
      'The models matched fewer multi-point references.',
      'Contestant difficulty needs evidence from scores.'],
    thanks: 'Thank you',
    footers: ['Study methods. Trinh et al. (2024) and Sicca et al. (2024).',
      'LU NMS. 2022 Latvian Open, Grade 9, problem 3.',
      'Source-reviewed Latvia and USAMO cohorts, December 2026.',
      'GenesisGeo test split, Windows checkpoints, December 2026.',
      'Official IMO scores and LU NMS correspondence mathematics scores.',
      'Study records and working examples at zpd.aniwe.me.'],
    cues: [
      '0:20. Introduce the aim and give one classroom situation where a teacher might look for a particular method.',
      '0:50. One figure can have several solution routes. Explain why chain length and theorem variety are different measures and why scores answer a different question.',
      '0:55. Walk around the hexagon. The opposite directed edges AB and DE cancel. The other two sums lie along different lines and must both vanish. Describe the scanner route as a separate verified derivation.',
      '1:10. The row denominators include every reviewed problem group. Explain why some inputs were excluded before search and how a transcript differs from a checked proof.',
      '1:00. The bar denominators count references in each point group. One match in any evaluation would remove a reference from this measure. Other valid constructions can fail exact reference matching.',
      '1:00. The 18 pairs are six IMO comparisons and six on each of two homework sheets. Comparisons share problems. The full-credit counts of 321 and 12 come from the same 535 participants.',
      '0:35. Explain when the instrument helps select tasks and when it abstains. Be ready to describe your own contribution and AI assistance through examples you checked.',
    ],
  },
};

const record = JSON.parse(await fs.readFile(path.join(root, modelRecord), 'utf8'));
const coverages = ['one', 'two', 'three_plus'].map(bin => record.coverage_across_checkpoints[bin]);
const summaries = await Promise.all(['latvian', 'usamo'].map(async name =>
  JSON.parse(await fs.readFile(path.join(root, scannerRecord, name + '-policy-final-summary.json'), 'utf8'))
));
const verified = summaries.map(({ groups, counts }) => [
  groups - counts.excluded, counts.both + counts.loss, counts.both + counts.gain, groups,
]);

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
function table(page, wording) {
  const rows = [
    wording.cohorts,
    ...wording.cohortNames.map((name, i) => {
      const [admitted, given, aux, total] = verified[i];
      return [name, `${admitted}/${total}`, `${given}/${total}`, `${aux}/${total}`];
    }),
  ];
  const exhibit = page.tables.add({
    rows: rows.length, columns: rows[0].length, left: 80, top: 236,
    width: 1120, height: 202, columnWidths: [300, 235, 260, 325], values: rows,
  });
  for (const [i, row] of rows.entries()) {
    for (const j of row.keys()) {
      const cell = exhibit.getCell(i, j);
      cell.fill = i === 0 ? navy : i === 1 ? mist : '#FFFFFF';
      cell.text.style = textStyle(i === 0 ? 21 : 28, i === 0 ? '#FFFFFF' : navy, i === 0,
        j === 0 ? 'left' : 'right');
    }
  }
  exhibit.borders.assign({ style: 'solid', fill: '#D5E3E7', width: 1 });
}

async function makeDeck(code, wording) {
  const deck = Presentation.create({ slideSize: { width: 1280, height: 720 } });
  const cover = createLayout(deck, 'Cover', textStyle(47, '#FFFFFF', true), pos(77, 156, 1080, 205));
  const body = createLayout(deck, 'Study results', textStyle(40, navy, true), pos(79, 56, 1124, 88));
  const first = deck.slides.add({ layoutId: cover.layout.id });
  first.background.fill = navy;
  fillLayoutSlot(first, cover.title, wording.title);
  rect(first, 'Accent', pos(78, 140, 80, 5), '#4ED3B8');
  text(first, 'School', wording.school, pos(78, 67, 1090, 52), 27, { color: '#DDECF0' });
  text(first, 'Subject area', wording.field, pos(80, 385, 1100, 49), 23, { color: '#DDECF0' });
  text(first, 'Author', wording.author, pos(80, 471, 1100, 44), 24, { color: '#FFFFFF' });
  text(first, 'Supervisor', wording.supervisor, pos(80, 518, 1100, 44), 24, { color: '#FFFFFF' });
  text(first, 'Place and year', wording.place, pos(80, 628, 1100, 32), 17, { color: '#DDECF0' });

  const content = wording.headings.map((head, i) => {
    if (head.endsWith('.')) throw new Error(`Trailing period in title ${head}`);
    const page = deck.slides.add({ layoutId: body.layout.id });
    page.background.fill = '#FFFFFF';
    fillLayoutSlot(page, body.title, head);
    text(page, 'Source', wording.footers[i], pos(80, 653, 1120, 32), 11, { color: slate });
    return page;
  });
  const [questions, proof, pairs, model, marks, end] = content;

  for (const [i, question] of wording.questions.entries()) {
    const y = 189 + i * 139;
    rect(questions, `Separator ${i + 1}`, pos(80, y, 1120, 2), '#D5E3E7');
    text(questions, `Measure ${i + 1}`, question, pos(80, y + 20, 1040, 42), 27, { bold: true, color: teal });
    text(questions, `Question ${i + 1}`, wording.meanings[i], pos(80, y + 64, 1120, 57), 28);
  }

  hexagon(proof);
  text(proof, 'Given conditions', wording.proof[0], pos(650, 200, 520, 96), 28);
  text(proof, 'Goals', wording.goals, pos(650, 322, 503, 66), 31, { color: teal, bold: true });
  text(proof, 'Verified result', wording.proof[1], pos(650, 422, 520, 105), 28);

  text(pairs, 'Matched budget', wording.budget, pos(80, 153, 1120, 65), 24, { color: slate });
  table(pairs, wording);
  text(pairs, 'Outcome', wording.paired, pos(80, 475, 1120, 94), 28);

  const chartStyle = { typeface: font, fontSize: '22pt', color: navy };
  model.charts.add('bar', {
    position: pos(80, 216, 1120, 346),
    barOptions: { direction: 'column', grouping: 'clustered', gapWidth: 105 },
    categories: wording.bins.map((label, i) => `${label}  (${coverages[i].always_missed}/${coverages[i].rows})`),
    series: [{ name: wording.chartName, values: coverages.map(bin => bin.always_missed / bin.rows), fill: teal }],
    hasLegend: false,
    dataLabels: { showValue: true, position: 'outEnd', numberFormatCode: '0.0%', textStyle: chartStyle },
    xAxis: { textStyle: chartStyle },
    yAxis: { min: 0, max: 0.6, majorUnit: 0.2, numberFormatCode: '0%', textStyle: chartStyle,
      majorGridlines: { style: 'solid', fill: '#D5E3E7', width: 1 } },
  });
  text(model, 'Population', wording.modelScope, pos(80, 154, 1120, 52), 24, { color: slate });

  const panels = [
    ['18/18', wording.scoreOrder],
    ['321 un 12', wording.fullMarks],
  ];
  if (code === 'en') panels[1][0] = '321 and 12';
  for (const [i, [stat, description]] of panels.entries()) {
    const x = 80 + 571 * i;
    rect(marks, `Comparison rule ${i + 1}`, pos(x, 224, 549, 2), '#D5E3E7');
    text(marks, `Result ${i + 1}`, stat, pos(x, 240, 549, 103), i === 0 ? 67 : 48, { bold: true, color: teal });
    text(marks, `Result label ${i + 1}`, description, pos(x, 348, 549, 90), 28);
  }
  text(marks, 'Interpretation', wording.human, pos(80, 484, 1120, 102), 28, { color: navy });

  for (const [i, line] of wording.takeaways.entries()) {
    text(end, `Conclusion ${i + 1}`, line, pos(80, 174 + i * 109, 1120, 83), 31);
  }
  text(end, 'Acknowledgment', wording.thanks, pos(80, 526, 1120, 67), 28, { color: teal, bold: true });

  const sources = [
    [archive + 'zpd_darbs/darbs/zpd.tex'],
    ['https://doi.org/10.1038/s41586-023-06747-5', 'https://arxiv.org/abs/2411.11938'],
    [archive + demoRecord, 'https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/AMO/2020-2030/_2022_AMO_uzdevumi.pdf#page=5'],
    [archive + scannerRecord + 'latvian-policy-final-summary.json', archive + scannerRecord + 'usamo-policy-final-summary.json'],
    [archive + modelRecord],
    ['https://www.imo-official.org/results/individual/year/2008/', archive + 'results/latvia-audit/official-scores/nnv-2025-round5/'],
    [archive + 'zpd_darbs/darbs/zpd.tex', 'https://zpd.aniwe.me/'],
  ];
  for (const [i, slide] of deck.slides.items.entries()) {
    slide.speakerNotes.text = makeSpeakerNotesParagraphs({ cues: [wording.cues[i]], sources: sources[i] });
  }
  const pptx = await PresentationFile.exportPptx(deck);
  await pptx.save(path.join(buildDir, `zpd-aizstavesana-${code}.pptx`));
}

await fs.mkdir(buildDir, { recursive: true });
for (const [code, wording] of Object.entries(lang)) {
  await makeDeck(code, wording);
}
