"""
Generische KNX-MQTT-Bridge (AP7, E20): Kern, der jede gültige Mapping-Konfiguration ausführt.

Module (Detailkonzept AP7.0c, Kapitel 4.1; umgesetzt in AP7.2–AP7.4, ohne Oberfläche):
    einstellungen   bridge.json laden und prüfen, teamgetrennter Ordner (AP7.3)
    aktive_konfig   aktive Mapping-Konfiguration nach E15: prüfen, atomar speichern, aktivieren, beim Start
                    laden (AP7.3)
    bausteine       Schnittstelle für Funktionsbausteine (E34, AP7.2)
    engine          generische Mapping-Engine ohne Ein-/Ausgabe (AP7.2)
    sendewerk       Warteschlange, Gültigkeit, Telegrammrate und Abhängigkeitsregel für KNX-Befehle (AP7.4b)
    knx_kanal       KNX-Thread mit eigener asyncio-Schleife (xknx), Empfang und Senden nach E35 (AP7.4c)
    mqtt_kanal      MQTT-Verbindung, Abos, Statusmeldungen, Übergabe in die KNX-Schleife (AP7.4c)
    diagnose        Protokoll, Telegrammmonitor, Zusammenfassung und thread-sicheres Statusabbild (AP7.4e-1)
    vermittler      Datenflüsse zwischen Kanälen, Engine, Sendewerk und Diagnose; Konfigurationswechsel,
                    Tick (AP7.4e-2/3)
    lebenszyklus    Aufbau, Start, Wartungszyklus und kontrolliertes Herunterfahren (AP7.4e-4b)
    __main__        CLI und Programmeinstieg: python -m bridge --team N, Signale, Exit-Codes (AP7.4e-4c)

Geprüft nur offline mit lokalen Fakes; eine reale MQTT- und KNX-Integration ist noch nicht nachgewiesen.

Im Bridge-Kern sind keine festen Gruppenadressen, MQTT-Topics oder Testzuordnungen hinterlegt (Kapitel 0).
Import mit `src` im Suchpfad, z. B. `from bridge import engine`.
"""
