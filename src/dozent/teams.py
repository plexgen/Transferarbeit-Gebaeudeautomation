"""
Team- und Brokerverwaltung der Dozenten-Anwendung (AP5.2; Modul «teams» der Gesamtarchitektur).

- Teams 1–10 aus SQLite: Name (höchstens 40 Zeichen), aktiv, Zufallsstartwert, Startwerte (E19).
- Ein gemeinsamer Broker: Host (IPv4 oder DNS), Port und Topic-Basis (höchstens 12 Zeichen bis S5).
- Simulator-Konfiguration entsteht ausschliesslich hier aus der Datenbank: Die Oberfläche übergibt nur die
  Teamnummer. Team-Topics werden immer aus Topic-Basis und Teamnummer abgeleitet (common.topics); es gibt
  keine frei konfigurierbaren Team-Topics.
- Ohne gültigen Broker oder für ein inaktives Team wird keine Simulator-Konfiguration erzeugt.
- Protokoll (S6): Konfigurationsänderungen mit Feldnamen und Teamnummer; nie Teamnamen.
"""

import logging

from common import broker as broker_modul
from common import topics
from common.datenbank import MAX_TEAMNAME
from simulator import hallenbad

from .mappings import EingabeFehler
from .prozesse import SimulatorKonfig

log = logging.getLogger(__name__)

MAX_SEED = 2 ** 31 - 1
TEAM_FELDER = ("name", "aktiv", "seed", "startwerte")


class StartNichtMoeglich(ValueError):
    """Der Simulator darf (noch) nicht gestartet werden – verständliche Meldung für die Oberfläche."""


def _team(nummer):
    if isinstance(nummer, bool) or not isinstance(nummer, int):
        raise EingabeFehler("Teamnummer muss eine ganze Zahl sein.")
    try:
        return topics.pruefe_team(nummer)
    except topics.TopicFehler as e:
        raise EingabeFehler(str(e)) from None


class TeamVerwaltung:
    def __init__(self, db):
        self.db = db

    # --- Broker ---

    def broker(self):
        """{"gespeichert": dict|None, "gueltig": bool, "fehler": [..]} – gespeicherte Werte werden erneut geprüft."""
        gespeichert = self.db.broker_laden()
        if gespeichert is None:
            return {"gespeichert": None, "gueltig": False,
                    "fehler": ["Noch kein MQTT-Broker konfiguriert. Simulatoren können erst danach gestartet werden."]}
        try:
            broker_modul.pruefe_broker(gespeichert["host"], gespeichert["port"], gespeichert["basis"])
        except broker_modul.BrokerFehler as e:
            return {"gespeichert": gespeichert, "gueltig": False, "fehler": e.fehler}
        return {"gespeichert": gespeichert, "gueltig": True, "fehler": []}

    def gueltiger_broker(self):
        """BrokerKonfiguration oder StartNichtMoeglich."""
        b = self.broker()
        if not b["gueltig"]:
            raise StartNichtMoeglich("Simulatorstart nicht möglich: " + " ".join(b["fehler"]))
        g = b["gespeichert"]
        return broker_modul.BrokerKonfiguration(g["host"], g["port"], g["basis"])

    def broker_speichern(self, host, port, basis):
        try:
            alt, neu = self.db.broker_speichern(host, port, basis)
        except broker_modul.BrokerFehler as e:
            raise EingabeFehler(e.fehler[0] if len(e.fehler) == 1 else f"{len(e.fehler)} Fehler gefunden.",
                                {"fehlerliste": e.fehler}) from None
        if alt is None:
            log.info("Broker-Konfiguration erstmals gespeichert: %s:%s, Topic-Basis %s.",
                     neu["host"], neu["port"], neu["basis"])
        elif alt != neu:
            aenderungen = ", ".join(f"{k}: {alt[k]} → {neu[k]}" for k in ("host", "port", "basis") if alt[k] != neu[k])
            log.info("Broker-Konfiguration geändert (%s); wirksam beim nächsten Simulatorstart.", aenderungen)
        return neu

    # --- Teams ---

    def teams(self):
        return self.db.teams_details()

    def team_speichern(self, nummer, name, aktiv, seed, startwerte):
        nummer = _team(nummer)
        if not isinstance(name, str) or not name.strip():
            raise EingabeFehler("Teamname fehlt.")
        name = name.strip()
        if len(name) > MAX_TEAMNAME:
            raise EingabeFehler(f"Der Teamname darf höchstens {MAX_TEAMNAME} Zeichen lang sein.")
        if not isinstance(aktiv, bool):
            raise EingabeFehler("«aktiv» muss true oder false sein.")
        if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= MAX_SEED):
            raise EingabeFehler(f"Der Zufallsstartwert muss leer oder eine ganze Zahl von 0 bis {MAX_SEED} sein.")
        try:
            startwerte = hallenbad.pruefe_startwerte(startwerte) or None
        except hallenbad.KonfigFehler as e:
            raise EingabeFehler(str(e)) from None
        alt, neu = self.db.team_speichern(nummer, name, aktiv, seed, startwerte)
        geaendert = [f for f in TEAM_FELDER if alt[f] != neu[f]]
        if geaendert:                                    # nur Feldnamen – nie den Teamnamen (Datenschutz, S6)
            log.info("Team %s: Konfiguration geändert (%s); wirksam beim nächsten Simulatorstart.",
                     nummer, ", ".join(geaendert))
        return self.db.team_details(nummer)

    # --- Simulator-Konfiguration (nur serverseitig) ---

    def simulator_konfig(self, nummer):
        """SimulatorKonfig für ein aktives Team mit dem gemeinsamen Broker – oder StartNichtMoeglich."""
        nummer = _team(nummer)
        team = self.db.team_details(nummer)
        if not team["aktiv"]:
            raise StartNichtMoeglich(f"Team {nummer} ist inaktiv – der Simulator wird nicht gestartet.")
        b = self.gueltiger_broker()
        try:
            return SimulatorKonfig.aus({"team": nummer, "broker": b.host, "port": b.port, "basis": b.basis,
                                        "seed": team["seed"], "startwerte": team["startwerte"]})
        except ValueError as e:                   # z. B. ausserhalb der Oberfläche veränderte Startwerte
            raise StartNichtMoeglich(f"Gespeicherte Konfiguration von Team {nummer} ist ungültig: {e}") from None

    @staticmethod
    def abweichungen(team, broker_gespeichert, laufende_konfig):
        """
        Felder, in denen die Konfiguration eines laufenden Simulators vom gespeicherten Stand abweicht
        (team: Eintrag aus teams(); broker_gespeichert: broker()["gespeichert"]). Ohne Datenbankzugriff.
        """
        if laufende_konfig is None:
            return []
        b = broker_gespeichert or {}
        soll = {"broker": b.get("host"), "port": b.get("port"), "basis": b.get("basis"), "seed": team["seed"],
                "startwerte": team["startwerte"] or None}
        ist = {"broker": laufende_konfig.broker, "port": laufende_konfig.port, "basis": laufende_konfig.basis,
               "seed": laufende_konfig.seed, "startwerte": laufende_konfig.startwerte or None}
        return [f for f in soll if soll[f] != ist[f]]

    @staticmethod
    def team_topics(nummer, basis):
        """Abgeleitete Topics eines Teams (nur Anzeige und Tests): Präfix, Simulator, Online-Status."""
        return {"praefix": topics.team_praefix(nummer, basis),
                "simulator": topics.simulator_praefix(nummer, basis),
                "online_simulator": topics.online_topic(nummer, "simulator", basis)}
