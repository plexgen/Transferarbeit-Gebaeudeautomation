"""
Prozessverwaltung der Hallenbad-Simulatoren auf dem Dozenten-PC (AP5)

Konzept: docs/arbeitspakete/AP5_konzept_prozessverwaltung.md (Entscheide D1–D6)

- höchstens ein Simulator-Prozess pro Team (1–10), Teams unabhängig voneinander
- jedes Popen-Objekt wird dauerhaft gehalten und für alle Prozessoperationen verwendet;
  die PID dient nur zur Anzeige (venv-Startprogramm, AP4 Befund 1)
- Zustände: gestoppt, startet, laeuft, stoppt, neustart_geplant, fehler
- begrenzte automatische Neustarts: 3 Versuche nach dem ursprünglichen Start,
  Wartezeiten 5/15/30 s + 0,5 s × (Team − 1), Rücksetzung nach 120 s stabilem Lauf
- geordneter Stopp: «stop» + Ende von stdin, Frist 12 s, danach terminate() mit 3 s Nachfrist
- AP5.2 (S3, revidiert D1): Windows Job Object mit Kill-on-Close (dozent.windows_job), ein Job pro
  Verwaltung; jeder Simulator wird direkt nach Popen zugeordnet. Scheitert die Zuordnung, läuft der
  Simulator weiter, der Status meldet «ohne Absicherung» und das Log eine Warnung.
- AP5.2 (S6, revidiert D5): Python-Logging (Datei durch dozent.app) + Ringpuffer (200 Zeilen)
- AP5.2: kein voreingestellter Broker mehr (E12 angepasst) – ohne Broker wird kein Simulator gestartet
- Exit-Code 0 ohne angeforderten Stopp gilt als unerwartetes Ende (D6)
- öffentliche Methoden liefern {ok, daten | fehler} (E11)

Pro laufendem Team gibt es zwei Threads: den Steuer-Thread (Start, Überwachung, Neustart,
Stopp) und den Lese-Thread (Ausgabe → Ringpuffer; verhindert eine volle Pipe). Beide enden,
sobald der Simulator beendet und kein Neustart mehr vorgesehen ist.
"""

import atexit
import logging
import os
import re
import subprocess
import sys
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from common import ergebnis, topics  # noqa: E402
from dozent import windows_job  # noqa: E402
from simulator import hallenbad  # noqa: E402

log = logging.getLogger("dozent.prozesse")

SIMULATOR_SKRIPT = _SRC / "simulator" / "hallenbad.py"
# AP10: Betriebsart der Dozenten-EXE. Die EXE startet sich selbst als Simulator (P3, AP1.4); das Startskript
# scripts/exe_dozent.py erkennt diese beiden ersten Argumente und ruft simulator.hallenbad.main() auf.
EXE_MODUS_SIMULATOR = ("--modus", "simulator")

# --- Festlegungen AP5 (D2, D3, D5) -------------------------------------------------
NEUSTART_WARTEZEITEN = (5.0, 15.0, 30.0)   # Wartezeit vor Versuch 1, 2, 3
MAX_NEUSTARTS = len(NEUSTART_WARTEZEITEN)  # 3 automatische Versuche nach dem ursprünglichen Start
TEAM_VERSATZ = 0.5                          # Sekunden × (Team − 1)
STABIL_NACH = 120.0                         # Zähler zurücksetzen nach so langem Lauf
STOPP_FRIST = 12.0                          # «stop» → Ende abwarten
TERMINATE_FRIST = 3.0                       # nach terminate() abwarten
START_BESTAETIGUNG = 20.0                   # «laeuft», wenn so lange am Leben (oder online gemeldet)
AUSGABE_ZEILEN = 200                        # Ringpuffer pro Team
TAKT = 0.1                                  # Prüfintervall des Steuer-Threads

CREATE_NO_WINDOW = 0x08000000               # Windows: kein Konsolenfenster pro Simulator


class Zustand(str, Enum):
    GESTOPPT = "gestoppt"
    STARTET = "startet"
    LAEUFT = "laeuft"
    STOPPT = "stoppt"
    NEUSTART_GEPLANT = "neustart_geplant"
    FEHLER = "fehler"


AKTIV = (Zustand.STARTET, Zustand.LAEUFT, Zustand.STOPPT, Zustand.NEUSTART_GEPLANT)


def jetzt_iso():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


# ------------------------------------------------------------------
# Konfiguration
# ------------------------------------------------------------------

KONFIG_FELDER = ("team", "broker", "port", "basis", "seed", "intervall", "startwerte")


@dataclass(frozen=True)
class SimulatorKonfig:
    team: int
    broker: str | None = None       # AP5.2: kein voreingestellter (öffentlicher) Broker mehr
    port: int = hallenbad.PORT_STANDARD
    basis: str = topics.BASIS_STANDARD
    seed: int | None = None
    intervall: float = hallenbad.INTERVALL_STANDARD
    startwerte: dict | None = field(default=None, hash=False)

    @classmethod
    def aus(cls, wert):
        """SimulatorKonfig oder Dict (z. B. aus der späteren GUI) → geprüfte SimulatorKonfig."""
        if isinstance(wert, cls):
            konfig = wert
        elif isinstance(wert, dict):
            unbekannt = [k for k in wert if k not in KONFIG_FELDER]
            if unbekannt:
                raise ValueError(f"Unbekannte Konfigurationsfelder: {', '.join(unbekannt)}.")
            if "team" not in wert:
                raise ValueError("Teamnummer fehlt.")
            konfig = cls(**wert)
        else:
            raise ValueError("Konfiguration muss ein Objekt sein.")
        konfig.pruefen()
        return konfig

    def pruefen(self):
        """Prüft vor dem Start mit denselben Regeln wie der Simulator (ohne ihn zu ändern)."""
        topics.pruefe_team(self.team)
        if self.broker is None:
            raise ValueError("Kein MQTT-Broker konfiguriert – der Simulator wird nicht gestartet.")
        if not isinstance(self.broker, str) or not self.broker.strip() or any(c.isspace() for c in self.broker):
            raise ValueError("Broker muss ein Hostname ohne Leerzeichen sein.")
        if isinstance(self.port, bool) or not isinstance(self.port, int) or not 1 <= self.port <= 65535:
            raise ValueError("Port muss eine ganze Zahl zwischen 1 und 65535 sein.")
        topics.pruefe_basis(self.basis)
        if self.seed is not None and (isinstance(self.seed, bool) or not isinstance(self.seed, int)):
            raise ValueError("Zufallsstartwert muss eine ganze Zahl sein.")
        unten, oben = hallenbad.INTERVALL_BEREICH
        if (isinstance(self.intervall, bool) or not isinstance(self.intervall, (int, float))
                or not unten <= self.intervall <= oben):
            raise ValueError(f"Intervall muss zwischen {unten} und {oben} s liegen.")
        hallenbad.pruefe_startwerte(self.startwerte)

    def argumente(self):
        """Kommandozeilenargumente für src/simulator/hallenbad.py."""
        import json
        args = [str(self.team), "--broker", self.broker, "--port", str(self.port), "--basis", self.basis,
                "--intervall", repr(float(self.intervall))]
        if self.seed is not None:
            args += ["--seed", str(self.seed)]
        if self.startwerte:
            args += ["--startwerte", json.dumps(self.startwerte)]
        return args


def simulator_befehl(konfig):
    """Kommandozeile für einen Simulator (Liste; Pfade mit Leerzeichen setzt subprocess korrekt in Anführungszeichen).

    - Entwicklungsbetrieb (venv): [python, -B, src/simulator/hallenbad.py, Argumente …]
    - EXE-Betrieb (AP10, sys.frozen): [Dozenten-EXE, --modus, simulator, Argumente …]. sys.executable ist dann die
      EXE selbst; ein Python-Skript oder ein Projektpfad wird nicht verwendet.
    Beide Formen haben drei feste Elemente vor den Argumenten des Simulators.
    """
    if getattr(sys, "frozen", False):
        return [sys.executable, *EXE_MODUS_SIMULATOR, *konfig.argumente()]
    return [sys.executable, "-B", str(SIMULATOR_SKRIPT), *konfig.argumente()]


@dataclass(frozen=True)
class Zeiten:
    """Zeitparameter (für Tests verkürzbar)."""
    neustart_wartezeiten: tuple = NEUSTART_WARTEZEITEN
    team_versatz: float = TEAM_VERSATZ
    stabil_nach: float = STABIL_NACH
    stopp_frist: float = STOPP_FRIST
    terminate_frist: float = TERMINATE_FRIST
    start_bestaetigung: float = START_BESTAETIGUNG
    takt: float = TAKT

    def wartezeit(self, versuch, team):
        return self.neustart_wartezeiten[versuch - 1] + self.team_versatz * (team - 1)


# ------------------------------------------------------------------
# Einordnung des Prozessendes
# ------------------------------------------------------------------

def einordnen(exit_code, zeilen, konfig):
    """
    Gibt (wiederholbar, art, text) zurück.
    art: "verbindung", "konfiguration", "ende0", "absturz"
    """
    letzte = [z for z in list(zeilen)[-15:] if z.strip()]
    if exit_code == 2:
        fehler_zeile = next((z for z in reversed(letzte) if "error:" in z), None)
        if fehler_zeile:
            text = fehler_zeile.split("error:", 1)[1].strip()
            return False, "konfiguration", f"Ungültige Simulator-Konfiguration: {text}"
        if any("FEHLER:" in z for z in letzte):
            return True, "verbindung", f"Keine Verbindung zum MQTT-Broker {konfig.broker}:{konfig.port}."
        return True, "absturz", "Simulator mit Exit-Code 2 beendet."
    if exit_code == 0:
        return True, "ende0", "Simulator hat sich ohne Stoppbefehl beendet."
    hinweis = f" Letzte Ausgabe: {letzte[-1][:200]}" if letzte else ""
    return True, "absturz", f"Simulator unerwartet beendet (Exit-Code {exit_code}).{hinweis}"


# ------------------------------------------------------------------
# Ein Team
# ------------------------------------------------------------------

_SEED_MUSTER = re.compile(r"Zufallsstartwert:\s*(\d+)")


class TeamProzess:
    """Simulator genau eines Teams. Alle Zustandsänderungen unter self._lock."""

    def __init__(self, team, befehl_bauer, zeiten, ausgabe_zeilen=AUSGABE_ZEILEN, job=None):
        self.team = team
        self._job = job
        self.abgesichert = None             # True/False nach dem Start (Job Object), None vor dem ersten Start
        self._gestartet_mono = None
        self._befehl_bauer = befehl_bauer
        self._z = zeiten
        self._lock = threading.RLock()
        self._wecker = threading.Event()
        self._ausgabe = deque(maxlen=ausgabe_zeilen)
        self._steuer_thread = None
        self._lese_thread = None
        self._popen = None
        self.konfig = None
        self.zustand = Zustand.GESTOPPT
        self.seit = jetzt_iso()
        self.exit_code = None
        self.meldung = ""
        self.versuch = 0
        self._naechster_versuch = None      # time.monotonic()
        self.online = None
        self.erzwungen_beendet = False
        self.pid_starter = None
        self.seed = None
        self.starts = 0
        self._stopp = False
        self._neustart_nach_stopp = False
        self._sofort = False

    # --- Hilfen ---

    def _setze(self, zustand, meldung=None):
        with self._lock:
            if zustand != self.zustand:
                log.info("Team %s: %s → %s%s", self.team, self.zustand.value, zustand.value,
                         f" ({meldung})" if meldung else "")
                self.zustand = zustand
                self.seit = jetzt_iso()
            if meldung is not None:
                self.meldung = meldung
                self._notiz(meldung)

    def _notiz(self, text):
        self._ausgabe.append((jetzt_iso(), f"[Verwaltung] {text}"))

    def _ausgabe_text(self):
        return [t for _, t in self._ausgabe]

    @property
    def aktiv(self):
        return self.zustand in AKTIV

    def threads_laufen(self):
        return any(t is not None and t.is_alive() for t in (self._steuer_thread, self._lese_thread))

    # --- Befehle (von der Verwaltung, unter deren Sperre aufgerufen) ---

    def starten(self, konfig):
        with self._lock:
            if not self.aktiv and self.threads_laufen():
                # Zustand ist schon gestoppt/fehler, der Steuer-Thread beendet sich gerade (ohne Sperre).
                for t in (self._steuer_thread, self._lese_thread):
                    if t is not None and t is not threading.current_thread():
                        t.join(2)
            if self.aktiv or self.threads_laufen():
                if self.zustand == Zustand.STOPPT:
                    raise ValueError(f"Simulator für Team {self.team} wird gerade gestoppt.")
                raise ValueError(f"Simulator für Team {self.team} läuft bereits.")
            self.konfig = konfig
            self.versuch = 0
            self.exit_code = None
            self.erzwungen_beendet = False
            self.online = None
            self._stopp = self._neustart_nach_stopp = self._sofort = False
            self._wecker.clear()
            self._setze(Zustand.STARTET, "Start angefordert.")
            self._steuer_thread = threading.Thread(target=self._sitzung, name=f"sim-team{self.team}-steuerung",
                                                   daemon=True)
            self._steuer_thread.start()

    def stoppen(self):
        with self._lock:
            if self.zustand == Zustand.FEHLER and not self.threads_laufen():
                self._setze(Zustand.GESTOPPT, "Fehlerzustand quittiert.")
                return
            if not self.aktiv:
                return
            self._stopp = True
            self._neustart_nach_stopp = False
            if self.zustand != Zustand.NEUSTART_GEPLANT:
                self._setze(Zustand.STOPPT, "Stopp angefordert.")
            self._wecker.set()

    def neu_starten(self, konfig=None):
        with self._lock:
            if self.zustand == Zustand.STOPPT:
                raise ValueError(f"Simulator für Team {self.team} wird gerade gestoppt.")
            if konfig is not None:
                self.konfig = konfig
            if self.konfig is None:
                raise ValueError(f"Für Team {self.team} ist keine Konfiguration vorhanden.")
            if self.zustand == Zustand.NEUSTART_GEPLANT:
                self.versuch = 0
                self._sofort = True
                self._notiz("Manueller Neustart: Wartezeit abgebrochen.")
                self._wecker.set()
            elif self.zustand in (Zustand.STARTET, Zustand.LAEUFT):
                self._stopp = True
                self._neustart_nach_stopp = True
                self._setze(Zustand.STOPPT, "Manueller Neustart: geordneter Stopp.")
                self._wecker.set()
            else:
                self.starten(self.konfig)

    def online_meldung(self, online):
        with self._lock:
            self.online = bool(online)
            self._wecker.set()

    def warten_bis_beendet(self, timeout):
        t = self._steuer_thread
        if t is not None:
            t.join(timeout)
        return not self.threads_laufen()

    # --- Steuer-Thread ---

    def _sitzung(self):
        try:
            while True:
                if not self._prozess_starten():
                    return
                exit_code = self._ueberwachen()
                if not self._nach_ende(exit_code):
                    return
        except Exception as e:      # robuste Fehlerbehandlung: nur dieses Team betroffen
            log.exception("Team %s: interner Fehler der Prozessverwaltung", self.team)
            self._notfall_beenden()
            self._setze(Zustand.FEHLER, f"Interner Fehler der Prozessverwaltung: {e}")

    def _prozess_starten(self):
        with self._lock:
            if self._stopp:
                self._setze(Zustand.GESTOPPT, "Gestoppt vor dem Start.")
                return False
            konfig = self.konfig
            self._setze(Zustand.STARTET)
        try:
            befehl = self._befehl_bauer(konfig)
            kw = {"creationflags": CREATE_NO_WINDOW} if os.name == "nt" else {}
            popen = subprocess.Popen(
                befehl, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace", bufsize=1,
                env=dict(os.environ, PYTHONIOENCODING="utf-8"), **kw)
        except (OSError, ValueError, RuntimeError) as e:
            self._setze(Zustand.FEHLER, f"Simulator konnte nicht gestartet werden: {e}")
            return False
        abgesichert, code = self._job.zuordnen(popen.pid) if self._job is not None else (False, None)
        with self._lock:
            self._popen = popen            # dauerhaft gehalten bis zum nächsten Start
            self.pid_starter = popen.pid
            self.starts += 1
            self.erzwungen_beendet = False
            self.abgesichert = abgesichert
            self._gestartet_mono = time.monotonic()
            self._notiz(f"Prozess gestartet (Popen.pid {popen.pid}, Start Nr. {self.starts}).")
            if not abgesichert:
                self._notiz("Ohne Absicherung: Zuordnung zum Job Object fehlgeschlagen.")
        log.info("Team %s: Simulator gestartet (Start Nr. %s, PID Startprogramm %s, Job Object: %s).",
                 self.team, self.starts, popen.pid, "zugeordnet" if abgesichert else "ohne Absicherung")
        if not abgesichert:
            log.warning("Team %s: Simulator läuft ohne Absicherung – Zuordnung zum Job Object fehlgeschlagen "
                        "(Windows-Fehler %s).", self.team, code)
        self._lese_thread = threading.Thread(target=self._lesen, args=(popen,),
                                             name=f"sim-team{self.team}-ausgabe", daemon=True)
        self._lese_thread.start()
        return True

    def _lesen(self, popen):
        try:
            for zeile in popen.stdout:
                text = zeile.rstrip("\r\n")
                with self._lock:
                    self._ausgabe.append((jetzt_iso(), text))
                    m = _SEED_MUSTER.search(text)
                    if m:
                        self.seed = int(m.group(1))
        except (OSError, ValueError):
            pass

    def _ueberwachen(self):
        popen = self._popen
        z = self._z
        gestartet = time.monotonic()
        stopp_gesendet = None
        terminiert = None
        while True:
            exit_code = popen.poll()
            if exit_code is not None:
                return exit_code
            jetzt = time.monotonic()
            with self._lock:
                if (self.zustand == Zustand.STARTET and not self._stopp
                        and (self.online is True or jetzt - gestartet >= z.start_bestaetigung)):
                    self._setze(Zustand.LAEUFT, "Simulator läuft.")
                if self.zustand == Zustand.LAEUFT and self.versuch and jetzt - gestartet >= z.stabil_nach:
                    self.versuch = 0
                    self._notiz(f"Stabil seit {z.stabil_nach:g} s – Neustartzähler zurückgesetzt.")
                stopp = self._stopp
            if stopp and stopp_gesendet is None:
                self._stopp_senden(popen)
                stopp_gesendet = jetzt
            elif stopp_gesendet is not None and terminiert is None and jetzt - stopp_gesendet >= z.stopp_frist:
                with self._lock:
                    self.erzwungen_beendet = True
                    self._notiz(f"Keine Reaktion innerhalb von {z.stopp_frist:g} s – terminate().")
                self._beenden(popen, "terminate")
                terminiert = jetzt
            elif terminiert is not None and jetzt - terminiert >= z.terminate_frist:
                with self._lock:
                    self._notiz(f"Nach terminate() noch aktiv – kill().")
                self._beenden(popen, "kill")
                terminiert = jetzt   # erneut warten; poll() liefert dann den Exit-Code
            self._wecker.wait(z.takt)
            self._wecker.clear()

    @staticmethod
    def _stopp_senden(popen):
        try:
            popen.stdin.write("stop\n")
            popen.stdin.flush()
        except (OSError, ValueError):
            pass            # Pipe schon geschlossen → Prozess endet bereits
        try:
            popen.stdin.close()   # Ende von stdin als zweites Signal
        except (OSError, ValueError):
            pass

    @staticmethod
    def _beenden(popen, art):
        try:
            getattr(popen, art)()
        except OSError:
            pass

    def _aufraeumen(self, popen):
        t = self._lese_thread
        if t is not None:
            t.join(2)
        for strom in (popen.stdin, popen.stdout):
            try:
                if strom:
                    strom.close()
            except (OSError, ValueError):
                pass

    def _notfall_beenden(self):
        popen = self._popen
        if popen is not None and popen.poll() is None:
            self._beenden(popen, "kill")
            try:
                popen.wait(self._z.terminate_frist)
            except subprocess.TimeoutExpired:
                pass

    def _nach_ende(self, exit_code):
        """Wertet das Prozessende aus. True = erneut starten."""
        popen = self._popen
        self._aufraeumen(popen)
        with self._lock:
            self.exit_code = exit_code
            if self._stopp:
                erzwungen = self.erzwungen_beendet
                if self._neustart_nach_stopp:
                    self._stopp = self._neustart_nach_stopp = False
                    self.versuch = 0
                    self._notiz(f"Gestoppt (Exit-Code {exit_code}) – manueller Neustart.")
                    return True
                text = (f"Simulator reagierte nicht innerhalb von {self._z.stopp_frist:g} s auf den Stoppbefehl "
                        f"und wurde beendet." if erzwungen else f"Gestoppt (Exit-Code {exit_code}).")
                self._setze(Zustand.GESTOPPT, text)
                return False
            wiederholbar, art, grund = einordnen(exit_code, self._ausgabe_text(), self.konfig)
            log.warning("Team %s: unerwartetes Prozessende (Exit-Code %s, Einordnung %s): %s",
                        self.team, exit_code, art, grund)
            if not wiederholbar:
                self._setze(Zustand.FEHLER, f"Team {self.team}: {grund}")
                return False
            if self.versuch >= len(self._z.neustart_wartezeiten):
                if art == "verbindung":
                    text = (f"Team {self.team}: Nach {self.versuch} Versuchen keine Verbindung zum MQTT-Broker "
                            f"{self.konfig.broker}:{self.konfig.port}. Broker-Einstellungen prüfen und manuell neu starten.")
                else:
                    text = (f"Team {self.team}: Nach {self.versuch} automatischen Neustarts weiterhin unerwartet "
                            f"beendet. {grund} Manuell neu starten.")
                self._setze(Zustand.FEHLER, text)
                return False
            self.versuch += 1
            warte = self._z.wartezeit(self.versuch, self.team)
            self._naechster_versuch = time.monotonic() + warte
            self._setze(Zustand.NEUSTART_GEPLANT,
                        f"Team {self.team}: {grund} Neuer Versuch in {warte:g} s "
                        f"(Versuch {self.versuch} von {len(self._z.neustart_wartezeiten)}).")
        return self._neustart_abwarten()

    def _neustart_abwarten(self):
        while True:
            with self._lock:
                if self._stopp:
                    self._naechster_versuch = None
                    self._setze(Zustand.GESTOPPT, "Gestoppt während der Wartezeit vor dem Neustart.")
                    return False
                if self._sofort:
                    self._sofort = False
                    self._naechster_versuch = None
                    return True
                rest = self._naechster_versuch - time.monotonic()
                if rest <= 0:
                    self._naechster_versuch = None
                    return True
            self._wecker.wait(min(rest, 1.0))
            self._wecker.clear()

    # --- Status ---

    def status(self):
        with self._lock:
            naechster = None
            if self._naechster_versuch is not None:
                naechster = round(max(0.0, self._naechster_versuch - time.monotonic()), 1)
            k = self.konfig
            laufzeit = None
            if self._gestartet_mono is not None and self.zustand in (Zustand.STARTET, Zustand.LAEUFT, Zustand.STOPPT):
                laufzeit = round(time.monotonic() - self._gestartet_mono, 1)
            return {
                "team": self.team,
                "zustand": self.zustand.value,
                "seit": self.seit,
                "exit_code": self.exit_code,
                "meldung": self.meldung,
                "versuch": self.versuch,
                "max_versuche": len(self._z.neustart_wartezeiten),
                "naechster_versuch_in_s": naechster,
                "online": self.online,
                "erzwungen_beendet": self.erzwungen_beendet,
                "pid_starter": self.pid_starter,
                "seed": self.seed,
                "starts": self.starts,
                "broker": k.broker if k else None,
                "port": k.port if k else None,
                "basis": k.basis if k else None,
                "abgesichert": self.abgesichert,
                "laufzeit_s": laufzeit,
            }

    def ausgabe(self, zeilen):
        with self._lock:
            return [{"zeit": z, "text": t} for z, t in list(self._ausgabe)[-zeilen:]]


# ------------------------------------------------------------------
# Verwaltung aller Teams
# ------------------------------------------------------------------

class SimulatorVerwaltung:
    """Verwaltet bis zu zehn Simulatoren. Alle öffentlichen Methoden liefern E11-Ergebnisse."""

    def __init__(self, befehl_bauer=simulator_befehl, zeiten=None, ausgabe_zeilen=AUSGABE_ZEILEN,
                 atexit_registrieren=True, job=None):
        self._befehl_bauer = befehl_bauer
        self.job = job if job is not None else windows_job.SimulatorJob()     # S3: ein Job pro Verwaltung
        self._z = zeiten or Zeiten()
        self._ausgabe_zeilen = ausgabe_zeilen
        self._lock = threading.Lock()
        self._teams = {}
        self._geschlossen = False
        if atexit_registrieren:
            atexit.register(self.herunterfahren)

    def _team(self, nr, anlegen=True):
        topics.pruefe_team(nr)
        with self._lock:
            tp = self._teams.get(nr)
            if tp is None and anlegen:
                tp = self._teams[nr] = TeamProzess(nr, self._befehl_bauer, self._z, self._ausgabe_zeilen, self.job)
            return tp

    @staticmethod
    def _sicher(funktion):
        try:
            return funktion()
        except (ValueError, RuntimeError) as e:
            return ergebnis.fehler(str(e))
        except Exception as e:      # unerwarteter Fehler: verständliche Meldung, Details im Log
            log.exception("Unerwarteter Fehler in der Prozessverwaltung")
            return ergebnis.fehler(f"Unerwarteter Fehler: {e}")

    # --- Python-Schnittstelle (für die spätere GUI) ---

    def starten(self, konfig):
        def f():
            if self._geschlossen:
                raise RuntimeError("Die Prozessverwaltung wird heruntergefahren.")
            k = SimulatorKonfig.aus(konfig)
            tp = self._team(k.team)
            tp.starten(k)
            return ergebnis.ok(tp.status())
        return self._sicher(f)

    def stoppen(self, team):
        def f():
            tp = self._team(team, anlegen=False)
            if tp is None:
                return ergebnis.ok({"team": team, "zustand": Zustand.GESTOPPT.value})
            tp.stoppen()
            return ergebnis.ok(tp.status())
        return self._sicher(f)

    def neu_starten(self, team, konfig=None):
        def f():
            if self._geschlossen:
                raise RuntimeError("Die Prozessverwaltung wird heruntergefahren.")
            k = SimulatorKonfig.aus(konfig) if konfig is not None else None
            if k is not None and k.team != team:
                raise ValueError("Teamnummer der Konfiguration passt nicht zum Team.")
            tp = self._team(team, anlegen=k is not None)
            if tp is None:
                raise ValueError(f"Für Team {team} ist keine Konfiguration vorhanden.")
            tp.neu_starten(k)
            return ergebnis.ok(tp.status())
        return self._sicher(f)

    def online_meldung(self, team, online):
        def f():
            tp = self._team(team, anlegen=False)
            if tp is not None:
                tp.online_meldung(online)
            return ergebnis.ok(None)
        return self._sicher(f)

    def status(self):
        """Status aller zehn Teams (nicht gestartete Teams als «gestoppt»)."""
        def f():
            with self._lock:
                teams = dict(self._teams)
            liste = []
            for nr in range(topics.MIN_TEAM, topics.MAX_TEAM + 1):
                if nr in teams:
                    liste.append(teams[nr].status())
                else:
                    liste.append({"team": nr, "zustand": Zustand.GESTOPPT.value, "meldung": "", "starts": 0})
            return ergebnis.ok(liste)
        return self._sicher(f)

    def aktive_konfig(self, team):
        """SimulatorKonfig, mit der das Team zuletzt gestartet wurde (oder None) – nur für Python, nicht für JS."""
        tp = self._team(team, anlegen=False)
        return tp.konfig if tp is not None else None

    def ausgabe(self, team, zeilen=50):
        def f():
            tp = self._team(team, anlegen=False)
            n = max(1, min(int(zeilen), self._ausgabe_zeilen))
            return ergebnis.ok(tp.ausgabe(n) if tp else [])
        return self._sicher(f)

    def alle_stoppen(self, warten=True):
        """
        Allen Teams gleichzeitig den Stopp senden und gemeinsam auf das Ende warten.
        Das Ergebnis nennt nur Teams, deren Simulator beim Aufruf noch aktiv war (AP5.2, Befund B5).
        """
        def f():
            with self._lock:
                alle = list(self._teams.values())
            teams = [tp for tp in alle if tp.zustand in AKTIV]
            for tp in alle:
                tp.stoppen()
            nicht_beendet = []
            if warten:
                ende = time.monotonic() + self._z.stopp_frist + 2 * self._z.terminate_frist + 2
                for tp in teams:
                    if not tp.warten_bis_beendet(max(0.0, ende - time.monotonic())):
                        nicht_beendet.append(tp.team)
            return ergebnis.ok({
                "gestoppt": [tp.team for tp in teams if tp.zustand == Zustand.GESTOPPT],
                "erzwungen": [tp.team for tp in teams if tp.erzwungen_beendet],
                "nicht_beendet": nicht_beendet,
            })
        return self._sicher(f)

    def herunterfahren(self):
        """Keine neuen Starts mehr, alle Simulatoren geordnet beenden (auch über atexit)."""
        self._geschlossen = True
        return self.alle_stoppen(warten=True)
