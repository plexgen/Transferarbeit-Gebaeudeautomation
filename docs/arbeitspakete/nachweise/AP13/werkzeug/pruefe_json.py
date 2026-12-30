"""AP13 – Inhalt einer Teamdatei prüfen wie die Bridge (Format 1, Team); gibt «OK name n» oder «FEHLER …» aus."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[3]) if len(sys.argv) > 3 else Path.cwd()))
try:
    from common import import_export as ie
    daten = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    k = ie.importiere(daten, erwartetes_team=int(sys.argv[2]))
    zeilen = json.dumps([z.als_dict() for z in k.zuordnungen], ensure_ascii=True, sort_keys=True)
    import hashlib
    print(f"OK name={k.name!r} zuordnungen={len(k.zuordnungen)} inhalt={hashlib.sha256(zeilen.encode()).hexdigest()[:16]}")
except Exception as e:   # noqa: BLE001
    print(f"FEHLER {type(e).__name__}: {e}")
