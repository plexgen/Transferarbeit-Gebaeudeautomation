"""AP9 – Rohdaten nach docs/arbeitspakete/nachweise/AP9/ übernehmen (Platzhalter, gzip für grosse Dateien, Manifest).
Aufruf: python -B archivieren.py <projekt>"""
import gzip
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

PROJEKT = Path(sys.argv[1]).resolve()
HIER = Path(__file__).resolve().parent
ZIEL = PROJEKT / "docs" / "arbeitspakete" / "nachweise" / "AP9"
GRENZE = 300 * 1024
TEXT = {".txt", ".jsonl", ".log", ".json", ".conf", ".py", ".ps1"}
AUSSCHLUSS = {"dozent.db"}

LAEUFE = {  # Quelle → Zielordner, Konsolenausgabe
    "lauf1_trocken": ("lauf1", "lauf1_trocken_konsole.txt"),
    "lauf4_gesamt": ("lauf4", "lauf4_gesamt_konsole.txt"),
    "lauf5_knx": ("lauf5", "lauf5_knx_konsole.txt"),
    "lauf6_knx_neustart": ("lauf6", "lauf6_knx_neustart_konsole.txt"),
    "lauf7_knx_abweichung": ("lauf7", "lauf7_knx_abweichung_konsole.txt"),
}
NUR_KONSOLE = {"lauf2": "lauf2_gesamt_konsole.txt", "lauf3": "lauf3_gesamt_konsole.txt"}
WERKZEUGE = ["werkzeug_ap9_lauf2.py", "werkzeug_ap9_lauf4.py", "werkzeug_ap9.py", "huelle.py", "uia9.ps1",
             "archivieren.py"]


def ersetzungen():
    paare = [(str(HIER), "<ARBEITSORDNER>")]
    for var, ph in (("LOCALAPPDATA", "<LOCALAPPDATA>"), ("APPDATA", "<APPDATA>"), ("USERPROFILE", "<BENUTZER>")):
        if os.environ.get(var):
            paare.append((os.environ[var], ph))
    paare.append((str(PROJEKT), "<PROJEKT>"))
    paare.append((str(Path(sys.executable).parent.parent), "<VENV>"))
    paare.append((sys.base_prefix, "<PYTHON>"))
    return sorted(paare, key=lambda x: -len(x[0]))


PAARE = ersetzungen()


def platzhalter(text):
    for alt, neu in PAARE:
        for form in {alt, alt.replace("\\", "/"), alt.replace("\\", "\\\\")}:
            text = re.sub(re.escape(form), lambda _m: neu, text, flags=re.IGNORECASE)
    name = os.environ.get("USERNAME")
    if name and len(name) >= 3:
        text = re.sub(rf"\b{re.escape(name)}\b", "<BENUTZERNAME>", text, flags=re.IGNORECASE)
    return text


def sha(b):
    return hashlib.sha256(b).hexdigest()


eintraege = []   # (rel, sha, groesse, sha_quelle|None, groesse_quelle, sha_entpackt|None, art)


def ablegen(quelle: Path, rel: str):
    roh = quelle.read_bytes()
    daten, art = roh, "bytegleich"
    if quelle.suffix in TEXT:
        text = roh.decode("utf-8", errors="surrogateescape")
        neu = platzhalter(text)
        if neu != text:
            daten, art = neu.encode("utf-8", errors="surrogateescape"), "Platzhalter"
    entpackt = None
    if len(daten) > GRENZE:
        entpackt = sha(daten)
        daten = gzip.compress(daten, compresslevel=9, mtime=0)
        rel += ".gz"
        art += "+gzip"
    ziel = ZIEL / rel
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_bytes(daten)
    eintraege.append((rel, sha(daten), len(daten), sha(roh) if art != "bytegleich" else None, len(roh), entpackt, art))


def main():
    if ZIEL.exists():
        print("Ziel existiert bereits – Abbruch", ZIEL)
        return 1
    ausgeschlossen = []
    for quelle, (name, konsole) in LAEUFE.items():
        ablegen(HIER / konsole, f"{name}/stdout.txt")
        for f in sorted((HIER / quelle).rglob("*")):
            if not f.is_file():
                continue
            rel = f.relative_to(HIER / quelle).as_posix()
            if f.name in AUSSCHLUSS:
                ausgeschlossen.append(f"{name}/{rel}")
                continue
            if f.suffix == ".png":
                ablegen(f, f"bilder/{f.name}")
            else:
                ablegen(f, f"{name}/{rel}")
    for name, konsole in NUR_KONSOLE.items():
        ablegen(HIER / konsole, f"{name}/stdout.txt")
    for w in WERKZEUGE:
        ablegen(HIER / w, f"werkzeuge/{w}")
    for f in sorted((HIER / "regression").glob("*.txt")):
        ablegen(f, f"regression/{f.name}")
    # Restprüfung: keine persönlichen Spuren
    # Suchmuster zur Laufzeit: Benutzername, Teile des Projektpfads, Sitzungsordner des Arbeitsordners, E-Mail-Adressen
    muster = [os.environ.get("USERNAME", "§§"), PROJEKT.parts[3] if len(PROJEKT.parts) > 3 else "§§",
              HIER.parent.parent.name, HIER.parent.parent.parent.name, "@"]
    funde = []
    for rel, *_ in eintraege:
        b = (ZIEL / rel).read_bytes()
        if rel.endswith(".gz"):
            b = gzip.decompress(b)
        if rel.endswith(".png"):
            continue
        t = b.decode("utf-8", errors="replace")
        for m in muster:
            if m and m.lower() in t.lower():
                if m == "@" and not re.search(r"[\w.-]+@[\w-]+\.[a-z]{2,}", t):
                    continue
                funde.append((rel, m))
    print(json.dumps({"dateien": len(eintraege), "ausgeschlossen": ausgeschlossen, "funde": funde,
                      "platzhalter": sum("Platzhalter" in e[6] for e in eintraege),
                      "gzip": [e[0] for e in eintraege if "gzip" in e[6]],
                      "groesse": sum(e[2] for e in eintraege)}, ensure_ascii=False, indent=1))
    (HIER / "archiv_eintraege.json").write_text(json.dumps(eintraege, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
