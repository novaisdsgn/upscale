'use strict';
const el = id => document.getElementById(id);
const api = () => window.tucano.api;
el('about').onclick = () => {
  el('licenseStatus').textContent = '';
  el('credits').showModal();
  el('credits').querySelector('.notes').scrollTop = 0;
};
el('closeCredits').onclick = () => el('credits').close();
el('licenses').onclick = async () => {
  try {
    const result = await api().open_licenses();
    el('licenseStatus').textContent = result.error || 'Pasta de licenças aberta.';
  } catch { el('licenseStatus').textContent = 'Não foi possível abrir a pasta.'; }
};
const tabs = ['utab','qtab','htab'];
let promptsAtivos = false;
let state = {queue:[],history:[]}, tab = 'utab', editing = null, busy = false, noticeTimer;
let lastFocus, previewTimer, revisionTimer, previewRevision;
let previewRequest = 0, loadRequest = 0;

function node(tag, cls, text) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text != null) n.textContent = text;
  return n;
}
function icon(id, cls) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
  const use = document.createElementNS(svg.namespaceURI,'use');
  use.setAttribute('href','#'+id);
  svg.setAttribute('aria-hidden','true');
  if (cls) svg.classList.add(cls);
  svg.append(use);
  return svg;
}
function notice(message='', error=false, delay=0) {
  clearTimeout(noticeTimer);
  el('status').textContent = message;
  el('status').classList.toggle('error',error);
  if (delay) noticeTimer = setTimeout(()=>notice(),delay);
}
async function action(fn) {
  if (busy) return;
  busy = true;
  notice();
  try { await fn(); }
  catch { notice('Não foi possível concluir. Tente novamente.',true); }
  finally { busy = false; }
}
function confirmAction(question, explanation, label, safe=false) {
  el('accept').classList.toggle('safe',safe);
  el('question').textContent = question;
  el('explain').textContent = explanation;
  el('accept').textContent = label;
  const dialog = el('confirm');
  dialog.returnValue = 'cancel';
  return new Promise(resolve=>{
    dialog.querySelector('form').onsubmit = e=>{
      e.preventDefault();
      const accepted = e.submitter===el('accept');
      dialog.close();
      resolve(accepted);
    };
    dialog.oncancel = ()=>resolve(false);
    dialog.showModal();
  });
}
function connection(connected) {
  const b = el('connect');
  b.classList.toggle('connected',connected);
  b.querySelector('span').textContent = connected ? 'Flow conectado' : 'Conectar ao Flow';
  b.querySelector('use').setAttribute('href',connected ? '#check' : '#link');
  b.title = connected ? 'Reconectar ao Flow' : 'Marcar o campo do Flow';
}
async function load() {
  if (!promptsAtivos) return;
  const request = ++loadRequest;
  const dados = await api().data();
  if (!promptsAtivos || request !== loadRequest) return;
  if (dados.error) { exibirPrompts(false); return; }
  state = dados;
  el('qc').textContent = state.queue.length;
  el('hc').textContent = state.history.length;
  connection(state.connected);
  render();
}
function render() {
  if (tab==='utab') return;
  const past = tab==='htab';
  el('tools').hidden = past;
  el('progress').hidden = el('stats').hidden = past;
  el('clear').hidden = !past || !state.history.length;
  el('round').textContent = past ? 'Rodadas anteriores' : state.title;
  el('round').title = el('round').textContent;
  const done = state.queue.filter(x=>x.sends>0).length;
  el('stats').textContent = done+' / '+state.queue.length;
  el('stats').title = done+' prompts colados no Flow';
  el('progress').max = state.queue.length||1;
  el('progress').value = done;
  const list = el('list'), rows = past ? state.history : state.queue;
  const top = list.scrollTop;
  list.replaceChildren();
  if (!rows.length) list.append(node('p','empty',past?'Histórico vazio':'Fila vazia'));
  rows.forEach((item,i)=>{
    const row = node('div',past?'row history':'row');
    const main = node('button','primary');
    const extra = node('button',past?'icon delete':'icon');
    const name = node('span','name',item.title);
    main.title = (past?'Ver rodada · ':'Colar no Flow · ')+item.title;
    if (past) {
      const date = new Date(item.created_at.replace(' ','T')+'Z');
      const when = date.toLocaleString('pt-BR',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});
      main.append(name,node('small','',when+'   ·   '+item.sent+' de '+item.total+' enviados'));
      main.onclick = ()=>action(async()=>{
        const r = await api().details(item.id);
        if (r.error) { await load(); notice(r.error,true); return; }
        const body = r.items.map((x,n)=>(n+1)+'. '+x.title+(x.sent_at?'  ·  Enviado':'')+'\n'+x.body).join('\n\n');
        edit({...item,body});
      });
      extra.append(icon('trash'));
      extra.title = 'Excluir rodada '+item.title;
      extra.onclick = ()=>erase(item,i);
    } else {
      main.append(node('span','index',String(i+1).padStart(2,'0')),name);
      if (item.sends) {
        const sent = node('span','sent');
        sent.append(icon('check'));
        if (item.sends>1) sent.append(String(item.sends));
        main.append(sent);
      }
      main.append(icon('arrow','sendHint'));
      main.setAttribute('aria-label','Colar '+item.title+' no Flow. '+item.sends+' envios');
      main.onclick = ()=>action(async()=>{
        main.setAttribute('aria-busy','true');
        const r = await api().send(item.id);
        await load();
        el('list').querySelectorAll('.primary')[i]?.focus({preventScroll:true});
        if (r.error) notice(r.error,true);
      });
      extra.append(icon('pencil'));
      extra.title = 'Editar '+item.title;
      extra.onclick = ()=>{ if (!busy) edit(item); };
    }
    extra.setAttribute('aria-label',extra.title);
    row.append(main,extra);
    list.append(row);
  });
  list.scrollTop = top;
}
function erase(item=null, index=0) {
  action(async()=>{
    const ids = item ? [item.id] : state.history.map(x=>x.id);
    const what = item ? 'A rodada “'+item.title+'” e seus envios serão excluídos.'
      : 'Todas as rodadas anteriores e seus envios serão excluídos.';
    if (!await confirmAction(item?'Excluir rodada?':'Limpar todo o histórico?',
        what+' A fila atual será mantida. Não é possível desfazer.',item?'Excluir':'Limpar tudo')) return;
    const result = await api().delete_history(ids,!item);
    await load();
    const rows = el('list').querySelectorAll('.primary');
    (rows[index]||rows[index-1]||el('htab')).focus();
    if (result.error) notice(result.error,true);
  });
}
// Cada edição invalida a prévia anterior. Uma resposta atrasada nunca libera o botão.
function clearPreview() {
  clearTimeout(previewTimer);
  previewRequest++;
  previewRevision = null;
  el('preview').textContent = '';
  el('preview').classList.remove('error');
}
function previewError(message) {
  el('preview').textContent = message;
  el('preview').classList.add('error');
}
function previewPrompts() {
  if (editing || el('editor').hidden) return;
  clearPreview();
  const request = previewRequest;
  const nova = el('nova').checked;
  el('titleLabel').hidden = el('title').hidden = el('roundHint').hidden = !nova;
  el('save').disabled = true;
  el('save').textContent = nova ? 'Criar rodada' : 'Adicionar à fila';
  const text = el('body').value;
  if (!text.trim()) return;
  previewTimer = setTimeout(async()=>{
    if (text.length > 4194304 || new TextEncoder().encode(text).length > 4194304) {
      previewError('O texto ultrapassa 4 MB. Divida a lista em partes menores.');
      return;
    }
    el('preview').textContent = 'Conferindo prompts…';
    try {
      const result = await api().preview_prompts(text, nova);
      if (request !== previewRequest) return;
      if (result.error) { previewError(result.error); return; }
      const {count,duplicates,revision} = result;
      const total = count + duplicates;
      let label = total === 1 ? '1 prompt identificado' : total+' prompts identificados';
      if (duplicates) label += duplicates === 1 ? ' · 1 repetido ignorado' : ' · '+duplicates+' repetidos ignorados';
      el('preview').textContent = label;
      if (count > 0) {
        previewRevision = revision;
        el('save').textContent = nova ? 'Criar rodada com '+count : 'Adicionar '+count+' à fila';
        el('save').disabled = false;
      }
    } catch {
      if (request === previewRequest) previewError('Falha ao conferir a lista. Edite o texto para tentar de novo.');
    }
  },220);
}
el('destination').onchange = el('body').oninput = previewPrompts;

function edit(item=null) {
  lastFocus = document.activeElement;
  editing = item;
  const past = tab==='htab';
  el('panel').hidden = document.querySelector('header').hidden = true;
  el('editor').hidden = false;
  el('heading').textContent = past?'Rodada':item?'Editar prompt':'Adicionar prompts';
  el('destination').hidden = el('preview').hidden = !!item;
  el('append').checked = true;
  el('titleLabel').hidden = el('title').hidden = !item;
  el('titleLabel').textContent = item?'Título':'Nome da rodada';
  el('roundHint').hidden = true;
  el('title').value = item?.title||'';
  el('body').value = item?.body||'';
  el('body').placeholder = item ? '' : '# Natal dourado\nEstrelas douradas em um fundo azul.\n\n# Ano Novo\nFogos sobre o mar ao anoitecer.';
  el('title').readOnly = el('body').readOnly = past;
  el('bodyLabel').textContent = past?'Prompts':item?'Prompt':'Cole um prompt ou inicie cada um com # Título.';
  el('remove').hidden = past||!item;
  el('cancel').hidden = past;
  el('save').textContent = past?'Reabrir rodada':'Salvar';
  el('save').disabled = false;
  if (!item) previewPrompts();
  el(past||!item?'body':'title').focus();
  el('body').scrollTop=0;
}
function closeEditor() {
  clearPreview();
  el('title').value = el('body').value = '';
  el('editor').hidden = true;
  el('panel').hidden = document.querySelector('header').hidden = false;
  editing = null;
  notice();
  lastFocus?.focus({preventScroll:true});
}
function selectTab(id) {
  if (id!=='utab' && !promptsAtivos) return;
  tab = id;
  tabs.forEach(key=>{
    el(key).setAttribute('aria-selected',String(key===tab));
    el(key).tabIndex = key===tab ? 0 : -1;
  });
  el('panel').hidden = id==='utab';
  el('panel').setAttribute('aria-labelledby',id==='htab'?'htab':'qtab');
  el('up').hidden = id!=='utab';
  el('list').scrollTop=0;
  notice();
  render();
}
tabs.forEach(id=>{
  el(id).onclick = ()=>{if (!busy) selectTab(id);};
  el(id).onkeydown = e=>{
    if (!['ArrowRight','ArrowLeft','Home','End'].includes(e.key)||busy) return;
    e.preventDefault();
    const visiveis = tabs.filter(key=>!el(key).hidden);
    const n = visiveis.length;
    const next = e.key==='Home'?0:e.key==='End'?n-1:(visiveis.indexOf(id)+(e.key==='ArrowRight'?1:n-1))%n;
    selectTab(visiveis[next]);
    el(tab).focus();
  };
});
el('clear').onclick = ()=>erase();
el('new').onclick = ()=>{ if (!busy) {notice();edit();} };
el('back').onclick = el('cancel').onclick = ()=>{if (!busy) closeEditor();};
el('save').onclick = ()=>action(async()=>{
  const past = tab==='htab';
  const adding = !editing;
  const nova = el('nova').checked;
  if (adding && previewRevision === null) return;
  el('save').disabled = el('destination').disabled = true;
  el('title').readOnly = el('body').readOnly = true;
  let result;
  try {
    result = past ? await api().reuse(editing.id)
      : adding ? await api().import_prompts(el('body').value,nova,nova?el('title').value:'',previewRevision)
      : await api().save(editing.id,el('title').value,el('body').value);
  } finally {
    el('save').disabled = el('destination').disabled = false;
    el('title').readOnly = el('body').readOnly = past;
  }
  if (result.error) {
    if (adding) previewPrompts();
    notice(result.error,true);
    return;
  }
  closeEditor();
  if (past) selectTab('qtab');
  await load();
  if (adding) {
    if (nova) el('list').scrollTop = 0;
    else el('list').lastElementChild?.scrollIntoView({block:'nearest'});
    notice(result.count === 1 ? '1 prompt adicionado.' : result.count+' prompts adicionados.',false,3000);
  }
  el(past?'qtab':'new').focus();
});
el('remove').onclick = ()=>action(async()=>{
  const result = await api().remove(editing.id);
  if (result.error) {notice(result.error,true);return;}
  closeEditor();
  await load();
  el('new').focus();
});
document.addEventListener('keydown',e=>{
  if (!el('editor').hidden && !busy && !el('confirm').open) {
    if (e.key==='Escape') closeEditor();
    if (e.ctrlKey && e.key==='Enter' && tab==='qtab') el('save').click();
  }
});
function applyTheme(light) {
  document.documentElement.dataset.theme=light?'light':'dark';
  const label=light?'Ativar modo escuro':'Ativar modo claro';
  el('theme').title=label;
  el('theme').setAttribute('aria-label',label);
}
applyTheme(document.documentElement.dataset.theme==='light');
el('theme').onclick=async()=>{
  const light=document.documentElement.dataset.theme!=='light';
  applyTheme(light);
  el('theme').disabled=true;
  try {
    if (!await api().definir_tema(light)) throw new Error();
  } catch {
    notice('O tema mudou só nesta janela. Não foi possível salvar a preferência.',true,3500);
  } finally {
    el('theme').disabled=false;
  }
};
el('pin').onclick = ()=>action(async()=>{
  const value=el('pin').getAttribute('aria-pressed')!=='true';
  await api().pin(value);
  el('pin').setAttribute('aria-pressed',String(value));
  el('pin').title = value?'Desafixar janela':'Fixar sobre outras janelas';
});
el('connect').onclick = ()=>action(async()=>{
  let n=5;
  const tick = ()=>notice('Clique no campo do Flow e mantenha o mouse ali por '+n+' s.');
  tick();
  el('connect').disabled=true;
  const timer=setInterval(()=>{ if (--n>0) tick(); },1000);
  try {
    const r=await api().connect();
    connection(!r.error);
    notice(r.error||'',!!r.error);
  } finally { clearInterval(timer); el('connect').disabled=false; }
});
function exibirPrompts(ativo) {
  promptsAtivos=ativo;
  clearInterval(revisionTimer);
  if (ativo) revisionTimer = setInterval(checkQueue,1800);
  el('prompts').setAttribute('aria-checked',String(ativo));
  el('prompts').title=(ativo?'Desativar':'Ativar')+' fila e histórico de prompts';
  el('qtab').hidden=el('htab').hidden=!ativo;
  if (!ativo) {
    if (!el('editor').hidden) closeEditor();
    selectTab('utab');
    state={queue:[],history:[]};
    editing=lastFocus=null;
    el('list').replaceChildren();
    el('title').value=el('body').value='';
    el('qc').textContent=el('hc').textContent='';
    el('round').textContent=el('round').title='';
    el('question').textContent=el('explain').textContent='';
    el('stats').textContent=el('stats').title='';
    connection(false);
  }
}

el('prompts').onclick=()=>action(async()=>{
  const ativar=!promptsAtivos;
  const r=await api().definir_prompts(ativar);
  if (r.error) { notice(r.error,true); return; }
  exibirPrompts(ativar);
  if (ativar) {
    await load();
    selectTab('qtab');
    el(tab).focus();
  }
});

async function sincronizar() {
  const ativo=await api().prompts_ativos();
  if (ativo!==promptsAtivos) exibirPrompts(ativo);
  if (ativo) await load();
}
let checkingQueue = false;
async function checkQueue() {
  if (checkingQueue || busy || !promptsAtivos || document.hidden) return;
  checkingQueue = true;
  try {
    const revision = await api().queue_revision();
    if (busy || !promptsAtivos) return;
    if (revision === '') { exibirPrompts(false); return; }
    if (revision !== state.revision && el('editor').hidden && !el('confirm').open) await load();
  } catch {
    if (promptsAtivos && !busy && el('editor').hidden) notice('Falha ao atualizar a fila. Tentaremos de novo.',true,3000);
  } finally {
    checkingQueue = false;
  }
}
async function init() {
  await action(sincronizar);
  el('prompts').disabled=false;
  window.addEventListener('focus',()=>{
    if (!busy && el('editor').hidden && !el('confirm').open) sincronizar().catch(()=>notice('Falha ao ler preferências.',true));
  });
}
if (window.tucano?.api?.prompts_ativos) init();
else window.addEventListener('tucanoready',init,{once:true});

// Commands are restricted to this window by the native host.
function reflectMaximized(maximized) {
 document.body.classList.toggle('maximized',maximized);
 const label=maximized?'Restaurar':'Maximizar';
 el('maximize').title=label;
 el('maximize').setAttribute('aria-label',label);
}
el('minimize').onclick=()=>api().window_control('min');
el('closeWindow').onclick=()=>api().window_control('close');
el('maximize').onclick=async()=>reflectMaximized(await api().window_control('max'));
el('handle').ondblclick=()=>el('maximize').click();
el('handle').onpointerdown=event=>{
 if(event.button!==0)return;
 const handle=event.currentTarget;
 const finish=()=>{
  handle.onpointermove=null;
  if(handle.hasPointerCapture(event.pointerId))handle.releasePointerCapture(event.pointerId);
 };
 handle.setPointerCapture(event.pointerId);
 handle.onpointerup=handle.onpointercancel=finish;
 handle.onpointermove=move=>{
  if(Math.hypot(move.screenX-event.screenX,move.screenY-event.screenY)<4)return;
  finish();
  if(move.buttons&1)api().window_control('drag');
 };
};
for(const side of ['n','s','w','e','nw','ne','sw','se']){
 const grip=document.createElement('div');
 grip.className='grip';
 grip.dataset.side=side;
 if(side.length===2)grip.dataset.corner='';
 grip.style.cursor=side+'-resize';
 grip.setAttribute('aria-hidden','true');
 grip.onmousedown=e=>{if(e.button===0){e.preventDefault();api().window_control(side)}};
 document.body.appendChild(grip);
}
