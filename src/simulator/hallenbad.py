"""
Hallenbad-Simulator – additive Erweiterung von original/hallenbad_mit_filterfehler_Teams.py (AP4)

Die Simulationslogik, die Messwerte, die Steuerung, der automatische Filterfehler und alle
Topic-Namen unterhalb von «hallenbad/» sind aus dem Original übernommen. Ein Test vergleicht
Simulationsschritt, Publizieren und Steuerung automatisch mit dem Original (tests/simulator/).

Neu (additiv):
- Konfiguration: Broker, Port, Basis-Topic, Team 1–10, Startwerte, Zufallsstartwert, Intervall
- MQTT über common.mqtt_hilfe: QoS 1, eindeutige Client-ID, Last Will «offline»,
  «online» beim Verbinden, erneutes Abonnieren nach Wiederverbindung, sauberes Trennen
- Kontrolliertes Beenden: «stop» über stdin oder Ende von stdin → «offline», Trennen, Exit-Code 0

Start (wie im Original, Team als erstes Argument):
    python src/simulator/hallenbad.py 3
    python src/simulator/hallenbad.py 3 --broker test.mosquitto.org --seed 42 --intervall 5 \
        --startwerte "{\\"temp_wasser\\": 27.5}"

Exit-Codes: 0 = kontrolliert beendet, 2 = ungültige Konfiguration oder keine Broker-Verbindung
"""

import argparse
import datetime
import json
import math
import random
import secrets
import sys
import threading
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from common import topics  # noqa: E402
from common.mqtt_hilfe import QOS_BEFEHL, MqttFehler, MqttVerbindung  # noqa: E402

BROKER_STANDARD = "test.mosquitto.org"   # wie Original
PORT_STANDARD = 1883                     # wie Original
INTERVALL_STANDARD = 5.0                 # wie Original: time.sleep(5)
INTERVALL_BEREICH = (0.05, 3600.0)
TRENNEN_TIMEOUT = 5

# Startwerte des Originals (Anlagenzustände)
STARTWERTE = {
    "temp_aussen": 15.0,
    "wind": 5.0,
    "temp_wasser": 28.0,
    "temp_luft": 30.0,
    "co2": 700,
    "feuchte": 55.0,
    "ph": 7.2,
    "chlor": 0.6,
    "betriebsstunden": 0,
}

# Individuelle Startwerte (Entscheid E19):
# - Bereiche nur dort, wo das Original den Wert in jedem Schritt begrenzt (max/min im Original).
# - temp_aussen, wind, betriebsstunden: keine fachlichen Grenzen (im Original nicht begrenzt).
# - Technisch für alle Werte: Zahl (kein bool), endlich als Gleitkommazahl (kein NaN/Inf, kein Überlauf).
# - Ganzzahlig wie im Original: co2, betriebsstunden.
STARTWERT_NAMEN = tuple(STARTWERTE)
STARTWERT_BEREICHE = {
    "temp_wasser": (22.0, 32.0),
    "temp_luft": (15.0, 35.0),
    "co2": (400, 2500),
    "feuchte": (20.0, 90.0),
    "ph": (6.5, 8.0),
    "chlor": (0.1, 2.0),
}
GANZZAHLIG = ("co2", "betriebsstunden")


class KonfigFehler(ValueError):
    """Ungültige Simulator-Konfiguration."""


def pruefe_startwerte(werte):
    """Dict mit individuellen Startwerten prüfen; gibt ein bereinigtes Dict zurück."""
    if werte is None:
        return {}
    if not isinstance(werte, dict):
        raise KonfigFehler("Startwerte müssen ein JSON-Objekt sein, z. B. {\"temp_wasser\": 27.5}.")
    geprueft, fehler = {}, []
    for name, wert in werte.items():
        if name not in STARTWERT_NAMEN:
            fehler.append(f"unbekannter Startwert «{name}» (erlaubt: {', '.join(STARTWERT_NAMEN)})")
            continue
        if isinstance(wert, bool) or not isinstance(wert, (int, float)):
            fehler.append(f"«{name}» muss eine Zahl sein")
            continue
        try:
            endlich = math.isfinite(float(wert))
        except OverflowError:           # Ganzzahl zu gross für eine Gleitkommazahl
            endlich = False
        if not endlich:
            fehler.append(f"«{name}» muss eine endliche Zahl sein (kein NaN, kein Inf, kein Überlauf)")
            continue
        if name in GANZZAHLIG and not float(wert).is_integer():
            fehler.append(f"«{name}» muss eine ganze Zahl sein")
            continue
        if name in STARTWERT_BEREICHE:
            unten, oben = STARTWERT_BEREICHE[name]
            if not unten <= wert <= oben:
                fehler.append(f"«{name}» = {wert} liegt ausserhalb von {unten}–{oben} (Begrenzung des Originals)")
                continue
        geprueft[name] = int(wert) if name in GANZZAHLIG else float(wert)
    if fehler:
        raise KonfigFehler("Ungültige Startwerte: " + "; ".join(fehler) + ".")
    return geprueft


# ------------------------------------------------------------------
# Simulation (Logik aus dem Original)
# ------------------------------------------------------------------

class HallenbadSimulation:
    """
    Zustand und Simulationslogik eines Hallenbads (ein Team).

    Gegenüber dem Original sind die globalen Variablen Attribute dieser Klasse, und statt des
    Moduls «random» wird eine eigene Zufallsquelle mit Startwert verwendet. Die Rechenschritte
    in schritt(), messwerte() und steuerung() entsprechen dem Original Zeile für Zeile.
    """

    def __init__(self, team_nr, startwerte=None, seed=None, jetzt=datetime.datetime.now):
        self.team_nr = topics.pruefe_team(team_nr)
        self.seed = seed
        self.random = random.Random(seed)
        self.jetzt = jetzt
        self._lock = threading.Lock()   # Steuerung (MQTT-Thread) und Simulationsschritt

        # -------------------
        # Anlagenzustände
        # -------------------
        self.temp_aussen = 15.0
        self.wind = 5.0
        self.regen = 0

        self.temp_wasser = 28.0
        self.temp_luft = 30.0

        self.co2 = 700
        self.feuchte = 55.0

        self.ph = 7.2
        self.chlor = 0.6

        self.pumpe = "EIN"
        self.filterstatus = "OK"
        self.steuerung_pumpe = "EIN"

        self.stoerung_aktiv = False
        self.betriebsstunden = 0

        self.strom = 220
        self.waerme = 450
        self.pv = 50

        self.ventilator = "AUS"
        self.heizung = "AUS"
        self.alarm = "OK"

        for name, wert in pruefe_startwerte(startwerte).items():
            setattr(self, name, wert)

    # --- Steuerung (Original: on_message) ---

    def steuerung(self, topic, payload):
        with self._lock:
            if topic.endswith("steuerung/ventilator"):
                self.ventilator = payload
                print(f"[Team {self.team_nr}] Ventilator:", self.ventilator, flush=True)

            if topic.endswith("steuerung/heizung"):
                self.heizung = payload
                print(f"[Team {self.team_nr}] Heizung:", self.heizung, flush=True)

            if topic.endswith("steuerung/pumpe"):
                self.steuerung_pumpe = payload
                print(f"[Team {self.team_nr}] Pumpe:", self.steuerung_pumpe, flush=True)

            if topic.endswith("steuerung/reset"):
                if payload == "RESET":
                    self.stoerung_aktiv = False
                    self.betriebsstunden = 0
                    print(f"--> [Team {self.team_nr}-INFO] Filter erfolgreich rückgespült!", flush=True)

    # --- Ein Simulationsschritt (Original: Rumpf der Schleife in simulate()) ---

    def schritt(self):
        with self._lock:
            self._schritt()

    def _schritt(self):
        random = self.random
        # Wetter
        self.temp_aussen += random.uniform(-0.5, 0.5)
        self.wind += random.uniform(-1, 1)
        self.wind = max(0, self.wind)
        self.regen = random.choice([0, 0, 0, 0, 0, 0, 0, 0, 1])

        # Lüftung
        if self.ventilator == "EIN":
            self.co2 -= random.randint(80, 120)
            if self.feuchte > 45.0: self.feuchte -= random.uniform(0.5, 1.2)
            else: self.feuchte += random.uniform(-0.2, 0.2)
            self.temp_luft += random.uniform(0.1, 0.25)
        else:
            self.co2 += random.randint(50, 100)
            if self.feuchte < 75.0: self.feuchte += random.uniform(0.3, 0.8)
            else: self.feuchte += random.uniform(-0.2, 0.2)
            if self.temp_luft > self.temp_aussen: self.temp_luft -= random.uniform(0.02, 0.05)
            else: self.temp_luft += random.uniform(0.01, 0.03)

        if self.temp_wasser > self.temp_luft: self.temp_luft += 0.02

        self.co2 = max(400, min(self.co2, 2500))
        self.feuchte = max(20, min(self.feuchte, 90))
        self.temp_luft = max(15, min(self.temp_luft, 35))

        # Wasser-Heizung
        if self.heizung == "EIN": self.temp_wasser += 0.15
        else: self.temp_wasser -= 0.05
        self.temp_wasser = max(22, min(self.temp_wasser, 32))

        # Filterverschleiss (automatischer Filterfehler)
        if not self.stoerung_aktiv and self.steuerung_pumpe == "EIN":
            self.betriebsstunden += random.randint(1, 5)
            if self.betriebsstunden > 50:
                if random.random() < 0.08:
                    self.stoerung_aktiv = True

        # Wasserwerte
        if self.stoerung_aktiv:
            self.pumpe = "AUS"
            self.filterstatus = "STÖRUNG"
            self.ph += random.uniform(0.005, 0.015)
            self.chlor -= random.uniform(0.02, 0.04)
        elif self.steuerung_pumpe == "EIN":
            self.pumpe = "EIN"
            self.filterstatus = "OK"
            if self.ph > 7.25: self.ph -= random.uniform(0.005, 0.015)
            elif self.ph < 7.15: self.ph += random.uniform(0.005, 0.015)
            else: self.ph += random.uniform(-0.005, 0.005)
            if self.chlor < 0.6: self.chlor += random.uniform(0.01, 0.03)
            else: self.chlor += random.uniform(-0.02, 0.02)
        else:
            self.pumpe = "AUS"
            self.filterstatus = "AUS"
            self.ph += random.uniform(0.002, 0.008)
            self.chlor -= random.uniform(0.01, 0.03)

        self.ph = max(6.5, min(self.ph, 8.0))
        self.chlor = max(0.1, min(self.chlor, 2.0))

        # Energie & PV
        self.strom = 220
        if self.ventilator == "EIN": self.strom += 40
        if self.heizung == "EIN": self.strom += 20
        if self.pumpe == "EIN": self.strom += 15
        self.waerme = 450
        if self.heizung == "EIN": self.waerme += 100

        jetzt = self.jetzt()
        stunde = jetzt.hour + jetzt.minute / 60.0
        if 6.0 <= stunde <= 18.0:
            faktor = math.sin((stunde - 6.0) / 12.0 * math.pi)
            self.pv = max(0, int(120 * faktor * (1 + random.uniform(-0.15, 0.05))))
        else:
            self.pv = 0

        # Alarme
        self.alarm = "OK"
        if self.co2 > 1000: self.alarm = f"CO2 zu hoch ({self.co2} ppm)"
        if self.ph < 6.8 or self.ph > 7.8: self.alarm = f"pH-Wert ausserhalb Toleranz ({round(self.ph,2)})"
        if self.pumpe == "AUS" and not self.stoerung_aktiv: self.alarm = "Hinweis: Pumpe manuell ausgeschaltet."
        if self.stoerung_aktiv: self.alarm = "ALARM: Umwälzung abgebrochen - Filterdruck-Überwachung ausgelöst!"

    # --- Zu publizierende Werte (Original: publish()) ---

    def messwerte(self):
        """Liste (Pfad unterhalb von hallenbad/, Wert) in der Reihenfolge des Originals."""
        with self._lock:
            werte = [
                ("alarm", self.alarm),
                ("wetter/temp", round(self.temp_aussen,1)),
                ("wetter/wind", round(self.wind,1)),
                ("wetter/regen", self.regen),
                ("schwimmhalle/temp_wasser", round(self.temp_wasser,1)),
                ("schwimmhalle/temp_luft", round(self.temp_luft,1)),
                ("schwimmhalle/co2", int(self.co2)),
                ("schwimmhalle/feuchte", round(self.feuchte,1)),
                ("wasser/ph", round(self.ph,2)),
                ("wasser/chlor", round(self.chlor,2)),
                ("wasser/pumpe", self.pumpe),
            ]

            life = max(0, min(100, int((1 - (self.betriebsstunden / 50.0)) * 100)))
            if self.filterstatus == "STÖRUNG": filter_msg = "STÖRUNG (0%)"
            elif self.filterstatus == "OK": filter_msg = f"OK ({life}%)"
            else: filter_msg = f"AUS ({life}%)"
            werte.append(("wasser/filter", filter_msg))

            werte += [
                ("energie/strom", self.strom),
                ("energie/waerme", self.waerme),
                ("energie/pv", self.pv),
                ("status/ventilator", self.ventilator),
                ("status/heizung", self.heizung),
            ]
        return werte


# ------------------------------------------------------------------
# Prozess: MQTT, Simulationsschleife, kontrolliertes Beenden
# ------------------------------------------------------------------

def stdin_leser(stopp, eingabe, grund):
    """Läuft in eigenem Thread: «stop» oder Ende von stdin setzt das Stopp-Ereignis."""
    try:
        for zeile in eingabe:
            if zeile.strip().lower() == "stop":
                grund["text"] = "stop über stdin"
                break
        else:
            grund["text"] = "Ende von stdin"
    except (OSError, ValueError) as e:
        grund["text"] = f"stdin nicht lesbar ({e})"
    stopp.set()


class SimulatorProzess:
    def __init__(self, team, broker=BROKER_STANDARD, port=PORT_STANDARD, basis=topics.BASIS_STANDARD,
                 startwerte=None, seed=None, intervall=INTERVALL_STANDARD, verbindung_klasse=MqttVerbindung,
                 client_klasse=None):
        self.team = topics.pruefe_team(team)
        self.basis = topics.pruefe_basis(basis)
        if not INTERVALL_BEREICH[0] <= intervall <= INTERVALL_BEREICH[1]:
            raise KonfigFehler(f"Intervall muss zwischen {INTERVALL_BEREICH[0]} und {INTERVALL_BEREICH[1]} s liegen.")
        self.intervall = float(intervall)
        self.seed = seed if seed is not None else secrets.randbits(32)
        self.simulation = HallenbadSimulation(self.team, startwerte, self.seed)
        self.praefix = topics.simulator_praefix(self.team, self.basis)
        self.stopp = threading.Event()
        self.grund = {"text": ""}
        kw = {"client_klasse": client_klasse} if client_klasse else {}
        self.mqtt = verbindung_klasse(
            topics.simulator_client_id(self.team, self.basis), broker, port,               # S5 (AP5.3)
            will_topic=topics.online_topic(self.team, "simulator", self.basis), **kw)
        self.schritte = 0

    def _steuerung(self, topic, payload):
        self.simulation.steuerung(topic, payload)

    def publizieren(self):
        for pfad, wert in self.simulation.messwerte():
            self.mqtt.publizieren(f"{self.praefix}/{pfad}", wert, qos=QOS_BEFEHL, retain=False)

    def ausfuehren(self, eingabe=None):
        """Verbindet, simuliert bis zum Stopp und trennt sauber. Gibt den Exit-Code zurück."""
        print("==================================================", flush=True)
        print(f" STARTING SIMULATOR FOR TEAM {self.team}", flush=True)
        print(f" MQTT PREFIX: {self.praefix}", flush=True)
        print(f" Broker: {self.mqtt.broker}:{self.mqtt.port} | Client-ID: {self.mqtt.client_id}", flush=True)
        print(f" Zufallsstartwert: {self.seed} | Intervall: {self.intervall:g} s", flush=True)
        print("==================================================", flush=True)
        try:
            self.mqtt.verbinden()
        except MqttFehler as e:
            print(f"[Team {self.team}] FEHLER: {e}", flush=True)
            return 2
        self.mqtt.abonnieren(f"{self.praefix}/steuerung/#", self._steuerung, qos=QOS_BEFEHL)

        if eingabe is not None:
            threading.Thread(target=stdin_leser, args=(self.stopp, eingabe, self.grund),
                             name="stdin-leser", daemon=True).start()
        try:
            while not self.stopp.is_set():
                self.simulation.schritt()
                self.publizieren()
                self.schritte += 1
                self.stopp.wait(self.intervall)
        except KeyboardInterrupt:
            self.grund["text"] = "Abbruch mit Ctrl+C"
        finally:
            print(f"[Team {self.team}] Beenden ({self.grund['text'] or 'Stopp'}) nach {self.schritte} Schritten "
                  f"– melde offline und trenne MQTT", flush=True)
            self.mqtt.trennen(timeout=TRENNEN_TIMEOUT)
        print(f"[Team {self.team}] Simulator beendet.", flush=True)
        return 0


# ------------------------------------------------------------------
# Start
# ------------------------------------------------------------------

def argumente(argv=None):
    p = argparse.ArgumentParser(description="Hallenbad-Simulator für ein Team (AP4)")
    p.add_argument("team", nargs="?", type=int, default=1, help="Teamnummer 1–10 (Standard 1, wie Original)")
    p.add_argument("--broker", default=BROKER_STANDARD)
    p.add_argument("--port", type=int, default=PORT_STANDARD)
    p.add_argument("--basis", default=topics.BASIS_STANDARD, help="Basis-Topic (Standard B-TGA-23-T-a)")
    p.add_argument("--seed", type=int, default=None, help="Zufallsstartwert (Standard: zufällig, wird angezeigt)")
    p.add_argument("--intervall", type=float, default=INTERVALL_STANDARD, help="Sekunden zwischen zwei Schritten")
    p.add_argument("--startwerte", default=None, help='JSON-Objekt, z. B. {"temp_wasser": 27.5}')
    a = p.parse_args(argv)
    try:
        startwerte = json.loads(a.startwerte) if a.startwerte else None
    except json.JSONDecodeError as e:
        p.error(f"--startwerte ist kein gültiges JSON: {e}")
    return p, a, startwerte


def main(argv=None, eingabe=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser, a, startwerte = argumente(argv)
    try:
        prozess = SimulatorProzess(a.team, a.broker, a.port, a.basis, startwerte, a.seed, a.intervall)
    except (KonfigFehler, topics.TopicFehler, ValueError) as e:
        parser.error(str(e))
    return prozess.ausfuehren(sys.stdin if eingabe is None else eingabe)


if __name__ == "__main__":
    sys.exit(main())
