'use strict';
let batch = {busy:false,rows:[]}, progressTimer, picking=false, revision=0;
const folderSwitch=el('output');
const modelButton=el('model');
modelButton.onclick=()=>{
  const fast=modelButton.value!=='fast';
  modelButton.value=fast?'fast':'quality';
  modelButton.querySelector('span').textContent=fast?'Rápido':'Normal';
  modelButton.title=fast?'Mudar para Normal':'Mudar para Rápido';
};
folderSwitch.onclick=()=>{
  const create=folderSwitch.getAttribute('aria-checked')!=='true';
  folderSwitch.setAttribute('aria-checked',String(create));
  folderSwitch.title=create?'Criar cópias na subpasta upscaled':'Substituir originais após confirmação';
};
function duration(seconds) {
  const tenths=Math.round(seconds*10);
  if (tenths===0) return '< 0,1 s';
  const min=Math.floor(tenths/600);
  const sec=((tenths%600)/10).toFixed(1).replace('.',',');
  return (min ? min+' min ' : '')+sec+' s';
}
function updateBatch(result) {
  if (result.report) {
    el('reportText').value=result.report;
    el('viewReport').hidden=false;
  } else if (result.busy || result.rows?.length) {
    el('viewReport').hidden=true;
  }
  if (result.error) { notice(result.error,true); return; }
  const {rows,busy:running,stopping,folder}=result;
  batch=result;
  const count=rows.length;
  const done=rows.filter(r=>r.status==='done').length;
  const errors=rows.filter(r=>r.status==='error').length;
  const complete=!!folder&&!running&&!result.previous;
  if (complete && errors && count===1) notice(rows[0].info,true);
  const active=rows.find(r=>r.status==='running');
  const index=active?rows.indexOf(active)+1:Math.min(count,done+errors+1);
  const percent=active?.progress;
  const showProgress=count>0 && (running || complete);
  el('up').classList.toggle('has-files',count>0);
  el('choose').disabled=picking;
  folderSwitch.disabled=running;
  for (const field of document.querySelectorAll('#up fieldset')) field.disabled=running;
  el('choose').querySelector('span').textContent=running
    ? (result.next_count?'Próximas ('+result.next_count+')':'Escolher próximas')
    : count?'Trocar imagens':'Selecionar imagens';
  el('choose').title=running?'Escolher imagens para o próximo lote sem interromper este':'';
  el('upCount').hidden=!showProgress||(running&&!percent);
  el('upCount').textContent=running?(percent?percent+'%':''):showProgress?done+'/'+count:'';
  el('upInfo').textContent=running ? 'Imagem '+index+' de '+count
    : complete ? (done===1&&count===1?'Imagem ampliada':done+' de '+count+' ampliadas')+(errors?' · '+errors+(errors===1?' erro':' erros'):'')
    : count ? count+(count===1?' imagem':' imagens'):'';
  if (result.previous) {
    const prev=result.previous;
    el('upInfo').append(node('span','totalTime','Lote anterior · '+prev.done+'/'+prev.count));
    if (prev.error) notice(prev.error,true);
  }
  if (complete && Number.isFinite(result.elapsed) && count>1)
    el('upInfo').append(node('span','totalTime','Total '+duration(result.elapsed)));
  el('upProgress').hidden=!showProgress;
  el('upProgress').max=count||1;
  el('upProgress').value=done+errors+(percent||0)/100;
  el('folder').hidden=!folder||running;
  el('folder').title=folder;
  el('folder').textContent=result.previous?'Pasta anterior':'Abrir pasta';
  el('run').disabled=!count||stopping;
  el('run').textContent=stopping?'Parando…':running?'Parar após esta imagem':complete?'Ampliar de novo':'Ampliar';
  el('run').className=running?'danger':'accent';
  const list=el('files');
  if (list.children.length!==count) {
    list.replaceChildren();
    for (let i=0;i<count;i++) {
      const row=node('div','file');
      row.append(node('span','name'),node('small','details'),node('small','elapsed'));
      list.append(row);
    }
  }
  rows.forEach((r,i)=>{
    const row=list.children[i];
    const changed=row.dataset.status!==r.status;
    row.dataset.status=r.status;
    row.firstChild.textContent=r.output||r.name;
    row.firstChild.title=r.output||r.name;
    row.children[1].textContent=r.info;
    row.children[1].title=r.info;
    row.lastChild.textContent=Number.isFinite(r.elapsed)?duration(r.elapsed):'';
    if (changed && r.status==='running' && tab==='utab') row.scrollIntoView({block:'nearest'});
  });
  clearTimeout(progressTimer);
  if (running) progressTimer=setTimeout(pollBatch,650);
}
async function pollBatch() {
  const ticket=revision;
  try {
    const result=await api().batch_status();
    if (ticket!==revision) return;
    updateBatch(result);
  } catch {
    if (ticket!==revision) return;
    notice('Não consegui atualizar o progresso.',true);
    progressTimer=setTimeout(pollBatch,2500);
  }
}
function selectImages(token) {
 return action(async()=>{
  const choose=el('choose');
  picking=true;
  choose.disabled=true;
  try {
    const result=await (token ? api().accept_drop(token) : api().pick_images());
    if (!result.error) revision++;
    updateBatch(result);
    if (result.next_count) notice('Seleção pronta para depois deste lote.',false,3000);
  }
  catch { notice(token?'Não foi possível receber as imagens.':'Não foi possível abrir o seletor de imagens. Tente novamente.',true); }
  finally { picking=false; choose.disabled=false; }
 });
}
el('choose').onclick=()=>selectImages();
const dropHint=el('dropHint');
const host=window.chrome?.webview;
function canDrop() {
  return !busy && el('editor').hidden && !document.querySelector('dialog[open]');
}
function dragImages(event) {
  event.preventDefault();
  const files=event.dataTransfer?.types.includes('Files');
  const available=files && canDrop() && host?.postMessageWithAdditionalObjects;
  if (event.dataTransfer) event.dataTransfer.dropEffect=available?'copy':'none';
  dropHint.hidden=!available;
  if (available) dropHint.textContent=batch.busy?'Solte para o próximo lote':'Solte as imagens aqui';
}
for (const name of ['dragenter','dragover']) document.addEventListener(name,dragImages,true);
document.addEventListener('dragleave',event=>{
  if (!event.relatedTarget) dropHint.hidden=true;
},true);
document.addEventListener('drop',event=>{
  event.preventDefault();
  dropHint.hidden=true;
  if (!canDrop()) return;
  const files=Array.from(event.dataTransfer?.files||[]);
  if (files.length>1000) {
    notice('Solte até 1.000 imagens de cada vez.',true,4000);
    return;
  }
  if (!files.length) {
    notice('Solte imagens PNG, JPG ou WebP da mesma pasta.',true,4000);
    return;
  }
  try { host.postMessageWithAdditionalObjects(['console','','tucano-arquivos'],files); }
  catch { notice('Use Selecionar imagens para abrir os arquivos.',true,4000); }
},true);
if (host?.postMessageWithAdditionalObjects) el('formats').textContent='Ou arraste PNG, JPG ou WebP para cá';
host?.addEventListener('message',event=>{
  if (!canDrop()) return;
  if (event.data?.tucanoDrop==='drop' && event.data.token) {
    if (tab!=='utab') selectTab('utab');
    selectImages(event.data.token);
  } else if (event.data?.tucanoDrop==='error') notice('Selecione imagens locais da mesma pasta.',true,4000);
});
window.addEventListener('blur',()=>{dropHint.hidden=true;});
el('folder').onclick=()=>action(async()=>{
  const result=await api().open_output();
  if (result.error) notice(result.error,true);
});
el('run').onclick=()=>action(async()=>{
  if (batch.busy) {
    const result=await api().stop_batch();
    if (!result.error) revision++;
    updateBatch(result);
    return;
  }
  const scale=Number(document.querySelector('[name=scale]:checked').value);
  const fast=modelButton.value==='fast';
  const replace=folderSwitch.getAttribute('aria-checked')==='false';
  if (replace && !await confirmAction('Substituir os originais?',
      'Os arquivos selecionados serão substituídos pelas versões ampliadas em '+scale+'×. Não é possível desfazer.',
      'Substituir')) return;
  const result=await api().start_batch(scale,fast,replace);
  if (!result.error) revision++;
  updateBatch(result);
});
// The Python batch lives for the entire window session, even across a WebView reload.
async function restoreBatch() {
  const initial=batch;
  try {
    const current=await api().batch_status();
    if (batch===initial && current?.rows?.length) updateBatch(current);
  } catch {
    notice('Não foi possível recuperar o lote em andamento.',true);
  }
}
el('viewReport').onclick=()=>{
  el('copyNote').textContent='Revise e cole no Codex ou no Antigravity.';
  el('diagnosis').showModal();
};
el('closeReport').onclick=()=>el('diagnosis').close();
el('copyReport').onclick=()=>{
  const text=el('reportText');
  text.focus();
  text.select();
  let ok=false;
  try { ok=document.execCommand('copy'); } catch {}
  el('copyNote').textContent=ok?'Relatório copiado.':'Pressione Ctrl+C para copiar.';
};
async function checkVersion() {
  try {
    const version=await api().nova_versao();
    if (!version) return;
    el('showVersion').textContent='Tucano '+version+' disponível no GitHub ↗';
    el('newVersion').hidden=false;
  } catch { /* A ampliação local independe do GitHub. */ }
}
el('later').onclick=()=>{el('newVersion').hidden=true;};
el('showVersion').onclick=async()=>{
  if (!await api().abrir_versao()) notice('Abra github.com/novaisdsgn/upscale/releases/latest',true);
};
if (window.pywebview?.api?.nova_versao) checkVersion();
else window.addEventListener('pywebviewready',checkVersion,{once:true});
updateBatch(batch);
if (window.pywebview?.api?.batch_status) restoreBatch();
else window.addEventListener('pywebviewready',restoreBatch,{once:true});
