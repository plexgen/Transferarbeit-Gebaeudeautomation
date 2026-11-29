"""
Tkinter-Oberfläche der Bridge (AP7.5, E25). Start: python -m bridge.gui --team N [--konfig ORDNER].

Module (AP7.5b):
    status      reine Funktionen ohne Tkinter: Verbindungszustand MQTT/KNX aus dem Diagnose-Abbild ableiten,
                letzte Fehlermeldung je Quelle, Umrechnung der monotonen Diagnosezeit in Ortszeit
    fenster     Hauptfenster (nur Hauptthread): Statusanzeige, Takt über root.after, Start und kontrolliertes
                Herunterfahren der Bridge in Hilfsthreads
    __main__    Programmeinstieg; nutzt Argumente, Teamordner und Konfigurationsprüfung der Konsole

Die Oberfläche nutzt nur Bridge.starten()/beenden()/laeuft, die geladene Konfiguration und die lesenden
Schnittstellen des Vermittlers (abbild(), aktive_konfiguration()); sie greift nie auf Engine, Sendewerk oder
Kanäle zu und baut keine eigene Verbindung auf.
"""
