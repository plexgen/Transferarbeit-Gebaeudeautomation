"""
Generische KNX-MQTT-Bridge (AP7, E20): Kern, der jede gültige Mapping-Konfiguration ausführt.

Module (Umsetzungsentwurf gemäss Detailkonzept AP7.0c, Kapitel 4.1; umgesetzt sind nur die aufgeführten):
    engine     generische Mapping-Engine ohne Ein-/Ausgabe (AP7.2)

Im Bridge-Kern sind keine festen Gruppenadressen, MQTT-Topics oder Testzuordnungen hinterlegt (Kapitel 0).
Import mit `src` im Suchpfad, z. B. `from bridge import engine`.
"""
