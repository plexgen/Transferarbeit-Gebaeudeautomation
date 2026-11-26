"""
Schnittstelle für Funktionsbausteine der Bridge (AP7.2b; Detailkonzept AP7.0c, Kapitel 4.3, P4).

Ein Funktionsbaustein ergänzt zustandsbehaftete oder zeitabhängige Funktionen, ohne die Mapping-Engine
umzubauen. Er arbeitet ausschliesslich über die Engine:

    bei_mqtt(rel, text, zeit)  Nachricht auf …/set eines Topics, das der Baustein übernimmt
                               → darf KnxBefehl, MqttStatus und Meldung liefern
    bei_knx(ga, wert, zeit)    Telegramm auf einer beobachteten GA (wert bereits nach DPT dekodiert)
                               → nur MqttStatus und Meldung; ein KnxBefehl wird verworfen (S3)
    tick(zeit)                 periodischer Aufruf mit übergebener Zeit
                               → darf MqttStatus und Meldung liefern; KnxBefehl nur, wenn der Baustein keine
                                 GA beobachtet (zeitbasierter Baustein, Kapitel 4.3). Ein Baustein mit
                                 beobachteten GA darf in tick keinen KnxBefehl liefern; die Engine verwirft ihn
                                 und meldet einen S3-Fehler (Option B, Entscheid vom 25.11.2026: kein indirekter
                                 Pfad KNX → gespeicherter Zustand → tick → KNX)

Ein Baustein baut keine Verbindungen auf, sendet nichts selbst, greift nicht auf Dateien, Uhr, Threads,
Timer oder Oberfläche zu. Die Engine prüft jede Ausgabe, fängt Fehler ab und schützt die Aufrufe eines
Bausteins mit einer eigenen Sperre.

Erzeugung über eine Fabrik mit der Signatur (konfiguration) -> Funktionsbaustein (O-7.2-5); bei jedem
Aufbau einer Engine-Tabelle entstehen neue Instanzen. Die Aktivierung über die Mapping-Datei ist noch nicht
entschieden (O-5); das Verzeichnis BAUSTEINE ist in AP7 leer, ein produktiver Baustein existiert nicht (F4).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable, Protocol

if TYPE_CHECKING:                      # nur für Typangaben; kein Laufzeitimport (keine Zirkularität)
    from common.mapping import MappingKonfiguration

    from .engine import Ergebnis


class Funktionsbaustein(Protocol):
    name: str                          # eindeutig in der aktiven Konfiguration
    topics: frozenset[str]             # relative Topics, deren …/set der Baustein übernimmt
    beobachtete_ga: frozenset[str]     # GA, deren Telegramme der Baustein zusätzlich erhält

    def bei_mqtt(self, rel: str, text: str, zeit: float) -> Ergebnis: ...

    def bei_knx(self, ga: str, wert: object, zeit: float) -> Ergebnis: ...

    def tick(self, zeit: float) -> Ergebnis: ...


Fabrik = Callable[["MappingKonfiguration"], Funktionsbaustein]

# Verzeichnis der verfügbaren Bausteine (Name → Fabrik). In AP7 leer (F4); Aktivierung nach O-5.
BAUSTEINE: dict[str, Fabrik] = {}

METHODEN = ("bei_mqtt", "bei_knx", "tick")


def formfehler(baustein) -> list[str]:
    """Prüft, ob ein Objekt die Schnittstelle erfüllt; gibt verständliche Meldungen zurück (leer = in Ordnung)."""
    if baustein is None:
        return ["Fabrik hat keinen Baustein geliefert."]
    name = getattr(baustein, "name", None)
    wo = f"Baustein «{name}»" if isinstance(name, str) and name.strip() else "Baustein ohne gültigen Namen"
    fehler = []
    if not isinstance(name, str) or not name.strip():
        fehler.append(f"{wo}: «name» muss ein nicht leerer Text sein.")
    for feld in ("topics", "beobachtete_ga"):
        wert = getattr(baustein, feld, None)
        if not isinstance(wert, (set, frozenset)) or not all(isinstance(w, str) for w in wert):
            fehler.append(f"{wo}: «{feld}» muss eine Menge von Texten sein.")
    for methode in METHODEN:
        if not callable(getattr(baustein, methode, None)):
            fehler.append(f"{wo}: Methode «{methode}» fehlt.")
    return fehler
