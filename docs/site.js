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
    preview.src = 'tema-'+theme+'.png';
    preview.alt = 'Fila de imagens do Tucano no modo '+theme;
    for (const item of themes) item.setAttribute('aria-pressed', String(item===option));
  });
}
const requirements = document.querySelector('#requisitos');
document.querySelector('a[href="#requisitos"]').addEventListener('click', () => { requirements.open = true; });
if (location.hash === '#requisitos' || location.hash === '#flow') document.querySelector(location.hash).open = true;
if (location.hostname.endsWith('.github.io')) {
  const owner = location.hostname.split('.')[0];
  const repo = location.pathname.split('/')[1];
  if (/^[a-z0-9-]+$/i.test(owner) && /^[a-z0-9_.-]+$/i.test(repo)) {
    for (const a of document.querySelectorAll('[data-file]')) {
      a.href = 'https://github.com/'+owner+'/'+repo+'/releases/download/v1.0.7/'+a.dataset.file;
    }
  }
}
