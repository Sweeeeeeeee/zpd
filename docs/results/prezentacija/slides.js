(() => {
  const slide = document.querySelector('img');
  const count = document.querySelector('output');
  const get = id => document.getElementById(id);
  const captions = {
    lv: [
      'Vieglu ģeometrijas risinājumu skeneris. Aleksandrs Adrians Bičkovs, RTU Inženierzinātņu vidusskola.',
      'Trīs jautājumi par pierādījuma meklēšanu, palīgkonstrukcijas ieteikumu un dalībnieku punktiem.',
      'Sešstūrim ar paralēlām pretējām malām un AB = DE no trijstūru AEF un DBC līdzības seko BC = EF un CD = FA.',
      'No 32 ierakstiem septiņas izdrukas ar riņķa līniju likumiem un piecas ar pilno kopu. Nevienu neatkarīgi neapstiprināja.',
      'Latvijas izlasē pieņēma 16 no 20. Abos režīmos apstiprināja trīs, ar soļu atgūšanu piecus. ASV izlasē pieņēma astoņus no desmit un neapstiprināja nevienu.',
      'Visos 63 mēģinājumos neatrada 49 no 1479 viena punkta paraugiem, 78 no 389 divu punktu paraugiem un 54 no 115 paraugiem ar vismaz trim punktiem.',
      'Vieta atbilda punktu secībai 18 pāros. Skenerim trūka pārbaudītu pierādījumu. No 535 dalībniekiem pilni punkti bija 321 un 12.',
      'Skeneris salīdzina risinājumu ceļus. Modeļi retāk atkārtoja vairāku punktu konstrukcijas. Dalībnieku grūtību raksturo viņu punkti.',
    ],
    en: [
      'A Scanner for Finding Simple Solutions to Geometry Problems. Aleksandrs Adrians Bičkovs, RTU Engineering High School.',
      'Three questions about proof search, auxiliary proposals and contestant scores.',
      'The hexagon has parallel opposite sides and AB = DE. Similar triangles AEF and DBC give BC = EF and CD = FA.',
      'Of 32 entries, circle rules gave seven transcripts and the full set gave five. None passed independent replay.',
      'The scanner admitted 16 of 20 Latvian groups. Both policies verified three, and step recovery verified five. It admitted eight of ten US groups and verified none.',
      'All 63 evaluations missed 49 of 1479 one-point references, 78 of 389 two-point references and 54 of 115 references with at least three points.',
      'Position agreed with score order in all 18 pairs. Verified coverage was too low to rank them. Full marks went to 321 and 12 of the same 535 participants.',
      'The scanner compares routes. Models matched fewer multi-point references. Scores describe difficulty for the participating group.',
    ],
  };
  const max = captions.lv.length;
  const local = location.protocol === 'file:';
  let language, number;
  function display(lang, page) {
    language = lang;
    number = Math.max(1, Math.min(max, page));
    const english = language === 'en';
    document.documentElement.lang = language;
    document.title = captions[language][0].split('.')[0];
    slide.alt = captions[language][number - 1];
    slide.src = language + '-' + number + '.webp';
    count.value = number + ' / ' + max;
    get('back').disabled = number === 1;
    get('forward').disabled = number === max;
    get('scanner').textContent = english ? 'Scanner' : 'Skeneris';
    get('demo').textContent = english ? 'Demo (LV)' : 'Demonstrācija';
    get('back').setAttribute('aria-label', english ? 'Previous slide' : 'Iepriekšējais slaids');
    get('forward').setAttribute('aria-label', english ? 'Next slide' : 'Nākamais slaids');
    get('full').textContent = english ? 'Full screen' : 'Pilnekrāns';
    for (const code of ['lv', 'en']) get(code).setAttribute('aria-pressed', code === language);
    for (const type of ['pdf', 'pptx']) {
      get(type).href = local ? '../../../zpd_darbs/prezentacija/zpd-aizstavesana-' + language + '.' + type
        : '../slaidi' + (english ? '-en' : '') + '.' + type;
    }
    const hash = '#' + language + '-' + number;
    if (location.hash !== hash) history.replaceState(null, '', hash);
  }
  function restore() {
    const match = /^#(lv|en)-(\d+)$/.exec(location.hash);
    display(match ? match[1] : 'lv', match ? Number(match[2]) : 1);
  }
  for (const code of ['lv', 'en']) get(code).onclick = () => display(code, number);
  get('back').onclick = () => display(language, number - 1);
  get('forward').onclick = () => display(language, number + 1);
  get('full').hidden = !document.fullscreenEnabled;
  get('full').onclick = () => document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen();
  addEventListener('keydown', event => {
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    const dest = {ArrowLeft: number - 1, ArrowRight: number + 1, Home: 1, End: max}[event.key];
    if (dest !== undefined) {
      event.preventDefault();
      display(language, dest);
    }
  });
  let start;
  slide.addEventListener('touchstart', event => { start = event.touches.length === 1 ? event.touches[0].clientX : null; });
  slide.addEventListener('touchend', event => {
    if (start === null || event.touches.length || window.visualViewport?.scale > 1) return;
    const delta = event.changedTouches[0].clientX - start;
    if (Math.abs(delta) > 60) display(language, number - Math.sign(delta));
  });
  addEventListener('hashchange', restore);
  restore();
})();
