"""
AP13 – Liest editor.fenster aus dem PYZ-Archiv einer PyInstaller-EXE und prüft die Behebungen P-1 und P-3.
  exe_inhalt_p3.py EDITOR.EXE FENSTER.PY
P-1: _speichern_dialog übergibt confirmoverwrite=False.
P-3: oeffnen() übergibt _geladen_text ohne Aufruf; _laden_ausfuehren() ruft den Text erst nach dem Laden auf (callable).
Zusätzlich: Bytecode aller Funktionen des Moduls gleich wie der angegebene Quelltext.
"""
import dis
import marshal
import sys
import types

from PyInstaller.archive.readers import CArchiveReader


def alle(c, pfad=""):
    name = f"{pfad}.{c.co_name}" if pfad else c.co_name
    yield name, c
    for k in c.co_consts:
        if isinstance(k, types.CodeType):
            yield from alle(k, name)


def funktion(code, name):
    treffer = [c for n, c in alle(code) if n.endswith("." + name)]
    return treffer[0]


def befehle(c):
    return [(i.opname, i.argval) for i in dis.get_instructions(c)]


def oeffnen_ruft_text_vorher_auf(c):
    """True, wenn _geladen_text in oeffnen() direkt (ohne Argumente) aufgerufen wird (alter Stand).
    Neuer Stand: nach dem Laden von _geladen_text folgt nur der äussere Aufruf von _laden_ausfuehren (2 Argumente)."""
    b = befehle(c)
    for i, (op, arg) in enumerate(b):
        if op in ("LOAD_ATTR", "LOAD_METHOD") and str(arg).endswith("_geladen_text"):
            naechster = next((o, a) for o, a in b[i + 1:] if o not in ("CACHE", "NOP"))
            return naechster[0] in ("CALL", "CALL_METHOD") and naechster[1] == 0
    return None


exe, quelle = sys.argv[1], sys.argv[2]
car = CArchiveReader(exe)
pyz_name = [n for n in car.toc if n.endswith(".pyz")][0]
code = car.open_embedded_archive(pyz_name).extract("editor.fenster")
if isinstance(code, (bytes, bytearray)):
    code = marshal.loads(code)
src = compile(open(quelle, encoding="utf-8").read(), "fenster.py", "exec")
print("Archiv:", pyz_name, "| Modul editor.fenster gefunden")

dlg = funktion(code, "_speichern_dialog")
kw = [a for o, a in befehle(dlg) if o == "LOAD_CONST" and isinstance(a, tuple)]
print("P-1 confirmoverwrite im Aufruf:", any("confirmoverwrite" in t for t in kw))
print("P-1 Konstante False geladen:", any(o in ("LOAD_CONST", "LOAD_SMALL_INT") and a is False for o, a in befehle(dlg)))

oe = funktion(code, "oeffnen")
print("P-3 oeffnen() ruft _geladen_text vor dem Laden auf:", oeffnen_ruft_text_vorher_auf(oe))
la = funktion(code, "_laden_ausfuehren")
print("P-3 _laden_ausfuehren() verwendet callable:", "callable" in la.co_names)

exe_f = {n: c for n, c in alle(code)}
src_f = {n: c for n, c in alle(src)}
ungleich = sorted(n for n in set(exe_f) | set(src_f)
                  if n not in exe_f or n not in src_f
                  or exe_f[n].co_code != src_f[n].co_code or exe_f[n].co_names != src_f[n].co_names)
print(f"Funktionen im Modul: EXE {len(exe_f)}, Quelltext {len(src_f)}")
print("Bytecode aller Funktionen gleich wie Quelltext:", not ungleich)
if ungleich:
    print("Abweichend:", ", ".join(n.replace("<module>.", "") for n in ungleich))
