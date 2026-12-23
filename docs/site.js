'use strict';
const english = document.documentElement.lang === 'en';
const demo = document.querySelector('.demo');
const picture = demo.querySelector('img');
const sizes = document.querySelectorAll('[data-size]');
for (const button of sizes) {
  button.addEventListener('click', () => {
    const scale = button.dataset.size;
    demo.dataset.scale = scale;
    picture.src = button.dataset.src;
    picture.alt = english ? (scale === '1' ? 'Original toucan illustration.' : 'Toucan illustration enlarged ' + scale + '×.') : scale === '1' ? 'Ilustração original do tucano.' : 'Ilustração do tucano ampliada em ' + scale + '×.';
    for (const choice of sizes) choice.setAttribute('aria-pressed', String(choice === button));
  });
}
document.querySelector('figcaption').hidden = false;
const themes = document.querySelectorAll('[data-theme]');
for (const option of themes) {
  option.addEventListener('click', () => {
    const theme = option.dataset.theme;
    const preview = document.querySelector('#preview');
    preview.src = 'tema-'+theme+'.png?v=201a';
    preview.alt = english ? 'Image queue in the ' + (theme === 'claro' ? 'light' : 'dark') + ' theme' : 'Fila de imagens do Tucano no modo '+theme;
    for (const item of themes) item.setAttribute('aria-pressed', String(item===option));
  });
}
const legal = document.getElementById('aviso');
function openPanel(panel) {
  panel.showModal();
  panel.scrollTop = 0;
}
function revealDetails() {
  const target = document.getElementById(location.hash.slice(1));
  if (target === legal) openPanel(legal);
  if (target instanceof HTMLDetailsElement) {
    target.open = true;
    target.scrollIntoView();
  }
}
window.addEventListener('hashchange', revealDetails);
revealDetails();
document.querySelector('a[href="#requisitos"]').addEventListener('click', () => {
  document.getElementById('requisitos').open = true;
});
for (const button of document.querySelectorAll('.legal')) {
  button.addEventListener('click', () => openPanel(legal));
}
const guide = document.getElementById('guia');
const trigger = document.getElementById('abrir-guia');
if (typeof guide.showModal === 'function') {
  trigger.setAttribute('aria-haspopup', 'dialog');
  trigger.addEventListener('click', event => {
    event.preventDefault();
    openPanel(guide);
  });
}
for (const panel of [guide, legal]) {
  panel.addEventListener('click', event => {
    if (event.target !== panel) return;
    const box = panel.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right ||
        event.clientY < box.top || event.clientY > box.bottom) panel.close();
  });
}
if (location.hostname.endsWith('.github.io')) {
  const owner = location.hostname.split('.')[0];
  const repo = location.pathname.split('/')[1];
  if (/^[a-z0-9-]+$/i.test(owner) && /^[a-z0-9_.-]+$/i.test(repo)) {
    for (const a of document.querySelectorAll('[data-file]')) {
      a.href = 'https://github.com/'+owner+'/'+repo+'/releases/download/v2.0.1/'+a.dataset.file;
    }
  }
}

const split = document.querySelector('.split');
const slider = split.querySelector('input');
const controls = document.querySelector('.controls');
const metric = document.querySelector('.metric');
slider.hidden = controls.hidden = false;
slider.addEventListener('input', () => split.style.setProperty('--cut', slider.value + '%'));

function selectOption(button) {
  for (const option of button.parentElement.children) {
    option.setAttribute('aria-pressed', String(option === button));
  }
}

function describeSample(key) {
  const row = document.querySelector('[data-result="' + key + '"]');
  const size = key.endsWith('2') ? '540 × 480' : '360 × 320';
  metric.textContent = size + ' → 1080 × 960 px · ' + row.cells[1].textContent +
    ' · ' + row.cells[2].textContent.replace(' ', '\u00a0');
}

let latestRequest = 0;
async function changeSample(button) {
  const request = ++latestRequest;
  const key = button.dataset.sample;
  const input = 'samples/input-' + key.slice(-1) + '.png';
  const output = 'samples/' + key + '.png';
  metric.textContent = english ? 'Loading sample…' : 'Carregando amostra…';
  try {
    await Promise.all([input, output].map(src => {
      const img = new Image();
      img.src = src;
      return img.decode();
    }));
    if (request !== latestRequest) return;
    document.querySelector('#before').src = document.querySelector('#input-link').href = input;
    document.querySelector('#after').src = document.querySelector('#output-link').href = output;
    selectOption(button);
    describeSample(key);
  } catch {
    if (request === latestRequest) metric.textContent = english ?
      'Could not load the sample. Try again.' : 'A amostra não carregou. Tente de novo.';
  }
}

controls.addEventListener('click', event => {
  const button = event.target.closest('button');
  if (!button) return;
  if (button.dataset.detail) {
    selectOption(button);
    split.dataset.detail = button.dataset.detail;
  } else {
    changeSample(button);
  }
});
describeSample('fast-3');

const languageLink = document.querySelector('.language');
function syncSection() {
  languageLink.hash = location.hash;
}
window.addEventListener('hashchange', syncSection);
syncSection();
