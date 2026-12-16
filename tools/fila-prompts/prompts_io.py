"""Contrato compartilhado entre o editor local e a automação."""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

LIMIT = 4 * 1024 * 1024
MAX_ITEMS = 500


def profile():
    base = Path(os.environ['LOCALAPPDATA']) / 'DesignBRUpscale' / 'prompts'
    # A distribuição tem uma fila própria, inclusive no computador de desenvolvimento.
    return base / ('app' if getattr(sys, 'frozen', False) else 'source')


def database(base):
    # Nunca procurar bancos no diretório do pacote, mesmo ao atualizar.
    path = base / 'prompts.sqlite3'
    if path.is_symlink():
        raise OSError('Banco redirecionado.')
    return path


def parse(text, fmt='text'):
    if not isinstance(text, str) or len(text.encode('utf8')) > LIMIT or '\0' in text:
        raise ValueError('Use até 4 MiB de texto UTF-8.')
    text = text.removeprefix('\ufeff').replace('\r\n','\n').replace('\r','\n')
    if fmt == 'json':
        try:
            raw = json.loads(text)
        except (ValueError, RecursionError):
            raise ValueError('JSON inválido. Envie uma lista de prompts.') from None
    elif re.match(r'^#[ \t]', text.lstrip()):
        raw = []
        for block in re.split(r'(?m)^#[ \t]+', text.lstrip(), maxsplit=MAX_ITEMS+1)[1:]:
            title, _, body = block.partition('\n')
            if not title.strip():
                raise ValueError('Escreva o título após #.')
            raw.append(dict(title=title, body=body))
    else:
        raw = [dict(body=text)]
    if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_ITEMS:
        raise ValueError('Envie de 1 a 500 prompts por vez.')
    items = []
    for n, item in enumerate(raw, 1):
        if (not isinstance(item, dict) or set(item)-{'title','body','prompt'}
                or ('body' in item and 'prompt' in item)):
            raise ValueError(f'Confira os campos do item {n}. Use title e body.')
        body = item.get('body', item.get('prompt'))
        title = item.get('title', '')
        if (not isinstance(title,str) or not isinstance(body,str) or not body.strip()
                or len(title)>500 or len(body.strip())>200000 or '\0' in title+body):
            raise ValueError(f'Confira o item {n}. Use até 500 caracteres no título e 200.000 no texto.')
        body = body.strip().replace('\r\n','\n').replace('\r','\n')
        title = title.strip() or body.splitlines()[0][:65]
        (title+body).encode('utf8')
        items.append(dict(title=title,body=body))
    return items


def ingest(store, items, new, name='', *, preview=False, revision=None, request_id=None, enabled=None):
    if type(new) is not bool or not isinstance(name,str) or len(name)>500 or '\0' in name:
        raise ValueError('Confira o nome da rodada. Use até 500 caracteres.')
    if request_id is not None and not re.fullmatch(r'[a-zA-Z0-9._:-]{1,128}',request_id):
        raise ValueError('Identificador de requisição inválido.')
    name = name.strip() or 'Nova rodada'
    db = store.db
    with db:
        db.execute('BEGIN' if preview else 'BEGIN IMMEDIATE')
        if enabled and not enabled():
            raise PermissionError('Fila desativada.')
        current = store.revision()
        if revision is not None and current != revision:
            raise ValueError('A fila mudou. Confira a prévia novamente.')
        if request_id:
            digest = hashlib.sha256(json.dumps([new,name,items]).encode()).hexdigest()
            previous = db.execute('SELECT * FROM imports WHERE key=?',(request_id,)).fetchone()
            if previous:
                if previous['digest'] != digest:
                    raise ValueError('O identificador já foi usado para outro pedido.')
                return dict(ok=True, count=0, duplicates=0, round_id=previous['round_id'], replayed=True)
        active = store.active()
        seen = set()
        if not new:
            for row in db.execute('SELECT body FROM prompts WHERE queued=1 AND round_id=?',(active,)):
                seen.add(row[0].strip().replace('\r\n','\n').replace('\r','\n'))
        accepted = []
        for item in items:
            if item['body'] not in seen:
                accepted.append(item)
                seen.add(item['body'])
        if not preview:
            if new:
                active = store.start_round(name,accepted,within_transaction=True)
            else:
                db.executemany('INSERT INTO prompts(title,body,round_id) VALUES(?,?,?)',
                               [(x['title'],x['body'],active) for x in accepted])
            if request_id:
                db.execute('INSERT INTO imports(key,digest,round_id) VALUES(?,?,?)',
                           (request_id,digest,active))
        return dict(ok=True, count=len(accepted), duplicates=len(items)-len(accepted),
                    revision=store.revision(), round_id=None if preview and new else active)
