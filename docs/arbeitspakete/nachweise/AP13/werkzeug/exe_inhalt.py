"""Liest editor.fenster aus dem PYZ-Archiv einer PyInstaller-EXE und prüft den Aufruf von asksaveasfilename."""
import sys, types, marshal, hashlib, dis
from PyInstaller.archive.readers import CArchiveReader
exe = sys.argv[1]
car = CArchiveReader(exe)
pyz_name = [n for n in car.toc if n.endswith(".pyz")][0]
pyz = car.open_embedded_archive(pyz_name)
code = pyz.extract("editor.fenster")
if isinstance(code, (bytes, bytearray)):
    code = marshal.loads(code)
def alle(c):
    yield c
    for k in c.co_consts:
        if isinstance(k, types.CodeType):
            yield from alle(k)
dlg = [c for c in alle(code) if c.co_name == "_speichern_dialog"][0]
instr = [(i.opname, i.argval) for i in dis.get_instructions(dlg)]
kw = [a for o, a in instr if o in ("LOAD_CONST",) and isinstance(a, tuple)]
print("Archiv:", pyz_name, "| Modul editor.fenster gefunden")
print("Schlüsselwortnamen im Aufruf:", kw)
print("confirmoverwrite im Aufruf:", any("confirmoverwrite" in t for t in kw))
print("Konstante False geladen:", any(o in ("LOAD_CONST", "LOAD_SMALL_INT") and a is False for o, a in instr))
# Vergleich mit dem Quelltext
src = compile(open(sys.argv[2], encoding="utf-8").read(), "fenster.py", "exec")
sdlg = [c for c in alle(src) if c.co_name == "_speichern_dialog"][0]
print("Bytecode _speichern_dialog gleich wie aktueller Quelltext:", sdlg.co_code == dlg.co_code and sdlg.co_consts == dlg.co_consts)
