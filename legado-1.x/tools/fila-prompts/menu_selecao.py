"""Menu da versão aberta. O Windows entrega a seleção inteira por IDropTarget."""
import ctypes
from pathlib import Path
import sys
import win32api
import win32event
import winerror
import winreg

import pythoncom
from win32com.shell import shell, shellcon
from win32com.server import factory
from menu_upscale import abrir, validar_nome, EXTENSOES, kernel

CLSID = '{E9771AFF-C963-424A-9B88-62C5398D9381}'
BASE = r'Software\Classes'
COM = BASE + '\\CLSID\\' + CLSID
SERVER = COM + r'\LocalServer32'
HOME = Path(__file__).resolve()
EVENT = 'Local\\TucanoMenu.' + CLSID


def selecionar(paths):
    files = list(dict.fromkeys(Path(p) for p in paths))
    if not files or len({f.parent for f in files}) != 1:
        raise ValueError
    if len(files[0].drive) != 2 or kernel.GetDriveTypeW(files[0].anchor) == 4:
        raise ValueError
    for p in files:
        if (not p.is_absolute() or len(p.drive) != 2 or '..' in p.parts
                or not validar_nome(p.name) or p.is_symlink() or not p.is_file()):
            raise ValueError
    return files


class Selecao:
    _com_interfaces_ = [pythoncom.IID_IDropTarget]
    _public_methods_ = ['DragEnter', 'DragOver', 'DragLeave', 'Drop']

    def DragEnter(self, data, keys, pt, effect):
        return effect & 1

    def DragOver(self, keys, pt, effect):
        return effect & 1

    def DragLeave(self):
        pass

    def Drop(self, data, keys, pt, effect):
        try:
            items = shell.SHCreateShellItemArrayFromDataObject(data, shell.IID_IShellItemArray)
            files = selecionar(items.GetItemAt(i).GetDisplayName(shellcon.SIGDN_FILESYSPATH)
                               for i in range(items.GetCount()))
            abrir(files)
            return 1
        except Exception:
            ctypes.windll.user32.MessageBoxW(None, 'Não foi possível carregar a seleção. Escolha imagens locais da mesma pasta.', 'Tucano', 48)
            return 0


def servir():
    stop = win32event.CreateEvent(None, True, False, EVENT)
    if win32api.GetLastError() == winerror.ERROR_ALREADY_EXISTS:
        return
    handles = factory.RegisterClassFactories([CLSID], flags=pythoncom.REGCLS_MULTIPLEUSE)
    try:
        while win32event.MsgWaitForMultipleObjects(
                (stop,), False, win32event.INFINITE, win32event.QS_ALLINPUT
        ) == win32event.WAIT_OBJECT_0 + 1:
            if pythoncom.PumpWaitingMessages():
                break
    finally:
        factory.RevokeClassFactories(handles)


def parar():
    event = win32event.CreateEvent(None, True, False, EVENT)
    win32event.SetEvent(event)


def set_value(path, name, value):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, path) as key:
        winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)


def get_value(path, name=''):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
            return winreg.QueryValueEx(key, name)[0]
    except FileNotFoundError:
        return None


def registrar(remove=False):
    python = Path(sys.executable).with_name('pythonw.exe')
    command = f'"{python}" -E -s -B "{HOME}"'
    if not python.is_file() or get_value(SERVER) not in (None, command):
        raise RuntimeError('Confira a instalação do menu.')
    installed = r'Software\Microsoft\Windows\CurrentVersion\Uninstall\TucanoUpscale'
    if not remove and get_value(installed, 'InstallLocation'):
        raise RuntimeError('O Tucano instalado já controla o menu. Use o comando da instalação.')
    if remove:
        parar()
    else:
        set_value(COM, '', 'Tucano')
        set_value(SERVER, '', command)
        set_value(SERVER, 'ServerExecutable', str(python))
        set_value(COM + r'\PythonCOM', '', '__main__.Selecao')
    for ext in EXTENSOES:
        parent = BASE + '\\SystemFileAssociations\\' + ext + '\\shell\\'
        old = parent + 'TucanoUpscale'
        new = parent + 'TucanoSelecao'
        target = new + r'\DropTarget'
        if remove:
            if get_value(target,'CLSID') == CLSID:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, target)
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, new)
            if get_value(old, 'OcultoPor') == CLSID:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER,old,0,winreg.KEY_SET_VALUE) as key:
                    for name in ('LegacyDisable','OcultoPor'):
                        winreg.DeleteValue(key,name)
        else:
            if get_value(target,'CLSID') not in (None,CLSID):
                raise RuntimeError('Outro programa usa esta chave.')
            set_value(target,'CLSID',CLSID)
            for name,value in [('', 'Tucano'),('MUIVerb','Tucano'),('NeverDefault',''),('MultiSelectModel','Player')]:
                set_value(new,name,value)
            if get_value(old,'MUIVerb')=='Tucano' and get_value(old,'LegacyDisable') is None:
                set_value(old,'OcultoPor',CLSID)
                set_value(old,'LegacyDisable','')
    if remove and get_value(SERVER)==command:
        for path in [SERVER, COM + r'\PythonCOM', COM]:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER,path)
    ctypes.windll.shell32.SHChangeNotify(0x08000000,0,None,None)


if __name__ == '__main__':
    if sys.argv[1:] in (['--ativar'], ['--remover']):
        registrar(sys.argv[1]=='--remover')
    elif sys.argv[1:] == ['--parar']:
        parar()
    else:
        servir()
