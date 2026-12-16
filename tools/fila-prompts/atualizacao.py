"""Aviso de versão. Sem telemetria, download ou execução de código remoto."""
import json
import re
import webbrowser
from http.client import HTTPException
from urllib.request import Request, HTTPRedirectHandler, build_opener
from diagnostico import VERSION

ENDPOINT = 'https://api.github.com/repos/novaisdsgn/upscale/releases/latest'
PAGE = 'https://github.com/novaisdsgn/upscale/releases/latest'


class SemRedirecionamento(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def verificar():
    try:
        req = Request(ENDPOINT, headers={'Accept':'application/vnd.github+json','User-Agent':'Tucano-Windows'})
        with build_opener(SemRedirecionamento()).open(req,timeout=5) as response:
            payload = json.loads(response.read(131073).decode('utf-8'))
        if not isinstance(payload,dict) or payload.get('draft') or payload.get('prerelease'):
            return ''
        tag = payload.get('tag_name','')
        if isinstance(tag,str) and re.fullmatch(r'v[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}',tag):
            if tuple(map(int,tag[1:].split('.'))) > tuple(map(int,VERSION.split('.'))):
                return tag[1:]
    except (OSError, ValueError, RecursionError, HTTPException):
        pass
    return ''


def abrir():
    return webbrowser.open(PAGE)
