# AP0.1 – Entwicklungsumgebung vorbereiten

| | |
|---|---|
| **Datum** | 20.11.2026 |
| **Status** | ausgeführt, Prüfung durch Projektverantwortlichen ausstehend |
| **Vorgänger** | AP0 (Projektstruktur, README, CLAUDE.md) – abgeschlossen |
| **Nachfolger** | AP1 – Machbarkeitstest pywebview, JS-Python-Kommunikation, SQLite, EXE |

## Ziel

- Git für die Versionsverwaltung einrichten und den AP0-Stand sichern.
- Virtuelle Python-Umgebung ausserhalb von OneDrive anlegen.
- Python-Version prüfen und festlegen.
- Abhängigkeiten als Entwurf festhalten (ohne Installation).

## Ausgangslage (Prüfung vor der Umsetzung)

| Komponente | Ergebnis |
|---|---|
| Git | 2.56.1.windows.1 installiert |
| Globale Git-Konfiguration | keine vorhanden (wurde nicht verändert) |
| Python 3.15.2 | installiert (Systemstandard) |
| Python 3.14.4 | installiert (über uv) |
| uv | 0.11.8 installiert (nicht verwendet) |

## Entscheide

| Thema | Entscheid | Begründung |
|---|---|---|
| Python-Version | 3.14.4 | Pakete mit nativen Teilen (pythonnet, PyInstaller) stehen für die neueste Version 3.15 oft verzögert zur Verfügung. Wird in AP1 verifiziert. |
| Ort der venv | `%USERPROFILE%\.venvs\transferarbeit-ga` | Ausserhalb des OneDrive-synchronisierten Projektordners |
| Git-Identität | lokal für dieses Repository: Jarno Linder, GitHub-noreply-Adresse | Keine globale Konfiguration verändern |
| Branch | `main` | |
| Zeilenenden | `.gitattributes`: `*.py`/`*.md` als LF, `original/**` ohne Normalisierung | Originaldateien haben CRLF und werden byte-genau gespeichert |
| GitHub-Remote | noch nicht verbunden | Wird gemeinsam eingerichtet (privates Repository `Transferarbeit-Gebaeudeautomation`) |

## Ausgeführte Schritte

1. SHA-256-Prüfsummen der Originaldateien vor Beginn festgehalten.
2. Zeilenenden der Originaldateien geprüft: alle mit CRLF.
3. `.gitignore` erstellt (Python-Cache, venv, Build/dist, Datenbanken `*.db`/`*.sqlite*`,
   `.env`/Zugangsdaten, Editor-/OS-Dateien).
4. `.gitattributes` erstellt, inkl. Ausnahme `original/** -text`.
5. Git initialisiert und lokale Identität gesetzt:
   ```powershell
   git init -b main
   git config user.name  "Jarno Linder"
   git config user.email "132748446+plexgen@users.noreply.github.com"
   ```
6. `git add .` und Kontrolle mit `git status`: 20 Dateien, keine Datenbanken,
   keine venv, keine Zugangsdaten.
7. Erster Commit `cb60e55` – «AP0: Projektstruktur, README und CLAUDE.md».
8. Virtuelle Umgebung erstellt (ohne Pakete):
   ```powershell
   New-Item -ItemType Directory -Force "$env:USERPROFILE\.venvs"
   py -V:Astral/CPython3.14.4 -m venv "$env:USERPROFILE\.venvs\transferarbeit-ga"
   ```
9. `requirements.txt` und `requirements-dev.txt` als Entwurf erstellt (nicht installiert).
10. Dieses Protokoll erstellt und README-Projektstand ergänzt.

## Prüfergebnisse

| Prüfung | Ergebnis |
|---|---|
| Originaldateien im Commit byte-genau (`git rev-parse HEAD:<datei>` = `git hash-object --no-filters <datei>`) | alle 4 identisch |
| SHA-256 der Originaldateien vor/nach AP0.1 | unverändert (siehe unten) |
| Git-Autor im Commit | Jarno Linder <132748446+plexgen@users.noreply.github.com> |
| venv-Python | 3.14.4, `sys.prefix != sys.base_prefix` (aktive venv) |
| Installierte Pakete in der venv | nur `pip 26.0.1` |
| Standardbibliothek in der venv | `sqlite3` 3.50.4, `tkinter` (Tk 8.6) verfügbar |
| Remote-Repository | keines verbunden |

### SHA-256 der Originaldateien

```
18bb2bd950ad770a91fbc0ea5d5258340ab11abdd0cf03ea99c1d99275fe04c6  Python_und_MQTT.py
3f322dd900a45cddb65c7187f594899e2529334cf2aefeb98df010905caa2d51  hallenbad_mit_filterfehler_Teams.py
18c6ce740e8bf240e0bf7a9ca43543b1676146b530f4e9c816058d7bbc944801  knx_mqtt_bridge_etsprojekt_licht_dimmer_jalousie_rollladen.py
902dbf52181dbc2f08114d5d5af010306d566b05ccae8d6bb70b3ab90c1c968a  sabotage_lernplattform_automatisiert_True_statt_true.py
```

## Entwurf Abhängigkeiten

| Paket | Zweck | Datei |
|---|---|---|
| `paho-mqtt>=2.0` | MQTT-Client | `requirements.txt` |
| `xknx==3.20.0` | KNX/IP | `requirements.txt` |
| `pywebview` (inkl. pythonnet unter Windows) | HTML/JS-Oberfläche | `requirements.txt` |
| `pytest` | Tests | `requirements-dev.txt` |
| `pyinstaller` | EXE-Paketierung | `requirements-dev.txt` |

`xknx` ist bereits auf 3.20.0 festgelegt. Die Versionen der übrigen Pakete werden
bei der Installation (frühestens AP1) geprüft und fixiert.

## Hinweise

- Das Git-Repository liegt im OneDrive-Ordner. Bei Git-Operationen möglichst nicht
  parallel auf einem zweiten Gerät arbeiten; das GitHub-Remote dient als zusätzliche Sicherung.
- Interpreter in VS Code: `%USERPROFILE%\.venvs\transferarbeit-ga\Scripts\python.exe`.

## Offen

- Commit der AP0.1-Änderungen (requirements-Entwürfe, dieses Protokoll, README) nach Prüfung.
- GitHub-Remote gemeinsam einrichten.
