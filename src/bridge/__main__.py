"""
Programmeinstieg der Bridge, Etappe AP7.4e-4c (Detailkonzept AP7.0c, Kapitel 8.2; E-7.4-1a, E-7.4-2a, E-7.4-11a;
Leseanalyse AP7.4e-4, Entscheide D3–D7).

    python -m bridge --team N [--konfig ORDNER]          (mit «src» im Suchpfad)
    python -m bridge --einrichten --team N --broker ADRESSE[:PORT] --knx ADRESSE[:PORT] [--konfig ORDNER]
                     [--ersetzen]                        (AP7.7, S1: bridge.json erzeugen, Bridge startet nicht)

--team    Pflicht, 1–10.
--konfig  anderes Stammverzeichnis; der Teamordner ist dann <ORDNER>/team<N> (Tests, zweite Instanz). Ohne Angabe
          %LOCALAPPDATA%\\Transferarbeit-GA\\bridge\\team<N> (einstellungen.bridge_ordner). Beide Pfade werden mit
          konfiguration.pruefe_lokaler_pfad geprüft (nicht OneDrive, keine Netzwerkfreigabe, E5).

Ablauf: Argumente → Teamordner → bridge.json (einstellungen.lade_einstellungen, eigenes Team) → Einzelinstanz
(AP7.7, S2: Sperre bridge.lock im Teamordner) → Konsole fürs Logging (die Logdatei bridge.log richtet die Bridge
selbst ein, D7) → Signale (SIGINT, unter Windows SIGBREAK) → Bridge.starten() → Hauptschleife (alle 0,5 s:
Ende-Ereignis gesetzt? KNX-Thread noch am Leben?) → Bridge.beenden() im Hauptthread → Sperre freigeben → Signale
und Logging wiederherstellen.

Einzelinstanz (AP7.7, S2; Variante A der Entscheidungsgrundlage vom 05.12.2026): Betriebssystem-Sperre
(common.einzelinstanz, msvcrt.locking) auf <Teamordner>/bridge.lock, gehalten bis zum Ende des Prozesses. Ein zweiter
Start im selben Teamordner – Konsole oder Oberfläche – endet mit Exit-Code 2, bevor die Bridge erzeugt wird, also
vor jeder MQTT- oder KNX-Verbindung. Andere Teamordner (anderes Team oder anderes --konfig) laufen parallel. Nach
einem harten Prozessende gibt Windows die Sperre frei; die liegen gebliebene Datei blockiert keinen Neustart.
Nicht abgedeckt: zwei PCs mit demselben Team (verschiedene Dateisysteme).

Exit-Codes:
    0  regulär beendet (Signal), Herunterfahren ohne Fehler; --einrichten: bridge.json geschrieben
    1  Laufzeit-, Start- oder Shutdown-Fehler; KNX-Thread unerwartet beendet
    2  ungültige Argumente, Pfade oder bridge.json (fehlt, ungültig, anderes Team); Bridge im selben Teamordner
       läuft bereits (S2); --einrichten: fehlende oder ungültige Angaben, bridge.json besteht ohne --ersetzen
    3  inkompatible xknx-Version (KnxVersionFehler aus der Prüfung im Lebenszyklus)
"""

import argparse
import logging
import signal
import sys
import threading
from pathlib import Path

from common import broker as broker_pruefung
from common import konfiguration as konf
from common import topics
from common.einzelinstanz import Einzelinstanz, InstanzBereitsAktiv

from . import einstellungen
from .aktive_konfig import ohne_pfad
from .knx_kanal import KnxVersionFehler
from .lebenszyklus import Bridge

log = logging.getLogger("bridge.main")

EXIT_OK, EXIT_FEHLER, EXIT_KONFIGURATION, EXIT_XKNX = 0, 1, 2, 3
INTERVALL_S = 0.5
SIGNALE = tuple(getattr(signal, n) for n in ("SIGINT", "SIGBREAK") if hasattr(signal, n))

SPERRDATEI = "bridge.lock"                          # AP7.7, S2: Einzelinstanz je Teamordner
STANDARD_MQTT_PORT = 1883                           # --einrichten: Port, wenn --broker keinen angibt
STANDARD_KNX_PORT = 3671                            # --einrichten: Port, wenn --knx keinen angibt
NUR_MIT_EINRICHTEN = ("broker", "knx", "ersetzen")


def _team(text):
    try:
        return topics.pruefe_team(int(text))
    except (ValueError, topics.TopicFehler) as e:
        raise argparse.ArgumentTypeError(f"Teamnummer 1–10 erwartet ({e})") from None


def parser(mit_einrichten=True):
    """Argumente der Bridge. mit_einrichten=False für die Oberfläche (dort gibt es --einrichten nicht)."""
    p = argparse.ArgumentParser(prog="python -m bridge", description="Generische KNX-MQTT-Bridge eines Teams.")
    p.add_argument("--team", type=_team, required=True, help="Teamnummer 1–10")
    p.add_argument("--konfig", help="anderes Stammverzeichnis; Teamordner <ORDNER>/team<N>")
    if mit_einrichten:
        p.add_argument("--einrichten", action="store_true",
                       help="bridge.json für das Team erzeugen und beenden (die Bridge startet nicht)")
        p.add_argument("--broker", metavar="ADRESSE[:PORT]",
                       help=f"nur mit --einrichten: MQTT-Broker, IPv4-Adresse oder DNS-Name (Port {STANDARD_MQTT_PORT})")
        p.add_argument("--knx", metavar="ADRESSE[:PORT]",
                       help=f"nur mit --einrichten: KNX/IP-Gateway, z. B. KNX Virtual (Port {STANDARD_KNX_PORT})")
        p.add_argument("--ersetzen", action="store_true",
                       help="nur mit --einrichten: eine bestehende bridge.json überschreiben")
    return p


def instanz_sperren(team, ordner):
    """
    Einzelinstanz je Teamordner erwerben (AP7.7, S2). Gibt die gehaltene Sperre zurück; der Aufrufer gibt sie mit
    freigeben() frei. Läuft im selben Teamordner schon eine Bridge: InstanzBereitsAktiv mit Meldung ohne Pfad.
    Kann die Sperrdatei nicht geöffnet werden: KonfigurationsFehler (Meldung ohne vollständigen Pfad).
    """
    pfad = Path(ordner) / SPERRDATEI
    try:
        return Einzelinstanz(pfad).erwerben()
    except InstanzBereitsAktiv:
        raise InstanzBereitsAktiv(f"Die Bridge für Team {team} läuft bereits (Teamordner «{Path(ordner).name}»); "
                                  "ein zweiter Start ist nicht möglich.") from None
    except (OSError, konf.KonfigurationsFehler) as e:
        raise konf.KonfigurationsFehler("Einzelinstanz-Sperre im Teamordner nicht möglich: "
                                        f"{ohne_pfad(e, pfad, ordner)}") from None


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
        if args.einrichten:
            return _einrichten(args)
        ohne = [f"--{n}" for n in NUR_MIT_EINRICHTEN if getattr(args, n)]
        if ohne:
            log.error("%s nur zusammen mit --einrichten.", ", ".join(ohne))
            return EXIT_KONFIGURATION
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
    try:
        sperre = instanz_sperren(args.team, ordner)           # S2: vor jeder MQTT- oder KNX-Verbindung
    except (InstanzBereitsAktiv, konf.KonfigurationsFehler) as e:
        log.error("%s", e)
        return EXIT_KONFIGURATION
    try:
        return _betreiben(args, geladen, ordner, bridge_klasse, bridge_optionen, intervall)
    finally:
        sperre.freigeben()


def _betreiben(args, geladen, ordner, bridge_klasse, bridge_optionen, intervall):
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


# ------------------------------------------------------------------
# --einrichten (AP7.7, S1; Variante B der Entscheidungsgrundlage vom 05.12.2026)
# ------------------------------------------------------------------

def adresse_und_port(text, was, standard_port):
    """
    «ADRESSE[:PORT]» zerlegen und prüfen. Adresse: IPv4 oder DNS-Name nach common.broker (ohne Namensauflösung,
    IPv6 abgelehnt, E36). Gibt ((adresse, port), None) oder (None, Fehlermeldung) zurück.
    """
    if text is None or not text.strip():
        return None, f"{was} fehlt"
    adresse, port = text, standard_port
    if text.count(":") == 1 and "://" not in text:  # IPv6 und «mqtt://…» → Meldung von host_fehler
        adresse, port_text = text.split(":")
        if not port_text.isascii() or not port_text.isdigit() or not 1 <= int(port_text) <= 65535:
            return None, f"{was}: Port muss eine ganze Zahl zwischen 1 und 65535 sein («{port_text}»)"
        port = int(port_text)
    fehler = broker_pruefung.host_fehler(adresse)
    if fehler:
        return None, f"{was}: {fehler.replace('Broker-Adresse', 'Adresse').rstrip('.')}"
    return (adresse, port), None


def bridge_json_daten(team, broker, knx):
    """
    Inhalt der neuen bridge.json aus den Argumenten. Löst KonfigurationsFehler mit allen Fehlern aus. Geprüft wird
    zusätzlich mit dem bestehenden Lader (pruefe_bridge_konfiguration), damit die Datei ohne Nacharbeit startet.
    """
    mqtt, fehler_mqtt = adresse_und_port(broker, "--broker (MQTT-Broker)", STANDARD_MQTT_PORT)
    knx_gw, fehler_knx = adresse_und_port(knx, "--knx (KNX/IP-Gateway)", STANDARD_KNX_PORT)
    fehler = [f for f in (fehler_mqtt, fehler_knx) if f]
    if fehler:
        raise konf.KonfigurationsFehler("Angaben für bridge.json ungültig: " + "; ".join(fehler) + ".")
    daten = {"team": team, "broker": mqtt[0], "port": mqtt[1], "knx_host": knx_gw[0], "knx_port": knx_gw[1],
             "basis": topics.BASIS_STANDARD, "startabfrage": False}
    konf.pruefe_bridge_konfiguration(daten)
    return daten


def _einrichten(args):
    """bridge.json erzeugen: prüfen → Teamordner → Einzelinstanz → atomar ohne Überschreiben → erneut laden."""
    try:
        daten = bridge_json_daten(args.team, args.broker, args.knx)
    except konf.KonfigurationsFehler as e:
        log.error("%s Keine Datei geschrieben.", e)
        return EXIT_KONFIGURATION
    ordner = None
    try:
        if args.konfig is None:
            ordner = einstellungen.bridge_ordner(args.team, anlegen=True)
        else:
            ordner = teamordner(args.team, args.konfig)
            ordner.mkdir(parents=True, exist_ok=True)
        sperre = instanz_sperren(args.team, ordner)          # keine Änderung unter einer laufenden Bridge
    except InstanzBereitsAktiv as e:
        log.error("%s bridge.json wird nicht verändert.", e)
        return EXIT_KONFIGURATION
    except (OSError, konf.KonfigurationsFehler) as e:
        log.error("Teamordner nicht verwendbar: %s Keine Datei geschrieben.", ohne_pfad(e, ordner))
        return EXIT_KONFIGURATION
    pfad = einstellungen.pfad_bridge_json(args.team, ordner)
    try:
        konf.speichere_json_atomar(pfad, daten, ueberschreiben=args.ersetzen)
        einstellungen.lade_einstellungen(pfad, erwartetes_team=args.team)
    except konf.DateiBestehtBereits:
        log.error("bridge.json für Team %s besteht bereits und bleibt unverändert; zum Überschreiben --ersetzen "
                  "angeben.", args.team)
        return EXIT_KONFIGURATION
    except konf.KonfigurationsFehler as e:
        log.error("bridge.json konnte nicht geschrieben werden: %s", ohne_pfad(e, pfad))
        return EXIT_KONFIGURATION
    finally:
        sperre.freigeben()
    start = f"python -m bridge --team {args.team}" + (" --konfig …" if args.konfig is not None else "")
    log.info("bridge.json für Team %s geschrieben (Teamordner «%s»): Broker %s:%s, KNX %s:%s, Topic-Basis %s. "
             "Start mit: %s", args.team, ordner.name, daten["broker"], daten["port"], daten["knx_host"],
             daten["knx_port"], daten["basis"], start)
    return EXIT_OK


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
