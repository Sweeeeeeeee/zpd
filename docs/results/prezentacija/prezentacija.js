(() => {
  'use strict';
  const slides = [...document.querySelectorAll('main > section')];
  const controls = document.querySelector('.controls');
  const back = document.querySelector('#back');
  const forward = document.querySelector('#forward');
  const position = document.querySelector('#position');
  const expand = document.querySelector('#expand');
  const dialog = document.querySelector('#scanner-dialog');
  const frame = document.querySelector('#scanner-frame');
  const closeDemo = document.querySelector('#close-demo');
  const zoomDemo = document.querySelector('#zoom-demo');
  const demoSlide = document.querySelector('#atlase');
  const inlineFrame = document.querySelector('#inline-scanner');
  const switchDemo = document.querySelector('#switch-demo');
  let live = true;
  let active = 0;
  let demoReady = false;
  let demoFailed = false;
  let loadingTimer;
  const demoIndex = slides.indexOf(demoSlide);
  const scannerUrl = demoSlide.querySelector('.open-scanner').href;
  const scannerOrigin = location.protocol === 'file:' ? 'null' : location.origin;
  function loadDemo() {
    clearTimeout(loadingTimer);
    demoReady = false;
    demoFailed = false;
    inlineFrame.src = scannerUrl;
    loadingTimer = setTimeout(() => {
      if (!demoReady) {demoFailed = true;showDemo();}
    }, 10000);
  }
  function showDemo() {
    const onDemo = active === demoIndex;
    switchDemo.hidden = !onDemo;
    const visible = onDemo && live && demoReady;
    demoSlide.classList.toggle('is-demo', visible);
    demoSlide.querySelector('.inline-demo').hidden = !visible;
    // Load once during the preceding slide. The screenshot stays readable
    // until the scanner has actually populated its collection.
    if ((active === demoIndex - 1 || onDemo) && !inlineFrame.hasAttribute('src'))
      loadDemo();
    const loading = live && !demoReady && !demoFailed;
    switchDemo.disabled = loading;
    switchDemo.textContent = demoFailed ? 'Mēģināt vēlreiz' : loading ? 'Ielādē skeneri…' : live ? 'Ekrānattēls' : 'Dzīvā atlase';
    switchDemo.setAttribute('aria-label',demoFailed ? 'Mēģināt vēlreiz atvērt dzīvo skeneri' :
      loading ? 'Skeneris ielādējas, ekrānattēls ir redzams' : live ? 'Atvērt atlasē izmantoto tēmu skaidrojumu un ekrānattēlu' : 'Atvērt dzīvo skeneri');
  }
  function markReady() {
    clearTimeout(loadingTimer);
    demoReady = true;demoFailed = false;showDemo();
  }
  window.addEventListener('message', event => {
    if (event.source === inlineFrame.contentWindow && event.origin === scannerOrigin && event.data === 'zpd-scanner-ready')
      markReady();
  });
  inlineFrame.addEventListener('load', () => {
    if (!inlineFrame.hasAttribute('src')) return;
    try {
      const doc = inlineFrame.contentDocument;
      if (doc?.querySelector('#collection-rows button')) markReady();
      else if ((doc && doc.URL !== 'about:blank') || (!doc && location.protocol !== 'file:')) {
        demoFailed = true;showDemo();
      }
    } catch { /* Local file previews announce readiness with postMessage. */ }
  });
  switchDemo.addEventListener('click', () => {
    if (demoFailed) {live = true;loadDemo();}
    else live = !live;
    showDemo();
  });

  let opener = null;

  function show(index) {
    active = Math.max(0, Math.min(slides.length - 1, index));
    slides.forEach((slide, i) => { slide.hidden = i !== active; });
    position.textContent = (active + 1) + ' / ' + slides.length;
    position.setAttribute('aria-label', (active + 1) + '. slaids no ' + slides.length);
    back.disabled = active === 0;
    forward.disabled = active === slides.length - 1;
    showDemo();
    window.scrollTo(0, 0);
  }

  function fromHash() {
    const index = slides.findIndex(slide => '#' + slide.id === location.hash);
    show(index < 0 ? 0 : index);
  }

  function move(index) {
    if (index < 0 || index >= slides.length || index === active) return;
    show(index);
    location.hash = slides[index].id;
  }

  back.addEventListener('click', () => move(active - 1));
  forward.addEventListener('click', () => move(active + 1));
  window.addEventListener('hashchange', fromHash);
  document.addEventListener('keydown', event => {
    if (dialog.open || event.altKey || event.ctrlKey || event.metaKey ||
        event.target.closest('input, select, textarea, [contenteditable="true"]')) return;
    if (event.key === 'ArrowRight' || event.key === 'PageDown') move(active + 1);
    else if (event.key === 'ArrowLeft' || event.key === 'PageUp') move(active - 1);
    else if (event.key === 'Home') move(0);
    else if (event.key === 'End') move(slides.length - 1);
    else return;
    event.preventDefault();
  });

  if (!document.fullscreenEnabled) expand.hidden = true;
  expand.addEventListener('click', async () => {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await document.documentElement.requestFullscreen();
    } catch { expand.hidden = true; }
  });
  document.addEventListener('fullscreenchange', () => {
    const full = Boolean(document.fullscreenElement);
    expand.textContent = full ? 'Aizvērt pilnekrānu' : 'Pilnekrāns';
    expand.setAttribute('aria-label', full ? 'Aizvērt pilnekrāna režīmu' : 'Atvērt pilnekrāna režīmu');
  });

  for (const link of document.querySelectorAll('.open-scanner')) {
    link.addEventListener('click', event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey ||
          typeof dialog.showModal !== 'function') return;
      event.preventDefault();
      opener = link;
      frame.src = link.href;
      dialog.showModal();
      closeDemo.focus();
    });
  }
  zoomDemo.addEventListener('click', () => {
    const enlarged = dialog.classList.toggle('magnified');
    zoomDemo.setAttribute('aria-pressed', String(enlarged));
    zoomDemo.textContent = enlarged ? 'Samazināt skatu' : 'Palielināt skatu';
  });
  closeDemo.addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => {
    frame.removeAttribute('src');
    if (opener) opener.focus();
  });

  const strip = document.querySelector('#rule-strip');
  const steps = strip.dataset.rules.split(' ');
  const caption = document.querySelector('#rule-caption');
  const picks = [...document.querySelectorAll('[data-rule]')];
  const descriptions = {
    r72: 'Sākumā programma vairākas reizes izmanto to, ka vienas riņķa līnijas rādiusi ir vienādi.',
    r13: 'Pēc katras rādiusu vienādības programma iegūst vienādus leņķus pie trijstūra pamata.',
    AR: 'Ceļa otrajā pusē programma apvieno iegūtās leņķu sakarības ar algebru.'
  };
  const blocks = steps.map(() => {
    const block = document.createElement('span');
    block.setAttribute('aria-hidden', 'true');
    strip.append(block);
    return block;
  });
  function highlight(rule) {
    picks.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.rule === rule)));
    blocks.forEach((block, i) => block.classList.toggle('lit', steps[i] === rule));
    caption.textContent = descriptions[rule];
    const matches = steps.flatMap((id, i) => id === rule ? [i + 1] : []);
    strip.setAttribute('aria-label', 'Risinājuma soļu secībā izceltas pozīcijas ' + matches.join(', ') + '.');
  }
  picks.forEach(button => button.addEventListener('click', () => highlight(button.dataset.rule)));
  highlight(picks[0].dataset.rule);
  fromHash();
  document.body.classList.add('enhanced');
  controls.hidden = false;
})();
