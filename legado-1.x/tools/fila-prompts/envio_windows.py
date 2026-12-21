import time, re
import win32gui as win
import win32api as api
import win32con as con
import win32clipboard as clip
import win32process
from win32com.client import Dispatch
import pythoncom
import psutil

def browser(hwnd):
    try:
        name=psutil.Process(win32process.GetWindowThreadProcessId(hwnd)[1]).name().lower()
        return win.IsWindow(hwnd) and name in ('firefox.exe','chrome.exe','msedge.exe','brave.exe','opera.exe') and bool(re.search(r'\bflow\b', win.GetWindowText(hwnd), re.I))
    except (psutil.Error,win.error):return False

def paste(text,target):
    hwnd,rx,ry=target
    if not browser(hwnd):raise ValueError('Abra o Flow no navegador e marque novamente o campo.')
    if win.IsIconic(hwnd):win.ShowWindow(hwnd,con.SW_RESTORE)
    pythoncom.CoInitialize()
    try:
        shell=Dispatch('WScript.Shell')
        shell.SendKeys('%')
        win.SetForegroundWindow(hwnd)
    finally:
        pythoncom.CoUninitialize()
    time.sleep(.2)
    if not browser(hwnd) or win.GetForegroundWindow()!=hwnd:raise ValueError('Não consegui ativar a janela. Clique no Flow e tente novamente.')
    clip.OpenClipboard()
    try:clip.EmptyClipboard();clip.SetClipboardData(con.CF_UNICODETEXT,text)
    finally:clip.CloseClipboard()
    # Replace the contents of the marked input. Never send Enter.
    for key in (ord('A'),ord('V')):
        if not browser(hwnd) or win.GetForegroundWindow()!=hwnd:
            raise ValueError('A janela mudou. Confira o Flow antes de repetir.')
        api.keybd_event(con.VK_CONTROL,0,0,0)
        try:
            api.keybd_event(key,0,0,0)
            api.keybd_event(key,0,con.KEYEVENTF_KEYUP,0)
        finally:
            api.keybd_event(con.VK_CONTROL,0,con.KEYEVENTF_KEYUP,0)
        time.sleep(.08)

