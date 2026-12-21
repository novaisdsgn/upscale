'use strict';
const demo = document.querySelector('.demo');
const picture = demo.querySelector('img');
const sizes = document.querySelectorAll('[data-size]');
for (const button of sizes) {
  button.addEventListener('click', () => {
    const scale = button.dataset.size;
    demo.dataset.scale = scale;
    picture.src = button.dataset.src;
    picture.alt = scale === '1' ? 'Ilustração original do tucano.' : 'Ilustração do tucano ampliada em ' + scale + '×.';
    for (const choice of sizes) choice.setAttribute('aria-pressed', String(choice === button));
  });
}
document.querySelector('figcaption').hidden = false;
const themes = document.querySelectorAll('[data-theme]');
for (const option of themes) {
  option.addEventListener('click', () => {
    const theme = option.dataset.theme;
    const preview = document.querySelector('#preview');
    preview.src = 'tema-'+theme+'.png?v=200a';
    preview.alt = 'Fila de imagens do Tucano no modo '+theme;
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
      a.href = 'https://github.com/'+owner+'/'+repo+'/releases/download/v2.0.0/'+a.dataset.file;
    }
  }
}
