"""
Mapping-Editor der Teams (AP13, E37): eigenständiges Programm, mit dem ein Team seine Mapping-Datei
(Austauschformat 1) ohne Handbearbeitung von JSON und ohne Lehrperson anlegt, ändert, prüft und speichert.

    python -m editor --team N [--konfig ORDNER]          (mit «src» im Suchpfad)

Die Bridge übernimmt die gespeicherte Datei unverändert mit «Mapping-Datei übernehmen …». Der Editor schreibt
weder die Datenbank der Lehrperson noch die aktive Konfiguration der Bridge.
"""
