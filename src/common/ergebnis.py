"""
Einheitliches Rückgabeformat für Python-Schnittstellen (E11).

    Erfolg:  {"ok": True,  "daten": <beliebig>}
    Fehler:  {"ok": False, "fehler": "<verständlicher Text>"}
"""


def ok(daten=None):
    """Erfolgreiches Ergebnis."""
    return {"ok": True, "daten": daten}


def fehler(text):
    """Fehlgeschlagenes Ergebnis mit verständlichem Text."""
    return {"ok": False, "fehler": str(text)}


def ist_ok(ergebnis):
    """True, wenn das Ergebnis erfolgreich ist."""
    return isinstance(ergebnis, dict) and ergebnis.get("ok") is True
