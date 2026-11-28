"""
Programmeinstieg der Bridge, Etappe AP7.4e-4c (Detailkonzept AP7.0c, Kapitel 8.2; E-7.4-1a, E-7.4-2a, E-7.4-11a;
Leseanalyse AP7.4e-4, Entscheide D3–D7).

    python -m bridge --team N [--konfig ORDNER]          (mit «src» im Suchpfad)

--team    Pflicht, 1–10.
--konfig  anderes Stammverzeichnis; der Teamordner ist dann <ORDNER>/team<N> (Tests, zweite Instanz). Ohne Angabe
          %LOCALAPPDATA%\\Transferarbeit-GA\\bridge\\team<N> (einstellungen.bridge_ordner). Beide Pfade werden mit
          konfiguration.pruefe_lokaler_pfad geprüft (nicht OneDrive, keine Netzwerkfreigabe, E5).

Ablauf: Argumente → Teamordner → bridge.json (einstellungen.lade_einstellungen, eigenes Team) → Konsole fürs
Logging (die Logdatei bridge.log richtet die Bridge selbst ein, D7) → Signale (SIGINT, unter Windows SIGBREAK)
→ Bridge.starten() → Hauptschleife (alle 0,5 s: Ende-Ereignis gesetzt? KNX-Thread noch am Leben?) →
Bridge.beenden() im Hauptthread → Signale und Logging wiederherstellen.

Exit-Codes:
    0  regulär beendet (Signal), Herunterfahren ohne Fehler
    1  Laufzeit-, Start- oder Shutdown-Fehler; KNX-Thread unerwartet beendet
    2  ungültige Argumente, Pfade oder bridge.json (fehlt, ungültig, anderes Team)
    3  inkompatible xknx-Version (KnxVersionFehler aus der Prüfung im Lebenszyklus)
"""

import argparse
import logging
import signal
import sys
import threading
from pathlib import Path

from common import konfiguration as konf
from common import topics

from . import einstellungen
from .aktive_konfig import ohne_pfad
from .knx_kanal import KnxVersionFehler
from .lebenszyklus import Bridge

log = logging.getLogger("bridge.main")

EXIT_OK, EXIT_FEHLER, EXIT_KONFIGURATION, EXIT_XKNX = 0, 1, 2, 3
INTERVALL_S = 0.5
SIGNALE = tuple(getattr(signal, n) for n in ("SIGINT", "SIGBREAK") if hasattr(signal, n))


def _team(text):
    try:
        return topics.pruefe_team(int(text))
    except (ValueError, topics.TopicFehler) as e:
        raise argparse.ArgumentTypeError(f"Teamnummer 1–10 erwartet ({e})") from None


def parser():
    p = argparse.ArgumentParser(prog="python -m bridge", description="Generische KNX-MQTT-Bridge eines Teams.")
    p.add_argument("--team", type=_team, required=True, help="Teamnummer 1–10")
    p.add_argument("--konfig", help="anderes Stammverzeichnis; Teamordner <ORDNER>/team<N>")
    return p


def teamordner(team, konfig=None):
    """Teamordner bestimmen und prüfen (KonfigurationsFehler, Meldung ohne vollständigen Pfad)."""
    if konfig is None:
        return einstellungen.bridge_ordner(team, anlegen=False)
    ordner = Path(konfig) / topics.team_segment(team)
    try:
        return konf.pruefe_lokaler_pfad(ordner)
    except konf.KonfigurationsFehler as e:
        raise konf.KonfigurationsFehler(ohne_pfad(e, ordner, konfig)) from None


def main(argv=None, *, bridge_klasse=Bridge, bridge_optionen=None, intervall=INTERVALL_S, konsole=None):
    """Programmeinstieg; gibt den Exit-Code zurück. bridge_klasse/bridge_optionen/konsole nur für Tests."""
    try:
        args = parser().parse_args(argv)
    except SystemExit as e:                                # argparse: 2 bei Fehlern, 0 bei --help
        return e.code if isinstance(e.code, int) else EXIT_KONFIGURATION
    konsole_handler, stufe_vorher = _konsole_einrichten(konsole)
    try:
        return _ausfuehren(args, bridge_klasse, bridge_optionen or {}, intervall)
    finally:
        _konsole_abschliessen(konsole_handler, stufe_vorher)


def _ausfuehren(args, bridge_klasse, bridge_optionen, intervall):
    try:
        ordner = teamordner(args.team, args.konfig)
        geladen = einstellungen.lade_einstellungen(einstellungen.pfad_bridge_json(args.team, ordner),
                                                   erwartetes_team=args.team)
    except konf.KonfigurationsFehler as e:
        log.error("Konfiguration ungültig: %s", e)
        return EXIT_KONFIGURATION
    ende = threading.Event()
    signale_vorher = _signale_setzen(ende)
    bridge = None
    try:
        bridge = bridge_klasse(geladen.konfiguration, ordner, hinweise=geladen.hinweise, **bridge_optionen)
        try:
            bridge.starten()                               # räumt bei einem Fehler selbst auf
        except KnxVersionFehler as e:
            log.error("%s", e)
            return EXIT_XKNX
        except Exception as e:                             # noqa: BLE001
            _fehlerkette("Start der Bridge fehlgeschlagen", e)
            return EXIT_FEHLER
        log.info("Bridge Team %s läuft; Ende mit Ctrl+C.", args.team)
        unerwartet = False
        while not ende.wait(intervall):
            if not bridge.laeuft:                          # KNX-Thread unerwartet beendet
                unerwartet = True
                log.error("Der KNX-Kanal wurde unerwartet beendet; die Bridge wird heruntergefahren.")
                break
        ergebnis = bridge.beenden()
        for fehler in ergebnis.fehler:
            log.error("Herunterfahren: %s", fehler)
        return EXIT_OK if ergebnis.ok and not unerwartet else EXIT_FEHLER
    except KeyboardInterrupt:                              # nur, wenn kein Signal-Handler gesetzt werden konnte
        return _beenden_nach_fehler(bridge, ok_code=EXIT_OK)
    except Exception as e:                                 # noqa: BLE001
        _fehlerkette("Unerwarteter Fehler", e)
        _beenden_nach_fehler(bridge)
        return EXIT_FEHLER
    finally:
        _signale_wiederherstellen(signale_vorher)


def _beenden_nach_fehler(bridge, ok_code=EXIT_FEHLER):
    if bridge is None:
        return ok_code
    try:
        ergebnis = bridge.beenden()                        # idempotent: liefert ein bereits erzeugtes Ergebnis
    except Exception as e:                                 # noqa: BLE001
        _fehlerkette("Herunterfahren fehlgeschlagen", e)
        return EXIT_FEHLER
    return ok_code if ergebnis.ok else EXIT_FEHLER


def _fehlerkette(titel, fehler):
    """Fehler samt Ursachen protokollieren; ein Aufräumfehler verdeckt den ursprünglichen Fehler nicht."""
    log.error("%s: %s: %s", titel, type(fehler).__name__, fehler)
    gesehen, ursache = {id(fehler)}, fehler.__cause__ or fehler.__context__
    while ursache is not None and id(ursache) not in gesehen:
        gesehen.add(id(ursache))
        log.error("  Ursache bzw. vorangehender Fehler: %s: %s", type(ursache).__name__, ursache)
        ursache = ursache.__cause__ or ursache.__context__


# ------------------------------------------------------------------
# Signale und Konsole
# ------------------------------------------------------------------

def _signale_setzen(ende):
    """Signal-Handler setzen nur das Ende-Ereignis; Rückgabe der vorherigen Handler (oder None ausserhalb des Hauptthreads)."""
    if threading.current_thread() is not threading.main_thread():
        return None

    def handler(signum, frame):
        ende.set()
    vorher = {}
    for s in SIGNALE:
        vorher[s] = signal.getsignal(s)
        signal.signal(s, handler)
    return vorher


def _signale_wiederherstellen(vorher):
    if not vorher:
        return
    for s, h in vorher.items():
        signal.signal(s, h)


def _konsole_einrichten(strom):
    handler = logging.StreamHandler(strom if strom is not None else sys.stderr)
    handler.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
    logger = logging.getLogger("bridge")
    stufe_vorher = logger.level
    if logger.getEffectiveLevel() > logging.INFO:
        logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    return handler, stufe_vorher


def _konsole_abschliessen(handler, stufe_vorher):
    logger = logging.getLogger("bridge")
    logger.removeHandler(handler)
    logger.setLevel(stufe_vorher)
    handler.flush()


if __name__ == "__main__":
    sys.exit(main())
