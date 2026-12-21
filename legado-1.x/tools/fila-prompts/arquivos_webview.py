"""Arquivos entregues por WebView2. Não aceitar caminhos enviados como texto pela página."""
import ctypes as c
from contextlib import contextmanager
from uuid import UUID

# Interfaces COM públicas, como declaradas em WebView2.h (SDK 1.0.2903.40).
# O runtime Evergreen tem AdditionalObjects. A biblioteca .NET do pywebview 4.4.1
# expõe apenas a versão inicial do evento e requer QueryInterface para a extensão.
_ARGS2 = '06fc7ab7-c90c-4297-9389-33ca01cf6d5e'
_FILE = 'f2c19559-6bc1-4583-a757-90021be9afec'
_PTR = c.c_void_p


def _call(obj, slot, *args):
    if not obj:
        raise ValueError('Objeto ausente')
    signature = c.WINFUNCTYPE(c.HRESULT, _PTR, *(type(a) for a in args))
    method = c.cast(obj, c.POINTER(c.POINTER(_PTR)))[0][slot]
    signature(method)(obj, *args)


@contextmanager
def _object(obj, slot, *args):
    from System import IntPtr
    from System.Runtime.InteropServices import Marshal
    result = _PTR()
    _call(obj, slot, *args, c.pointer(result))
    if not result:
        raise ValueError('Objeto não recebido')
    try:
        yield result
    finally:
        Marshal.Release(IntPtr(result.value))


def _query(obj, iid):
    guid = c.create_string_buffer(UUID(iid).bytes_le, 16)
    return _object(obj, 0, c.pointer(guid))


def _paths(unknown):
    from System import IntPtr
    from System.Runtime.InteropServices import Marshal
    # IUnknown + os três métodos da versão inicial do evento.
    with _query(unknown, _ARGS2) as event, _object(event, 6) as items:
        size = c.c_uint()
        _call(items, 3, c.pointer(size))
        if not 0 < size.value <= 1000:
            raise ValueError('Quantidade de arquivos inválida')
        paths = []
        for index in range(size.value):
            with _object(items, 4, c.c_uint(index)) as item, _query(item, _FILE) as file:
                text = _PTR()
                _call(file, 3, c.pointer(text))
                if not text:
                    raise ValueError('Arquivo sem caminho local')
                try:
                    paths.append(c.wstring_at(text))
                finally:
                    Marshal.FreeCoTaskMem(IntPtr(text.value))
        return paths


def arquivos(event):
    from System.Reflection import BindingFlags
    from System.Runtime.InteropServices import Marshal
    if hasattr(event, 'AdditionalObjects'):
        items = event.AdditionalObjects
        if not 0 < items.Count <= 1000:
            raise ValueError('Quantidade de arquivos inválida')
        return [str(items[i].Path) for i in range(items.Count)]
    field = event.GetType().GetField('_rawNative', BindingFlags.NonPublic | BindingFlags.Instance)
    if field is None:
        raise ValueError('Atualize o WebView2')
    ptr = Marshal.GetIUnknownForObject(field.GetValue(event))
    try:
        return _paths(_PTR(ptr.ToInt64()))
    finally:
        Marshal.Release(ptr)
