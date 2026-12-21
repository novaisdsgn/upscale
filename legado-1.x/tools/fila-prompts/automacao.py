"""Comandos locais do Upscale. Entrada e resposta em UTF-8, sem servidor."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys
import time

import prompts_io as queue
from storage import Store


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError('Argumentos inválidos. Consulte UpscaleCLI.exe schema.')


def parser():
    p = Parser(prog='UpscaleCLI', description='Automação local do Upscale. Consulte schema para o contrato JSON.',
               allow_abbrev=False)
    commands = p.add_subparsers(dest='command', required=True)
    commands.add_parser('schema', help='Contrato de automação')
    commands.add_parser('status', help='Estado local sem ler a fila')
    commands.add_parser('prepare-engine', help='Conferir o motor ou obter do lançamento oficial')
    prompts = commands.add_parser('prompts', help='Fila opcional').add_subparsers(dest='action',required=True)
    ls = prompts.add_parser('list', allow_abbrev=False)
    ls.add_argument('--full', action='store_true', help='Incluir o texto de cada prompt')
    add = prompts.add_parser('add', allow_abbrev=False)
    add.add_argument('--file',required=True,help='Arquivo UTF-8 ou - para entrada padrão')
    add.add_argument('--format',choices=['text','json'],default='text')
    add.add_argument('--new-round',metavar='NOME')
    add.add_argument('--request-id')
    add.add_argument('--dry-run',action='store_true')
    up = commands.add_parser('upscale', allow_abbrev=False, help='Criar cópias na subpasta upscaled')
    up.add_argument('--scale',type=int,choices=[2,3],default=3)
    up.add_argument('--mode',choices=['fast','normal'],default='fast')
    up.add_argument('--file',help='Lista JSON de caminhos ou - para entrada padrão')
    up.add_argument('--dry-run',action='store_true')
    up.add_argument('images',nargs='*')
    return p


def read(source, stdin):
    if source == '-':
        if stdin.isatty():
            raise ValueError('Forneça dados pela entrada padrão ou indique um arquivo.')
        data = stdin.read(queue.LIMIT+1)
    else:
        import win32file
        p = Path(source).absolute()
        if (len(p.drive)!=2 or p.is_reserved() or ':' in str(p)[2:] or win32file.GetDriveType(p.anchor)==4
                or p.is_symlink() or not p.is_file() or p.resolve()!=p):
            raise ValueError('Use um arquivo local sem redirecionamento.')
        with p.open('rb') as f:
            data = f.read(queue.LIMIT+1)
    if len(data)>queue.LIMIT:
        raise ValueError('O limite é 4 MiB.')
    return data.decode('utf-8-sig')


def execute(argv, stdin):
    a = parser().parse_args(argv)
    if a.command == 'prepare-engine':
        if not getattr(sys,'frozen',False):
            sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        import preparar_motor
        preparar_motor.main()
        return dict(ok=True,engine_present=True)
    if a.command=='schema':
        return dict(ok=True, version=1, encoding='UTF-8', max_bytes=queue.LIMIT,
                    commands=['status','prepare-engine','prompts list [--full]',
                              'prompts add --file PATH|- [--format text|json] [--new-round NAME] [--request-id KEY] [--dry-run]',
                              'upscale [--scale 2|3] [--mode fast|normal] [--dry-run] (PATH... | --file PATH|-)'],
                    prompts=dict(default='append',enabled_by='GUI',max_items=queue.MAX_ITEMS,
                                 json=[{'title':'Título opcional','body':'Texto'}],text='# Título\nTexto\n# Outro\nTexto 2',
                                 limits={'title':500,'body':200000},request_id='[a-zA-Z0-9._:-]{1,128}'),
                    upscale=dict(json=['C:\\Fotos\\A.png'],copies_only=True,same_folder=True,scale=3,mode='fast'),
                    exit_codes={0:'ok',2:'invalid',3:'disabled',4:'failed',130:'cancelled'})
    flag = queue.profile()/'ativo'
    if a.command=='status':
        from ampliar import REALESRGAN_EXE, MODELS_DIR
        models = ['realesr-animevideov3-x2','realesr-animevideov3-x3','realesrgan-x4plus']
        return dict(ok=True, version=1, prompts_enabled=flag.is_file(), engine_present=REALESRGAN_EXE.is_file(),
                    models=[n for n in models if all((MODELS_DIR/(n+s)).is_file() for s in ('.bin','.param'))])
    if a.command=='upscale':
        from ampliar import Batch
        if bool(a.images) == bool(a.file):
            raise ValueError('Indique imagens ou uma lista JSON.')
        paths = json.loads(read(a.file,stdin)) if a.file else a.images
        if not isinstance(paths,list) or not 1<=len(paths)<=1000 or not all(isinstance(v,str) and v for v in paths):
            raise ValueError('Use uma lista de 1 a 1000 caminhos.')
        batch=Batch()
        batch.load(paths)
        if a.dry_run:
            return dict(ok=True, dry_run=True, count=len(batch.files), folder=str(batch.files[0].parent/'upscaled'))
        state=batch.start(a.scale, a.mode=='fast',False)
        if 'error' in state:
            return dict(ok=False,**state)
        try:
            while state['busy']:
                time.sleep(.15)
                state=batch.status()
        except KeyboardInterrupt:
            batch.stop()
            raise
        return dict(ok=all(row['status']=='done' for row in state['rows']),**state)
    if not flag.is_file():
        raise PermissionError('Ative a fila pelo balão do Upscale.')
    if a.action=='add':
        items=queue.parse(read(a.file,stdin),a.format)
    if not flag.is_file():
        raise PermissionError('Fila desativada.')
    with closing(Store(queue.database(queue.profile()))) as store:
        store.migrate()
        if a.action=='list':
            with store.db:
                store.db.execute('BEGIN')
                active=store.active()
                sql=('SELECT id,title,body FROM prompts' if a.full else 'SELECT id,title FROM prompts')
                rows=store.db.execute(sql+' WHERE queued=1 AND round_id=? ORDER BY id',(active,))
                return dict(ok=True,round_id=active,items=[dict(x) for x in rows])
        result=queue.ingest(store,items,a.new_round is not None,a.new_round or '',
                            request_id=a.request_id,preview=a.dry_run,enabled=flag.is_file)
        result.pop('revision',None)
        return dict(dry_run=a.dry_run,**result)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        output=execute(sys.argv[1:],sys.stdin.buffer)
        code=0 if output['ok'] else 4
    except KeyboardInterrupt:
        code,output=130,dict(ok=False,error='Cancelado.')
    except PermissionError as exc:
        if exc.errno is None:
            code,output=3,dict(ok=False,error=str(exc))
        else:
            code,output=4,dict(ok=False,error='Sem permissão de acesso.')
    except (UnicodeError,json.JSONDecodeError,RecursionError):
        code,output=2,dict(ok=False,error='Confira a entrada UTF-8 e a estrutura do JSON.')
    except ValueError as exc:
        code,output=2,dict(ok=False,error=str(exc))
    except (OSError,sqlite3.Error):
        code,output=4,dict(ok=False,error='Confira o caminho, a instalação e as permissões locais.')
    except Exception:
        code,output=4,dict(ok=False,error='Não foi possível concluir a operação.')
    print(json.dumps(output,ensure_ascii=False,allow_nan=False))
    return code


if __name__=='__main__':
    raise SystemExit(main())
