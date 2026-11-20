"""
Gemeinsame Grundlagenmodule (AP3) für Dozenten-Anwendung, Hallenbad-Simulator und
KNX-MQTT-Bridge.

Module:
    ergebnis       einheitliches Rückgabeformat {ok, daten | fehler} (E11)
    topics         MQTT-Topic-Aufbau, Teamnummern, Client-IDs, Topic-Prüfung (E2, E7, E7.1)
    mqtt_hilfe     Verbinden, Publizieren, Abonnieren, sauberes Trennen (Paho)
    dpt            Konvertierung der sechs unterstützten DPT und Wertübersetzung (E13)
    mapping        Mapping-Datenmodell und Validierung
    konfiguration  JSON laden/speichern (atomar), neustartfeste Konfiguration (E15), lokale Pfade (E5)
    import_export  JSON-Import und -Export von Mapping-Konfigurationen (E4)
    datenbank      SQLite-Grundlagen der Dozenten-Anwendung (E3, E5, E8)

Import mit `src` im Suchpfad, z. B. `from common import topics`.
"""
