import sys
import ctypes,threading,time,json,sqlite3
from concurrent.futures import Future
from functools import partial, wraps
import os
import secrets
import atualizacao
import inspect
import winreg
import win32process,psutil
from pathlib import Path

def ampliar_direto(args):
    from ampliar import Batch
    from menu_upscale import validar_nome
    if len(args) != 1 or not Path(args[0]).is_absolute() or not validar_nome(Path(args[0]).name):
        raise ValueError('Escolha uma única imagem JPG, PNG ou WebP.')
    lote = Batch(direto=True)
    lote.load(args)
    estado = lote.start(3, True, False)
    while estado.get('busy'):
        time.sleep(.2)
        estado = lote.status()
    if estado.get('error'):
        raise ValueError(estado['error'])
    item = estado['rows'][0]
    if item['status'] != 'done':
        raise ValueError(item.get('info') or 'Não foi possível ampliar a imagem.')


if __name__ == '__main__' and sys.argv[1:2] == ['--ampliar']:
    try:
        ampliar_direto(sys.argv[2:])
    except Exception as erro:
        aviso = str(erro) if isinstance(erro, ValueError) else 'Falha na ampliação.'
        ctypes.windll.user32.MessageBoxW(None, aviso + ' Abra o Tucano para conferir.', 'Tucano', 48)
        sys.exit(1)
    sys.exit(0)


if __name__ == '__main__' and sys.argv[1:2] == ['--pasta']:
    from menu_upscale import imagens_da_pasta
    try:
        selecao = imagens_da_pasta(Path(sys.argv[2])) if len(sys.argv)==3 else []
    except (ValueError, OSError):
        selecao = None
    if not selecao:
        msg = 'Não foi possível acessar a pasta local.' if selecao is None else 'Nenhum JPG, PNG ou WebP nesta pasta.'
        ctypes.windll.user32.MessageBoxW(None, msg, 'Tucano', 48)
        sys.exit(1)
    sys.argv[1:] = ['--menu']
elif __name__ == '__main__' and sys.argv[1:2] == ['--menu']:
    from menu_upscale import receber
    selecao = []
    try:
        if len(sys.argv) != 3:
            raise ValueError()
        receber(Path(sys.argv[2]), Path(os.environ['LOCALAPPDATA']), entrega=selecao.extend)
    except (OSError,ValueError):
        ctypes.windll.user32.MessageBoxW(None, 'Confira as imagens locais selecionadas.', 'Upscale', 48)
        sys.exit(1)
    if not selecao:
        sys.exit(0)

import webview
import prompts_io
from storage import Store, valid_id
from ampliar import Batch
from envio_windows import paste,browser,win

BASE=Path(__file__).resolve().parent

TEMA_CHAVE = r"Software\TucanoUpscale\Interface"


def _tema_claro():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, TEMA_CHAVE) as key:
            value, tipo = winreg.QueryValueEx(key, "Claro")
            return tipo == winreg.REG_DWORD and value == 1
    except OSError:
        return False


def _pagina(claro=False):
    # NavigateToString dispensa servidor HTTP e a exposição da pasta ui.
    pasta = BASE / 'ui'
    html = (pasta/'interface.html').read_text(encoding='utf8')
    if claro:
        html = html.replace('<html lang="pt-BR">', '<html lang="pt-BR" data-theme="light">', 1)
    nonce = secrets.token_urlsafe(20)
    # A ponte do pywebview instalado usa new Function e evaluate_js.
    politica = (f"default-src 'none'; script-src 'nonce-{nonce}' 'unsafe-eval'; "
                f"style-src 'nonce-{nonce}'; base-uri 'none'; form-action 'none'")
    estilo = (pasta/'fila.css').read_text(encoding='utf8')
    html = html.replace('<link rel="stylesheet" href="fila.css">',
        f'<meta http-equiv="Content-Security-Policy" content="{politica}"><style nonce="{nonce}">{estilo}</style>')
    fontes = []
    for nome in ('fila.js','upscale.js'):
        html = html.replace(f'<script defer src="{nome}"></script>', '')
        fontes.append(f'<script nonce="{nonce}">{(pasta/nome).read_text(encoding="utf8")}</script>')
    return html.replace('</body>', ''.join(fontes) + '</body>')


def _funcoes(api):
    # Expor só o conjunto usado pela página, sem dar a ponte acesso ao objeto Api.
    for nome in ('prompts_ativos','definir_prompts','data','details','delete_history','save','remove','reuse','pick_images',
                 'accept_drop','nova_versao','abrir_versao','start_batch','batch_status','clear_batch','stop_batch','open_output','pin','definir_tema','connect','send',
                 'queue_revision','preview_prompts','import_prompts','open_licenses'):
        funcao = partial(getattr(type(api), nome), api)
        funcao.__name__ = nome
        funcao.__signature__ = inspect.signature(getattr(api,nome))
        yield funcao


def _somente_local(sender, evento):
    if str(evento.Uri) != 'about:blank':
        evento.Cancel = True


def _proteger_janela(window, api):
    def configurar():
        from arquivos_webview import arquivos
        form = window.gui.BrowserView.instances[window.uid]
        controle = form.browser.web_view
        if getattr(form, '_tucano_drop', False):
            return
        controle.NavigationStarting += _somente_local

        def mensagem(_, evento):
            # O pywebview também recebe a mensagem e espera uma lista de três campos.
            payload = str(evento.WebMessageAsJson)
            if 'tucano-arquivos' not in payload or json.loads(payload) != ['console', '', 'tucano-arquivos']:
                return
            if api._fechando.is_set() or str(evento.Source) != 'about:blank':
                return
            try:
                token = api._receber_arquivos(arquivos(evento))
                resultado = dict(tucanoDrop='drop', token=token)
            except Exception:
                resultado = dict(tucanoDrop='error')
            controle.CoreWebView2.PostWebMessageAsJson(json.dumps(resultado))

        controle.CoreWebView2.WebMessageReceived += mensagem
        controle.AllowExternalDrop = True
        form._tucano_drop = True
    _on_ui(window, configurar)


def _on_ui(window, operation):
    """Dispatch WinForms operations from pywebview's worker without holding the GIL."""
    from System import Action
    form = window.gui.BrowserView.instances[window.uid]
    if not form.InvokeRequired:
        return operation()
    result = Future()
    def run():
        try:
            result.set_result(operation())
        except Exception as exc:
            result.set_exception(exc)
    form.BeginInvoke(Action(run))
    return result.result()

def com_prompts(funcao):
    @wraps(funcao)
    def protegido(self, *args, **kwargs):
        with self.lock:
            if self._fechando.is_set() or not self.prompts_ativos() or self._store is None:
                return {'error': 'Fila e histórico desativados.'}
            return funcao(self,*args,**kwargs)
    return protegido


class Api:
    def __init__(self, path=None, *, perfil=None):
        self.lock=threading.RLock()
        self.operation=threading.Lock()
        self._fechando = threading.Event()
        self._perfil = Path(perfil) if perfil is not None else prompts_io.profile()
        self._flag = self._perfil/'ativo'
        self._path = path
        self._store = None
        self.target=None
        self._window=None
        self._batch = Batch()
        self._drop = None
        self._proxima_consulta = 0
        self._nova = ''

    def _abrir(self):
        if self._store is not None:
            return
        self._perfil.mkdir(parents=True,exist_ok=True)
        banco=self._path or prompts_io.database(self._perfil)
        if banco != ':memory:' and Path(banco).is_symlink():
            raise OSError('Banco redirecionado.')
        self._store=Store(banco)
        try:
            self._store.migrate()
            self._restore_target()
        except Exception:
            self._encerrar()
            raise

    def _encerrar(self):
        with self.lock:
            self.target=None
            if self._store is not None:
                self._store.close()
                self._store=None

    def prompts_ativos(self):
        with self.lock:
            if not self._flag.is_file() or self._fechando.is_set():
                self._encerrar()
                return False
            try:
                self._abrir()
                return True
            except (OSError,ValueError,sqlite3.Error):
                return False

    def definir_prompts(self, ativo):
        if type(ativo) is not bool or self._fechando.is_set():
            return {'error':'Preferência inválida.'}
        with self.lock:
            try:
                if ativo:
                    self._abrir()
                    self._flag.touch(exist_ok=True)
                else:
                    self._flag.unlink(missing_ok=True)
                    self._encerrar()
            except (OSError,ValueError,sqlite3.Error):
                self._encerrar()
                return {'error':'Não foi possível alterar a preferência.'}
            return {'ok':True}

    def _remember_target(self,h):
        process=psutil.Process(win32process.GetWindowThreadProcessId(h)[1])
        value=dict(hwnd=h,pid=process.pid,created=process.create_time(),exe=process.exe(),title=win.GetWindowText(h))
        with self.lock,self._store.db:
            self._store.db.execute("INSERT OR REPLACE INTO settings VALUES('flow_target',?)",(json.dumps(value),))
        self.target=(h,0,0)
    def _restore_target(self):
        row=self._store.db.execute("SELECT value FROM settings WHERE key='flow_target'").fetchone()
        if not row:return
        try:
            saved=json.loads(row[0]);h=saved['hwnd']
            if browser(h):
                process=psutil.Process(win32process.GetWindowThreadProcessId(h)[1])
                if process.pid==saved['pid'] and process.create_time()==saved['created']:
                    self.target=(h,0,0);return
            matches=[]
            def find(h,_):
                if browser(h) and win.GetWindowText(h)==saved['title']:
                    process=psutil.Process(win32process.GetWindowThreadProcessId(h)[1])
                    if process.exe()==saved['exe']:matches.append(h)
            win.EnumWindows(find,None)
            if len(matches)==1:self._remember_target(matches[0])
        except (TypeError,ValueError,KeyError,OverflowError,psutil.Error,win.error):
            self.target=None
    @com_prompts
    def data(self):
        with self.lock:
            state = self._store.snapshot(with_revision=True)
            state['connected'] = bool(self.target and browser(self.target[0]))
            return state

    def queue_revision(self):
        with self.lock:
            return self._store.revision() if self.prompts_ativos() else ''

    @com_prompts
    def preview_prompts(self, text, nova):
        return self._import(text, nova, '', None, preview=True)

    @com_prompts
    def import_prompts(self, text, nova, nome, revision):
        if not isinstance(revision, str):
            return {'error':'Confira a prévia antes de adicionar.'}
        return self._import(text, nova, nome, revision, preview=False)

    def _import(self, text, nova, nome, revision, *, preview):
        try:
            return prompts_io.ingest(self._store, prompts_io.parse(text), nova, nome,
                                     revision=revision, preview=preview, enabled=self._flag.is_file)
        except UnicodeError:
            return {'error':'Confira a codificação do texto.'}
        except ValueError as error:
            return {'error':str(error)}
        except (OSError,sqlite3.Error):
            return {'error':'Confira se a fila está ativa e tente novamente.'}

    @com_prompts
    def details(self, rid):
        with self.lock:
            try:
                return {'items': self._store.details(rid)}
            except ValueError as e:
                return {'error': str(e)}

    @com_prompts
    def delete_history(self, ids, clear_all):
        with self.lock:
            try:
                self._store.delete_archived(ids, clear_all)
                return {'ok': True}
            except ValueError as e:
                return {'error': str(e)}
            except sqlite3.Error:
                return {'error': 'Não foi possível excluir. Atualize o histórico e tente novamente.'}

    @com_prompts
    def save(self, id, title, body):
        if not isinstance(body, str) or not body.strip():
            return {'error': 'Escreva um prompt.'}
        if not isinstance(title, str) or len(title)>500 or len(body)>200000 or '\x00' in body+title:
            return {'error': 'Confira o tamanho e os caracteres do título e do prompt.'}
        title = title.strip() or body.strip().splitlines()[0][:65]
        with self.lock:
            if id is None:
                self._store.add(title, body)
            elif valid_id(id):
                with self._store.db:
                    row = self._store.db.execute(
                        'UPDATE prompts SET title=?,body=? WHERE id=? AND round_id=? AND queued=1',
                        (title,body,id,self._store.active()))
                    if not row.rowcount:
                        return {'error': 'Esse prompt saiu da fila.'}
            else:
                return {'error': 'Prompt inválido.'}
        return {'ok': True}

    @com_prompts
    def remove(self, id):
        if not valid_id(id):
            return {'error': 'Prompt inválido.'}
        with self.lock,self._store.db:
            self._store.db.execute('UPDATE prompts SET queued=0 WHERE id=? AND round_id=?',
                                  (id,self._store.active()))
        return {'ok': True}

    @com_prompts
    def reuse(self, id):
        with self.lock:
            try:
                items = self._store.details(id)
            except ValueError as e:
                return {'error': str(e)}
            row = self._store.db.execute('SELECT title FROM rounds WHERE id=?',(id,)).fetchone()
            if not row:
                return {'error': 'Essa rodada saiu do histórico.'}
            self._store.start_round(row['title'],items)
            return {'ok': True}

    def _receber_arquivos(self, files):
        token = secrets.token_hex(16)
        with self.lock:
            paths = tuple(str(p) for p in files) if files is not None and 0<len(files)<=1000 else ()
            self._drop = token, time.monotonic(), paths
        return token

    def accept_drop(self, token):
        with self.lock:
            if (not self._drop or type(token) is not str or token != self._drop[0]
                    or self._fechando.is_set()):
                return {'error':'Solte as imagens novamente.'}
            _, created, paths = self._drop
            self._drop = None
        if (time.monotonic()-created>15 or not paths
                or any(not Path(p).is_absolute() or len(Path(p).drive)!=2
                       or '..' in Path(p).parts for p in paths)):
            return {'error':'Solte até 1.000 imagens locais da mesma pasta.'}
        return self._batch.select(lambda: paths)

    def nova_versao(self):
        with self.lock:
            if time.monotonic() < self._proxima_consulta or self._fechando.is_set():
                return self._nova
            self._proxima_consulta = time.monotonic() + 60
        self._nova=atualizacao.verificar()
        return self._nova

    def abrir_versao(self):
        if self._nova:
            return atualizacao.abrir()
        return False

    def pick_images(self):
        window = self._window
        return self._batch.select(lambda: _on_ui(window, lambda: window.create_file_dialog(
            webview.OPEN_DIALOG, allow_multiple=True,
            file_types=('Imagens (*.png;*.jpg;*.jpeg;*.webp)','Todos os arquivos (*.*)'))))

    def start_batch(self, scale, fast, overwrite, retry=None, repair=False, repeat=None):
        with self.lock:
            if self._fechando.is_set():
                return {'error':'A janela está fechando.'}
            return self._batch.start(scale, fast, overwrite, retry, repair, repeat)

    def _fechar(self):
        self._fechando.set()
        with self.lock:
            self._batch.stop()

    def batch_status(self):
        return self._batch.status()

    def clear_batch(self):
        with self.lock:
            state = self._batch.clear()
            if 'error' not in state:
                self._drop = None
            return state

    def stop_batch(self):
        return self._batch.stop()

    def open_output(self):
        return self._batch.open_folder()

    def open_licenses(self):
        base = Path(sys.executable).parent if getattr(sys,'frozen',False) else BASE/'release'
        folder = base/'licenses'
        try:
            if folder.is_dir() and folder.resolve(strict=True) == folder:
                os.startfile(str(folder))
                return {'ok':True}
        except OSError:
            pass
        return {'error':'Confira a pasta licenses ao lado do aplicativo.'}

    def definir_tema(self, claro):
        if type(claro) is not bool:
            return False
        try:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, TEMA_CHAVE) as key:
                winreg.SetValueEx(key, "Claro", 0, winreg.REG_DWORD, int(claro))
            return True
        except OSError:
            return False

    def pin(self,value):
        window = self._window
        def apply_pin():
            window.on_top = bool(value)
        _on_ui(window, apply_pin)
    @com_prompts
    def connect(self):
        if not self.operation.acquire(False):return {'error':'Aguarde a operação atual.'}
        try:
            if self._fechando.wait(5):return {'error':'A janela está fechando.'}
            h=win.GetAncestor(win.WindowFromPoint(win.GetCursorPos()),2)
            if not browser(h):return {'error':'Ative a aba do Flow e tente conectar novamente.'}
            x,y=win.ScreenToClient(h,win.GetCursorPos());r=win.GetClientRect(h)
            if not(0<=x<r[2] and 0<=y<r[3]):return {'error':'Deixe o mouse dentro do campo de prompt.'}
            self._remember_target(h);return {'ok':True}
        finally:self.operation.release()
    @com_prompts
    def send(self,id):
        if not valid_id(id):return {'error':'Prompt inválido.'}
        if not self.operation.acquire(False):return {'error':'Aguarde a operação atual.'}
        try:
            with self.lock:
                if not self.target or not browser(self.target[0]):self._restore_target()
            if not self.target or not browser(self.target[0]):return {'error':'Conecte a janela do Flow.'}
            with self.lock:item=self._store.db.execute('SELECT * FROM prompts WHERE id=? AND queued=1 AND round_id=?',(id,self._store.active())).fetchone()
            if item is None:return {'error':'Esse prompt saiu da fila.'}
            if self._fechando.is_set():return {'error':'A janela está fechando.'}
            paste(item['body'],self.target)
            with self.lock:self._store.sent(item,win.GetWindowText(self.target[0]))
            return {'ok':True,'title':item['title']}
        except Exception as e:return {'error':str(e)}
        finally:self.operation.release()

if __name__=='__main__':
    ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    pelo_menu = sys.argv[1:2] == ['--menu'] or sys.argv[1:] == ['--upscale']
    api=Api()
    if pelo_menu:
        try:
            api._batch.load(selecao if sys.argv[1]=='--menu' else json.load(sys.stdin))
        except (ValueError, OSError, TypeError, AttributeError):
            api._encerrar()
            ctypes.windll.user32.MessageBoxW(None, 'Selecione imagens disponíveis na mesma pasta.', 'Upscale', 48)
            sys.exit(1)
    from diagnostico import VERSION
    titulo = f'Tucano · Ampliador de imagens v{VERSION}'
    claro = _tema_claro()
    api._window=webview.create_window(titulo,html=_pagina(claro),width=480,height=632,min_size=(360,410),on_top=True,background_color='#f6faf8' if claro else '#101c1c',text_select=True)
    api._window.expose(*_funcoes(api))
    api._window.events.closing += api._fechar
    # NavigateToString usa uma navegação interna inicial. Proteger após a carga local.
    api._window.events.loaded += lambda: _proteger_janela(api._window, api)
    if pelo_menu:
        api._window.events.loaded += api._window.restore
    from temporarios import perfil_web
    try:
        with perfil_web() as cache:
            webview.start(gui='edgechromium', private_mode=True, storage_path=str(cache))
    finally:
        api._encerrar()

