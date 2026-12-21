import win32gui as g,win32process as wp,win32con as wc,subprocess,sys,os,time,unicodedata
from pathlib import Path
def norm(t):
 return unicodedata.normalize('NFD',t.replace('&','')).encode('ascii','ignore').decode().lower().strip()
exe=Path(sys.argv[1]).resolve()
if exe.name!='testTrue.exe' or not exe.parent.name.startswith('migracao4'):
 raise SystemExit('Somente o instalador isolado gerado para a prova.')
env=dict(os.environ)
env.update(LOCALAPPDATA=str(exe.parent/'perfil'),TEMP=str(exe.parent),TMP=str(exe.parent))
p=subprocess.Popen([exe],env=env,cwd=exe.parent)
last=None
for i in range(900):
 if p.poll()!=None:break
 time.sleep(.14)
 def window(h,arg):
  if wp.GetWindowThreadProcessId(h)[1]!=p.pid or not g.IsWindowVisible(h) or not g.IsWindowEnabled(h):return
  buttons={};texts=[]
  def child(c,arg):
   if not g.IsWindowVisible(c):return
   name=norm(g.GetWindowText(c))
   if g.GetClassName(c)=='Button' and g.IsWindowEnabled(c):buttons[name]=c
   elif name and g.GetClassName(c)=='Static':texts.append(name)
  g.EnumChildWindows(h,child,None)
  global last
  if last!=list(buttons):
   print(list(buttons),str(texts)[:95],flush=True);last=list(buttons)
  for k,c in buttons.items():
   if k in ['ok','eu concordo','concordo','aceito','instalar','proximo >','concluir','terminar','fechar','finalizar'] or (k=='cancelar' and 'abortada' in str(texts)):
    if k=='ok':print('dialog:',str(texts)[:260],flush=True)
    if k in ['concluir','terminar','finalizar']:
     for name,btn in buttons.items():
      if 'tucano' in name and g.SendMessage(btn,240,0,0)==1:g.SendMessage(btn,245,0,0)
    g.PostMessage(c,245,0,0);time.sleep(.35);break
 g.EnumWindows(window,None)
if p.poll()==0 and 'fechar' not in (last or []) and not any(k in (last or []) for k in ['terminar','finalizar','concluir']):
 raise AssertionError('Tela de conclusão ausente')
print('exit',p.poll(),flush=True)
sys.exit(99 if p.poll()==None else p.returncode)
