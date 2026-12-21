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
  if(result.rows||result.error||result.busy){
    const memory=!result.busy && !!result.report && result.rows?.some(r=>r.status==='error' && ['Pouca memória RAM','Pouca memória de vídeo'].includes(r.info));
    el('viewMemory').hidden=!memory;
    el('viewReport').textContent=memory?'Ver relatório':'Ver relatório de erros';
    if(!memory && el('memory').open)el('memory').close();
  }
  if (result.report) {
    el('reportText').value=result.report;
    el('viewReport').hidden=false;
  } else if (result.busy || result.rows) {
    el('reportText').value='';
    el('viewReport').hidden=true;
  }
  if (result.error) { notice(result.error,true); return; }
  const {rows,busy:running,stopping,folder}=result;
  batch=result;
  const count=rows.length;
  const done=rows.filter(r=>r.status==='done').length;
  const protectedCount=rows.filter(r=>r.status==='protected').length;
  const errors=rows.filter(r=>r.status==='error').length;
  const complete=!!folder&&!running&&!result.previous;
  const resume=complete && rows.some(r=>r.status==='error'||r.status==='skipped');
  el('repair').hidden=!(resume && rows.some(r=>r.repair));
  if (resume && result.next_count) notice('Próximo lote aguardando a retomada.',false,3500);
  if (complete && errors && count===1) notice(rows[0].info,true);
  const active=rows.find(r=>r.status==='running');
  const index=active?rows.indexOf(active)+1:Math.min(count,done+errors+1);
  const percent=active?.progress;
  const showProgress=count>0 && (running || complete);
  el('up').classList.toggle('has-files',count>0);
  el('choose').disabled=picking;
  el('clearBatch').hidden=!count||running;
  el('clearBatch').disabled=picking;
  folderSwitch.disabled=running;
  for (const field of document.querySelectorAll('#up fieldset')) field.disabled=running;
  el('choose').querySelector('span').textContent=running
    ? (result.next_count?'Próximas ('+result.next_count+')':'Escolher próximas')
    : count?'Trocar':'Selecionar imagens';
  const choose=el('choose');
  if (count && !running) choose.setAttribute('aria-label','Trocar imagens');
  else choose.removeAttribute('aria-label');
  choose.title=running?'Escolher imagens para o próximo lote sem interromper este':count?'Trocar imagens':'';
  el('upCount').hidden=!showProgress||(running&&!percent);
  el('upCount').textContent=running?(percent?percent+'%':''):showProgress?done+'/'+count:'';
  el('upInfo').textContent=running ? 'Imagem '+index+' de '+count
    : complete ? (done===1&&count===1?'Imagem ampliada':done+' de '+count+' ampliadas')+(errors?' · '+errors+(errors===1?'\u00a0erro':'\u00a0erros'):'')
    : count ? count+(count===1?' imagem':' imagens'):'';
  if (complete && protectedCount===count) {
    el('upInfo').textContent=count===1?rows[0].info:count+' imagens protegidas';
    el('upCount').hidden=true;
  } else if (complete && protectedCount) {
    el('upInfo').append(node('span','totalTime',protectedCount+(protectedCount===1?' protegida':' protegidas')));
  }
  if (result.previous) {
    const prev=result.previous;
    el('upInfo').append(node('span','totalTime','Lote anterior · '+prev.done+'/'+prev.count));
    if (prev.error) notice(prev.error,true);
  }
  if (complete && Number.isFinite(result.elapsed) && count>1 && !protectedCount)
    el('upInfo').append(node('span','totalTime','Total '+duration(result.elapsed)));
  el('upProgress').hidden=!showProgress;
  el('upProgress').max=count||1;
  el('upProgress').value=done+errors+protectedCount+(percent||0)/100;
  el('folder').hidden=!folder||running;
  el('folder').title=folder;
  el('folder').textContent=result.previous?'Pasta anterior':'Abrir pasta';
  el('run').disabled=!count||stopping;
  el('run').textContent=stopping?'Parando…':running?'Parar após esta imagem':resume?'Retomar fila':protectedCount?(protectedCount===1?'Ampliar mesmo assim':'Ampliar protegidas'):complete?'Ampliar de novo':'Ampliar';
  el('run').className=running?'danger':'accent';
  const list=el('files');
  if (list.children.length!==count) {
    list.replaceChildren();
    for (let i=0;i<count;i++) {
      const row=node('div','file');
      row.append(node('span','name'),node('small','details'),node('small','elapsed'));
      const retry=node('button','retry','↻');
      retry.type='button';
      retry.onclick=()=>batch.rows[i].status==='protected'?runBatch(-1,false,i):runBatch(i);
      row.append(retry);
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
    const retry=row.lastChild;
    const protectedItem=r.status==='protected';
    retry.hidden=running||(!protectedItem && r.status!=='error');
    retry.textContent=protectedItem?'+':'↻';
    retry.title=(protectedItem?'Ampliar mesmo assim · ':'Tentar de novo · ')+r.name;
    retry.setAttribute('aria-label',retry.title);
    row.children[2].textContent=Number.isFinite(r.elapsed)?duration(r.elapsed):'';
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
  el('clearBatch').disabled=true;
  try {
    const result=await (token ? api().accept_drop(token) : api().pick_images());
    if (!result.error) revision++;
    updateBatch(result);
    if (result.next_count) notice('Seleção pronta para depois deste lote.',false,3000);
  }
  catch { notice(token?'Não foi possível receber as imagens.':'Não foi possível abrir o seletor de imagens. Tente novamente.',true); }
  finally { picking=false; choose.disabled=false; el('clearBatch').disabled=false; }
 });
}
el('clearBatch').onclick=()=>action(async()=>{
  if (batch.busy || picking || !batch.rows.length) return;
  const pending=batch.rows.some(r=>r.status==='error'||r.status==='skipped') || batch.next_count;
  const report=!el('viewReport').hidden;
  if (pending || report) {
    const warning=pending?'A retomada desta fila ficará indisponível. ':'';
    const extra=batch.next_count?'O próximo lote também sairá da fila. ':'';
    if (!await confirmAction('Limpar fila?',warning+extra+
        (report?'O relatório será descartado. ':'')+'Seus arquivos serão mantidos.', 'Limpar fila')) return;
  }
  const result=await api().clear_batch();
  if (!result.error) revision++;
  updateBatch(result);
  if (!result.error) {
    el('files').scrollTop=0;
    el('choose').focus();
  }
});
el('choose').onclick=()=>selectImages();
const dropHint=el('dropHint');
const host=window.chrome?.webview;
function canDrop() {
  return !busy && el('editor').hidden && !document.querySelector('dialog[open]');
}
el('formats').textContent='Ou arraste PNG, JPG ou WebP para cá';
el('folder').onclick=()=>action(async()=>{
  const result=await api().open_output();
  if (result.error) notice(result.error,true);
});
el('run').onclick=()=>{
  const onlyProtected=!batch.busy && batch.rows.some(r=>r.status==='protected') &&
    !batch.rows.some(r=>r.status==='error'||r.status==='skipped');
  runBatch(-1,false,onlyProtected?-1:null);
};
el('repair').onclick=()=>{
  el('diagnosis').close();
  runBatch(-1,true);
};
function runBatch(retry=-1,repair=false,repeat=null) {
 return action(async()=>{
  if (batch.busy) {
    const result=await api().stop_batch();
    if (!result.error) revision++;
    updateBatch(result);
    return;
  }
  const scale=Number(document.querySelector('[name=scale]:checked').value);
  const fast=modelButton.value==='fast';
  if (repeat!==null) {
    const items=batch.rows.filter((r,i)=>r.status==='protected' && (repeat===-1||i===repeat));
    const uncertain=items.some(r=>r.info.startsWith('Possível'));
    const text=uncertain?'O nome e as dimensões sugerem uma ampliação anterior.':
      'O Tucano encontrou uma ampliação anterior.';
    const effect=' O Tucano vai ampliar '+scale+'× a partir da seleção e salvar '+(items.length===1?'uma nova cópia.':'novas cópias.');
    if (!await confirmAction(items.length===1?'Ampliar de novo?':'Ampliar '+items.length+' protegidas?',
        text+effect, 'Ampliar mesmo assim',true)) return;
    if (folderSwitch.getAttribute('aria-checked')==='false') folderSwitch.click();
  }
  const replace=folderSwitch.getAttribute('aria-checked')==='false';
  const resume=batch.rows.some(r=>r.status==='error'||r.status==='skipped');
  if (replace && !await confirmAction('Substituir os originais?',
      (resume?'Os arquivos pendentes':'Os arquivos selecionados')+' serão substituídos pelas versões ampliadas em '+scale+'×. Não é possível desfazer.',
      'Substituir')) return;
  const result=repeat===null ? await api().start_batch(scale,fast,replace,resume?retry:null,repair)
    : await api().start_batch(scale,fast,false,null,false,repeat);
  if (!result.error) revision++;
  updateBatch(result);
 });
}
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
  el('repair').hidden=!batch.rows.some(r=>r.repair)||batch.busy||!batch.folder||!!batch.previous;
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
let dismissedVersion='';
async function checkVersion() {
  try {
    const version=await api().nova_versao();
    if (!version || version===dismissedVersion) return;
    el("newVersion").dataset.version=version;
    el('showVersion').textContent='Tucano '+version+' disponível no GitHub ↗';
    el('newVersion').hidden=false;
  } catch { /* A ampliação local independe do GitHub. */ }
}
el('later').onclick=()=>{dismissedVersion=el('newVersion').dataset.version; el('newVersion').hidden=true;};
el('showVersion').onclick=async()=>{
  if (!await api().abrir_versao()) notice('Abra github.com/novaisdsgn/upscale/releases/latest',true);
};
setInterval(checkVersion,30*60*1000);
window.addEventListener('online',checkVersion);
if (window.tucano?.api?.nova_versao) checkVersion();
else window.addEventListener('tucanoready',checkVersion,{once:true});
updateBatch(batch);
if (window.tucano?.api?.batch_status) restoreBatch();
else window.addEventListener('tucanoready',restoreBatch,{once:true});


let memoryRequest=0;
async function showMemory(){
 const request=++memoryRequest;
 const rows=el('memApps');
 const modal=el('memory');
 if(el('viewMemory').hidden)return;
 rows.replaceChildren();
 el('memNote').textContent='Consultando o Windows…';
 el('memRefresh').disabled=true;
 el('memTitle').textContent='Uso de memória';
 if(!modal.open)modal.showModal();
 let current;
 try{current=await api().memory_usage()}catch{}
 if(!modal.open || request!==memoryRequest)return;
 el('memRefresh').disabled=false;
 if(!current?.apps?.length){
  el('memNote').textContent='O Windows não informou o consumo por aplicativo. Confira no Gerenciador de Tarefas (Ctrl + Shift + Esc).';
  return;
 }
 el('memTitle').textContent=current.video?'Memória de vídeo dedicada':'Memória RAM';
 el('memNote').textContent='Maior consumo entre os aplicativos abertos agora. Valores aproximados.';
 for(const {name,mib} of current.apps){
  const row=document.createElement('li');
  const text=document.createElement('span');
  text.textContent=name;
  const number=document.createElement('strong');
  number.textContent=mib.toLocaleString('pt-BR')+' MiB';
  row.append(text,number);
  rows.appendChild(row);
 }
}
el('viewMemory').onclick=showMemory;
el('memRefresh').onclick=showMemory;
el('memClose').onclick=()=>el('memory').close();
el('memory').onclose=()=>{memoryRequest++;el('memApps').replaceChildren()};
