import { execFileSync } from 'node:child_process';
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = fileURLToPath(new URL('../..', import.meta.url));
const destination = process.argv[2];
if (!destination) throw new Error('Provide a new output directory outside the source tree.');
const output = path.resolve(destination);
const zipPath = output + '.zip';
if (output.startsWith(root) || output === path.resolve(root)) {
  throw new Error('Write the offline release outside the repository.');
}
try {
  await fs.lstat(zipPath);
  throw new Error('The ZIP already exists. Choose a new output directory.');
} catch (error) {
  if (error.code !== 'ENOENT') throw error;
}
const modules = process.env.ZPD_NODE_MODULES;
const { marked } = await import(modules
  ? pathToFileURL(path.join(modules, 'marked/lib/marked.esm.js')).href : 'marked');
const { default: JSZip } = await import(modules
  ? pathToFileURL(path.join(modules, 'jszip/lib/index.js')).href : 'jszip');

function git(...args) {
  return execFileSync('git', args, { cwd: root, encoding: 'utf8', maxBuffer: 8 * 1024 * 1024 });
}

const tag = git('rev-parse', '--short', 'HEAD').trim();
const tracked = git('ls-files', '-z').split('\0').filter(Boolean);
const base = 'https://github.com/Sweeeeeeeee/zpd/';
const allowed = [
 'docs/results/','docs/rezultati.md','docs/review-start.md','docs/README.md','docs/domains.md','docs/best-parskats.md',
 'zpd_darbs/atskaites/','zpd_darbs/literatura/','zpd_darbs/vadlinijas/vadlinijas_zpd_2026_2027.pdf',
 'zpd_darbs/darbs/zpd-review.pdf','zpd_darbs/darbs/zpd-school-en.pdf','zpd_darbs/prezentacija/','zpd_darbs/plakats/',
 'bench/imo_score_prediction.py','bench/imo_geometry_transfer.py','results/difficulty/dec17-evening/imo-other-day-correlation.json',
 'results/difficulty/dec26/','results/difficulty/dec25/','results/difficulty/dec23/imo-score-prediction.md','results/difficulty/dec23/imo-score-prediction.json',
 'results/difficulty/dec23/scanner-budget-analysis.md','results/difficulty/dec23/scanner-budget-analysis.json',
 'results/difficulty/dec23/small-budget-difficulty.json','results/difficulty/dec23/README.md',
 'results/difficulty/dec17/windows-batch.json','results/difficulty/dec17-evening/convex-hexagon-demo.json',
 'results/difficulty/dec09-low-resource/summary.json','results/difficulty/dec09-low-resource/README.md',
 'results/difficulty/dec19/latvian-policy-final-summary.json','results/difficulty/dec19/usamo-policy-final-summary.json',
 'results/latvia-domains/circle-replays.json','results/latvia-domains/completed/','results/scanner-evaluation/dec17-reviewed/README.md'
];

const scanner = await fs.readFile(path.join(root, 'docs/results/index.html'), 'utf8');
const sources = new Set([...scanner.matchAll(/data-local="\.\.\/\.\.\/(problems\/latvia\/[^"]+?\.md)"/g)]
  .map(match => match[1]));
const extensions = new Set(['.md', '.html', '.pdf', '.pptx', '.svg', '.css', '.js', '.webp', '.png', '.jpg',
  '.json', '.jsonl', '.gz', '.py']);
const files = tracked.filter(name => extensions.has(path.extname(name)) &&
  (allowed.some(entry => entry.endsWith('/') ? name.startsWith(entry) : name === entry) || sources.has(name)));
const publishedPath = name => sources.has(name) ? name : name.replace(/\.md$/, '.html');
const paths = new Set(files.map(publishedPath));
if (paths.size !== files.length) throw new Error('Multiple sources share one output path.');
const directories = new Set();
for (const name of tracked) {
  for (let folder = path.posix.dirname(name); folder !== '.'; folder = path.posix.dirname(folder)) {
    directories.add(folder);
  }
}

if (!sources.size || [...sources].some(name => !paths.has(name))) {
  throw new Error('The scanner references missing problem statements.');
}
if (files.some(name => /(^|\/)(private|submission|credentials|\.)/i.test(name))) {
  throw new Error('Unexpected non-public file in the release selection.');
}
git('diff', '--quiet', 'HEAD', '--', ...files);
for (const name of files) {
  if (!(await fs.lstat(path.join(root, name))).isFile()) throw new Error('Expected regular file ' + name);
}
const css=`
:root{color:#193341;background:#f7fafb;font:18px/1.58 system-ui,sans-serif}
body{margin:0}main{max-width:1070px;margin:auto;padding:2rem 1.3rem 4rem}
nav{display:flex;flex-wrap:wrap;gap:1.3rem;font-size:.92rem;padding-bottom:1rem;border-bottom:1px solid #c0d8da}
h1,h2,h3{line-height:1.15;letter-spacing:-.025em;color:#142b3a}
h1{font-size:clamp(1.9rem,4vw,2.7rem);margin:.9em 0 .45em}
h2{font-size:1.43rem;margin:1.8em 0 .55em}
p,li{max-width:75ch}a{color:#006958;text-underline-offset:.2em;overflow-wrap:anywhere}
a:hover{color:#8f4029}a:focus-visible{outline:2px solid #038776;outline-offset:3px}
table{width:100%;border-collapse:collapse;font-size:.9rem;line-height:1.45}
th,td{text-align:left;padding:.8rem;vertical-align:top;border-bottom:1px solid #c4d5dc}
th{background:#142b3a;color:white}td:first-child{font-weight:600}tr:nth-child(even){background:#e8f1f3}
pre{overflow:auto;padding:1em;background:#e8f1f3}code{overflow-wrap:anywhere;font-size:.88rem}
.meta{color:#455e6e;font-size:.85rem}ul{padding-left:1.25rem}
@media (max-width:650px){main{padding:1rem .85rem}table{font-size:.84rem}td,th{padding:.45rem;overflow-wrap:anywhere}nav{gap:.65rem}}
@media print{body{background:white}main{padding:0}nav{display:none}a{color:#193341}tr,h2{break-inside:avoid}}
`;

function page(title, body, lang, back = '') {
  return '<!doctype html><html lang="' + lang + '"><meta charset="utf-8">' +
    '<meta name="viewport" content="width=device-width,initial-scale=1"><title>' +
    title + '</title><style>' + css + '</style><main>' + back + body + '</main></html>\n';
}

function convert(src, dest, text) {
  const title = text.split('\n')[0].replace(/^# /, '');
  const lang = src.includes('tehniskais-') || src.includes('review-start') || src.startsWith('results/') ? 'en' : 'lv';
  let html = marked.parse(text, { gfm: true });
  html = html.replace(/<h([1-6])>([^<]+)<\/h[1-6]>/g, (_, level, heading) => {
    const id = heading.toLowerCase().replace(/[^\p{L}\p{N}\s-]/gu, '').replace(/\s+/g, '-');
    return '<h' + level + ' id="' + id + '">' + heading + '</h' + level + '>';
  });
  html = html.replace(/href="([^"]+)"/g, (original, href) => {
    if (/^(https?:|#|mailto:)/.test(href)) return original;
    const [loc, fragment] = href.split('#');
    let resolved = path.posix.normalize(path.posix.join(path.posix.dirname(src), decodeURIComponent(loc)));
    if (resolved.endsWith('/')) resolved = resolved.slice(0, -1);
    if (directories.has(resolved) && tracked.includes(resolved + '/README.md')) resolved += '/README.md';
    const local = publishedPath(resolved);
    const url = paths.has(local) ? path.posix.relative(path.posix.dirname(dest), local)
      : base + (directories.has(resolved) ? 'tree' : 'blob') + '/main/' + resolved;
    return 'href="' + url + (fragment ? '#' + fragment : '') + '"';
  });
  const home = path.posix.relative(path.posix.dirname(dest), 'index.html');
  const back = '<nav><a href="' + home + '">' + (lang === 'lv' ? 'Visi materiāli' : 'All materials') +
    '</a><a href="' + base + 'blob/main/' + src + '">GitHub</a></nav>';
  return page(title, html, lang, back);
}

const zip = new JSZip();
const date = new Date(git('log', '-1', '--format=%cI').trim());
await fs.mkdir(output, { mode: 0o700 });
async function save(name, bytes) {
  const target = path.join(output, name);
  await fs.mkdir(path.dirname(target), { recursive: true });
  await fs.writeFile(target, bytes, { flag: 'wx' });
  zip.file('ZPD/' + name, bytes, { date, createFolders: false });
}

for (const source of files) {
  const dest = publishedPath(source);
  let bytes = await fs.readFile(path.join(root, source));
  if (source !== dest) {
    bytes = convert(source, dest, bytes.toString('utf8'));
  } else if (source === 'docs/results/index.html') {
    bytes = bytes.toString('utf8').replace('data-local="../rezultati.md"', 'data-local="../rezultati.html"');
  } else if (source === 'docs/results/prezentacija/index.html') {
    bytes = bytes.toString('utf8').replaceAll('../slaidi.', '../../../zpd_darbs/prezentacija/zpd-aizstavesana-lv.');
  }
  await save(dest, bytes);
}

const index=`# Vieglu ģeometrijas risinājumu skeneris

Aleksandrs Adrians Bičkovs · RTU Inženierzinātņu vidusskola · 2026

[Atvērt skeneri](docs/results/index.html#atlase) · [Skatīt prezentāciju](docs/results/prezentacija/index.html) · [GitHub](https://github.com/Sweeeeeeeee/zpd)

## Viens pētījums divās valodās

| Materiāls | Latviski | English |
| --- | --- | --- |
| ZPD | [Lasīt PDF](zpd_darbs/darbs/zpd-review.pdf) | [Read PDF](zpd_darbs/darbs/zpd-school-en.pdf) |
| Prezentācija | [PowerPoint ar piezīmēm](zpd_darbs/prezentacija/zpd-aizstavesana-lv.pptx) · [PDF](zpd_darbs/prezentacija/zpd-aizstavesana-lv.pdf) | [PowerPoint with notes](zpd_darbs/prezentacija/zpd-aizstavesana-en.pptx) · [PDF](zpd_darbs/prezentacija/zpd-aizstavesana-en.pdf) |
| Plakāts A0 | [Drukāt PDF](zpd_darbs/plakats/zpd-plakats-lv.pdf) · [SVG](zpd_darbs/plakats/zpd-plakats-lv.svg) | [Print PDF](zpd_darbs/plakats/zpd-plakats-en.pdf) · [SVG](zpd_darbs/plakats/zpd-plakats-en.svg) |

## Gatavošanās aizstāvēšanai

- [Pārskats autoram un četru minūšu stenda saruna](zpd_darbs/atskaites/parskats-autoram.html)
- [Aizstāvēšanas jautājumi](zpd_darbs/atskaites/aizstavesanas-jautajumi.html)
- [Nodošanas pārbaude](zpd_darbs/atskaites/nodosanas-parbaude.html) · [VIAA vadlīnijas](zpd_darbs/vadlinijas/vadlinijas_zpd_2026_2027.pdf)
- [Pašvērtējums](zpd_darbs/atskaites/pasvertejums.html) · [Konferences un atkārtota iesniegšana](zpd_darbs/atskaites/konferences.html)

## Izpratne un pārbaude

- [Lasīšanas ceļvedis latviski](zpd_darbs/literatura/lasitajs.pdf) · [Literatūras saraksts līdz 100 lapām](zpd_darbs/literatura/README.html) · [AlphaGeometry2 izlase](zpd_darbs/literatura/AlphaGeometry2-izlase.pdf)
- [Tehniskais pārskats angliski](zpd_darbs/atskaites/tehniskais-parskats.html) · [Pierādījumu karte](zpd_darbs/atskaites/petijuma-pieradijumu-karte.html)
- [81 un 63 papildu pāru pārbaudes](results/difficulty/dec26/README.html) · [77 izdruku atkārtota pārbaude](results/difficulty/dec25/archive-replay.html) · [Apmācības ilgums un grūtības grupas](results/difficulty/dec25/later-paired-results.html) · [Soļu atgūšana un atkārtošana](results/difficulty/dec25/README.html) · [Ģeometrijas uzdevumu punktu analīze](results/difficulty/dec25/imo-geometry.html)

Skenera krājums, materiāli un pārskati ir lasāmi arī bezsaistē. Jauna uzdevuma risināšanai vajadzīga [vietējā Python vide](docs/README.html). Ārējo publikāciju un pilno datu arhīvu saitēm vajadzīgs internets.

Pirms iesniegšanas autors pārbauda tituldatus, formulē savus secinājumus un precizē MI lietojumu ar vadītāju.

<span class="meta">[Pētījuma versija ${tag}](https://github.com/Sweeeeeeeee/zpd/commit/${tag})</span>`;

await save('index.html', page('ZPD · Vieglu ģeometrijas risinājumu skeneris', marked.parse(index), 'lv'));
const archive = await zip.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE', compressionOptions: { level: 5 } });
await fs.writeFile(zipPath, archive, { flag: 'wx', mode: 0o600 });
console.log('Packaged', files.length + 1, 'files from', tag, 'in', zipPath);
