"""Stellt docs/arbeitspakete/nachweise/AP14/ zusammen: Kopien mit Platzhaltern statt persönlicher Pfade, Text mit LF."""
import hashlib
import os
import re
import shutil
import sys
from pathlib import Path

PROJEKT = Path(sys.argv[1]).resolve()
S = Path(sys.argv[2]).resolve()                       # Scratchpad
L = Path(os.environ["LOCALAPPDATA"]) / "Temp"
ZIEL = PROJEKT / "docs" / "arbeitspakete" / "nachweise" / "AP14"
TEXT = {".txt", ".json", ".log", ".conf", ".py", ".ps1", ".md"}
BENUTZER = Path.home().name

ERSATZ = []
for basis in (str(PROJEKT), str(Path.home())):
    for v in (basis, basis.replace("\\", "/"), basis.replace("\\", "\\\\")):
        ERSATZ.append(v)


def anonym(text):
    proj = str(PROJEKT)
    for v, n in ((proj, "<Projekt>"), (proj.replace("\\", "/"), "<Projekt>"), (proj.replace("\\", "\\\\"), "<Projekt>"),
                 (proj.lower(), "<Projekt>")):
        text = text.replace(v, n)
    home = str(Path.home())
    for v, n in ((home, "C:\\Users\\<Benutzer>"), (home.replace("\\", "/"), "C:/Users/<Benutzer>"),
                 (home.replace("\\", "\\\\"), "C:\\\\Users\\\\<Benutzer>")):
        text = re.sub(re.escape(v), lambda _m, n=n: n, text, flags=re.IGNORECASE)
    text = re.sub(r"([A-Za-z]:)(\\+|/)Users(\\+|/)" + re.escape(BENUTZER) + r"(?![A-Za-z])",
                  lambda m: f"{m.group(1)}{m.group(2)}Users{m.group(3)}<Benutzer>", text, flags=re.IGNORECASE)
    return text


def kopie(quelle, ziel_rel):
    quelle = Path(quelle)
    if not quelle.is_file():
        print("FEHLT", quelle)
        return
    ziel = ZIEL / ziel_rel
    ziel.parent.mkdir(parents=True, exist_ok=True)
    if quelle.suffix.lower() in TEXT:
        roh = quelle.read_bytes()
        bom = roh.startswith(b"\xef\xbb\xbf")
        text = roh.decode("utf-8-sig", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
        daten = anonym(text).encode("utf-8")
        ziel.write_bytes((b"\xef\xbb\xbf" if bom else b"") + daten)
    else:
        shutil.copyfile(quelle, ziel)


def ordner(quelle, ziel_rel, muster=("*",), ohne=(".db", ".lock")):
    quelle = Path(quelle)
    for m in muster:
        for d in sorted(quelle.rglob(m)):
            if d.is_file() and d.suffix.lower() not in ohne and "localappdata" not in d.parts \
                    and "appdata" not in d.parts and "appdata_ap14" not in d.parts:
                kopie(d, Path(ziel_rel) / d.relative_to(quelle))


import time
for _ in range(10):                                    # OneDrive sperrt Ordner kurzzeitig
    try:
        if ZIEL.exists():
            shutil.rmtree(ZIEL)
        break
    except PermissionError:
        time.sleep(2)
ZIEL.mkdir(parents=True, exist_ok=True)

# AP14.1 Machbarkeit
for n in ("ap14_1_lauf1", "ap14_1_mit_1", "ap14_1_mit_2", "ap14_1_ohne"):
    kopie(S / f"{n}.json", f"machbarkeit/{n}.json")
# Regression
for b in ("grundlagen", "bridge", "gui", "dozent", "simulator", "editor"):
    for lauf in (1, 2):
        kopie(S / f"sa3_l{lauf}_{b}.txt", f"regression/vorlauf/lauf{lauf}_{b}.txt")
        kopie(S / "endlauf" / f"lauf{lauf}_{b}.txt", f"regression/endlauf/lauf{lauf}_{b}.txt")
kopie(S / "gui_selbsttest_1.txt", "regression/vorlauf/gui_selbsttest.txt")
kopie(S / "endlauf" / "gui_selbsttest.txt", "regression/endlauf/gui_selbsttest.txt")
kopie(S / "tasks_sa3_vorlauf.txt", "regression/vorlauf/zusammenfassung.txt")
kopie(S / "tasks_endlauf.txt", "regression/endlauf/zusammenfassung.txt")
# Selbsttest des Statusfensters
for lauf, q in (("lauf1", S / "ap14_selbsttest1"), ("lauf2", S / "ap14_selbsttest2"), ("lauf3", S / "ap14_selbsttest3"),
                ("endlauf", S / "endlauf" / "selbsttest")):
    kopie(q / "stdout.txt", f"selbsttest/{lauf}/stdout.txt")
    if (q / "ergebnis.json").exists():
        kopie(q / "ergebnis.json", f"selbsttest/{lauf}/ergebnis.json")
# Realtests
for lauf, q, so in (("lauf1", S / "ap14_real1", S / "ap14_real1_stdout.txt"),
                    ("lauf2", S / "ap14_real2", S / "ap14_real2_stdout.txt"),
                    ("endlauf", S / "endlauf" / "real", S / "endlauf" / "real_stdout.txt")):
    kopie(so, f"real/{lauf}/stdout.txt")
    ordner(q, f"real/{lauf}", ("*.json", "*.conf", "*.log"))
for lauf in ("knx1", "knx2"):
    kopie(S / f"ap14_{lauf}_stdout.txt", f"real_knx/{lauf}/stdout.txt")
    ordner(S / f"ap14_{lauf}", f"real_knx/{lauf}", ("*.json", "*.conf", "*.log", "*.txt"))
# Diagnose Last
kopie(S / "diagnose_last_1.txt", "diagnose_last/messung_A_bis_E.txt")
kopie(S / "diagnose_last_2.txt", "diagnose_last/messung_B_und_F.txt")
# EXE
kopie(S / "bau_dozent_ap14.txt", "exe/bau_dozent.txt")
for i, (pruef, ap10) in enumerate((("transferarbeit_ap14_exe_lauf1", "transferarbeit_ap14_ap10pruefung_lauf1"),
                                   ("transferarbeit_ap14_exe_lauf2", "transferarbeit_ap14_ap10pruefung_lauf2"),
                                   ("transferarbeit_ap14_exe_lauf3", "transferarbeit_ap14_ap10pruefung_lauf3"),
                                   ("transferarbeit_ap14_exe", "transferarbeit_ap14_ap10pruefung")), start=1):
    so = S / ("exe_pruefung_ap14_stdout.txt" if i == 1 else f"exe_pruefung_ap14_stdout{i}.txt")
    kopie(so, f"exe/lauf{i}/stdout.txt")
    ordner(L / pruef, f"exe/lauf{i}", ("*.json", "*.txt", "*.conf", "*.log"))
    if (L / ap10).exists():
        ordner(L / ap10, f"exe/lauf{i}/ap10_pruefung", ("*.json",))
# Werkzeuge
for n in ("werkzeug_ap14.py", "werkzeug_ap14_knx.py", "exe_pruefung_ap14.py", "exe_pruefung_ap10_fuer_ap14.py",
          "uia14.ps1", "diagnose_last.py", "diagnose_last2.py", "nachweise_ap14.py"):
    kopie(S / n, f"werkzeuge/{n}")
# Bilder
BILDER = [
    (S / "ap14_selbsttest1" / "ap14_2_teams.png", "SF3_2_teams_vor_layoutkorrektur.png"),
    (S / "ap14_selbsttest1" / "ap14_10_teams.png", "SF5_10_teams_vor_layoutkorrektur.png"),
    (S / "endlauf" / "selbsttest" / "ap14_2_teams.png", "SF3_2_teams.png"),
    (S / "endlauf" / "selbsttest" / "ap14_4_teams.png", "SF4_4_teams.png"),
    (S / "endlauf" / "selbsttest" / "ap14_10_teams.png", "SF5_10_teams.png"),
    (S / "endlauf" / "selbsttest" / "ap14_detail.png", "SF7_detailansicht.png"),
    (S / "endlauf" / "selbsttest" / "ap14_unterbruch.png", "SF9_unterbruch.png"),
    (S / "endlauf" / "real" / "ap14_real_3_teams.png", "R1_R3_3_teams_filterstoerung.png"),
    (S / "endlauf" / "real" / "ap14_real_unterbruch.png", "R4_broker_gestoppt.png"),
    (S / "endlauf" / "real" / "ap14_real_10_teams.png", "R5_10_teams.png"),
    (S / "ap14_knx2" / "ap14_real_knx_ein.png", "R2_knx_rueckmeldung_ein.png"),
    (S / "ap14_knx2" / "ap14_real_knx_bridge_offline.png", "R2_bridge_offline.png"),
    (L / "transferarbeit_ap14_exe" / "ap14_exe_statusfenster.png", "X2_exe_statusfenster.png"),
]
for q, n in BILDER:
    kopie(q, f"bilder/{n}")

# Prüfung auf persönliche Angaben
treffer = []
for d in ZIEL.rglob("*"):
    if d.is_file() and d.suffix.lower() in TEXT:
        t = d.read_text(encoding="utf-8-sig", errors="replace")
        for wort in (BENUTZER, PROJEKT.parts[3] if len(PROJEKT.parts) > 3 else BENUTZER):   # Benutzer, Synchronisationsordner
            if wort.lower() in t.lower():
                treffer.append((str(d.relative_to(ZIEL)), wort))
print("Treffer persönlicher Angaben:", treffer)
print("Dateien:", sum(1 for d in ZIEL.rglob("*") if d.is_file()))
