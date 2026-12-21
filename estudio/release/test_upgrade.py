import sys,subprocess,os,sqlite3,tempfile,hashlib
from pathlib import Path
d=Path(sys.argv[1])
assert d.name.startswith('migracao4') and not d.is_symlink() and not (d/'perfil').exists()
os.chdir(d)
env=dict(os.environ,LOCALAPPDATA=str(d/'perfil'),TEMP=str(d),TMP=str(d))
def run(exe,ok=True,*args):
 if '--normal' in sys.argv and exe.name=='testTrue.exe':
  cmd=[sys.executable, str(Path(__file__).resolve().with_name('test_wizard.py')),str(exe)]
 else:
  cmd=[str(exe),'/S',*args]
 r=subprocess.run(cmd,env=env,timeout=200)
 print(exe.name,r.returncode,flush=True)
 assert (r.returncode==0)==ok
old=d/'programa'
old.mkdir()
for f in ['Upscale.exe','Desinstalar.exe','extra.txt']: (old/f).write_bytes(b'preservar')
base=d/'perfil/TucanoUpscale'
q=base/'prompts/app'
q.mkdir(parents=True)
p=q/'prompts.sqlite3'
p.write_bytes(b'corrompido')
(q/'ativo').touch()
setup=d/'testTrue.exe'
run(setup,False)
assert (old/'Upscale.exe').read_bytes()==b'preservar'
assert not (d/'perfil/TucanoPrincipal').exists()
p.unlink()
c=sqlite3.connect(p)
c.executescript("""
CREATE TABLE rounds(id,title,created_at);INSERT INTO rounds VALUES(1,'ativa','hoje'),(2,'anterior','ontem');
CREATE TABLE prompts(id,title,body,round_id,queued);INSERT INTO prompts VALUES(5,'abc','texto',1,1),(6,'xyz','antigo',2,0);
CREATE TABLE history(id,prompt_id,body,sent_at);INSERT INTO history VALUES(3,6,'antigo','ontem');
CREATE TABLE settings(key,value);INSERT INTO settings VALUES('active_round','1');
CREATE TABLE imports(key,digest,round_id);INSERT INTO imports VALUES('abc','123',1);
""")
c.close()
original=p.read_bytes()
(base/'ampliacao').mkdir()
c=sqlite3.connect(base/'ampliacao/resultados.sqlite3')
c.executescript("CREATE TABLE resultados(destino,entrada,saida,escala,rapido,largura,altura);INSERT INTO resultados VALUES(1,2,3,3,1,50,60);")
c.close()
run(setup)
target=d/'perfil/TucanoPrincipal'
assert (target/'prompts/ativo').exists()
assert p.read_bytes()==original
assert (d/'programa.recuperacao/extra.txt').read_bytes()==b'preservar'
assert (old/'principal.flag').exists()
assert (old/'Upscale.exe').read_bytes()==(d/'pkg/Upscale.exe').read_bytes()
c=sqlite3.connect(target/'prompts/fila.sqlite3')
for tab,n in [('history',1),('rounds',2),('prompts',2),('imports',1)]:assert c.execute('select count(*) from '+tab).fetchone()[0]==n
c.close()
v=subprocess.check_output([old/'UpscaleCLI.exe','prompts','list','--full'],env=env)
assert b'texto' in v and b'antigo' not in v,v
c=sqlite3.connect(target/'ampliacao/resultados.sqlite3')
assert c.execute('select altura from resultados').fetchone()==(60,)
c.close()
def uninstall(folder):
 import time
 run(folder/'Desinstalar.exe')
 for _ in range(200):
  if not folder.exists():return
  time.sleep(.1)
 raise AssertionError('Residuos')
print('OK')

assert not (d/'programa.novo').exists()
uninstall(old)
assert not (old/'Upscale.exe').exists()
assert (target/'prompts/fila.sqlite3').exists()
run(setup)
assert (old/'principal.flag').exists()
assert p.read_bytes()==original
print('REINSTALL OK')
# Confirm a second upgrade on an already migrated profile, like 2.0 beta 4.
profile=target/'prompts/fila.sqlite3'
before=profile.read_bytes()
run(setup)
assert profile.read_bytes()==before
assert (old/'Upscale.exe').read_bytes()==(d/'pkg/Upscale.exe').read_bytes()
assert not (d/'programa.novo').exists()
print('UPGRADE 2.x OK')
