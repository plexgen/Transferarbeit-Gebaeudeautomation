"""
AP7.7 – Mess- und Steuerwerkzeug für den realen Mehrteamtest (nur Arbeitsordner, kein Projektcode, nicht versioniert).

Testaufbau (Festlegungen zu AP7.7): ein PC, ein gemeinsamer KNX Virtual auf 127.0.0.1:3671 (temporärer
Test-Workaround), eigener Mosquitto nur auf 127.0.0.1:1883 (Testbroker A), Team 1 und Team 2 mit dem V3-Material
(config/test/mehrteam_v3_team<n>.json, nur DPT 1.001). Grundlage: Werkzeug AP7.6 (a76e1/werkzeug.py).

Ablauf mit --lauf (nur nach ausdrücklicher Freigabe des Benutzers):
  V  Vorprüfung: Prüfsummen ETS und Originale, Port 1883 frei, KNX Virtual lauscht auf UDP 3671 (nur lesend).
  E  Einrichtung mit dem echten Befehl python -m bridge --einrichten (S1) in <ausgabe>/teams (nie %LOCALAPPDATA%),
     danach Mapping-Übernahme der V3-Datei wie «Mapping-Datei übernehmen»; Einzelinstanz-Sperre beider Teamordner.
  G1 Bridge 1 starten (KNX innert 60 s verbunden, sonst ABBRUCH). Bridge 2 starten: ABBRUCH-Kriterium, wenn Bridge 2
     nicht innert 60 s verbunden ist ODER Bridge 1 ihre Verbindung verliert → Bridge 2 stoppen, Diagnose sichern,
     30 s warten, höchstens EIN weiterer Versuch; danach Plan B (P-B1): Bridge 2 ohne KNX-Verbindung.
  Danach Befehle aus <ausgabe>/befehle.txt (je Zeile, jede Zeile genau einmal):
     merke <text> | schritt <NAME> | broker_beenden | broker_starten | bridge_stoppen <n> |
     bridge_starten <n> [ohne_knx] | zweitstart <n> | schliessen
  Bereinigung: Bridges beenden, eigene retained Topics leeren und nachprüfen, Mosquitto beenden, Sperren freigeben,
     Port 1883 frei, Prüfsummen erneut.

Sendewächter: Jeder KNX-Sendeversuch beider Bridges läuft über den Wächter. Erlaubt sind ausschliesslich die
Telegramme des gerade ausgeführten Schritts (Team, GA, Rohwert, Anzahl). Jeder andere Versuch wird verweigert
(CommunicationError, nichts gesendet) und beendet den Lauf (ABBRUCH, Bereinigung). Ohne Schritt ist alles gesperrt.
Jeder Schritt ist höchstens einmal je Lauf ausführbar.

Aufruf: python -B werkzeug_mehrteam.py <projekt> <ausgabeordner> (--selbsttest | --lauf)
"""

import asyncio
import collections
import hashlib
import json
import logging
import re
import socket
import subprocess
import sys
import threading
import time
from dataclasses import replace
from pathlib import Path

PROJEKT, AUS = Path(sys.argv[1]), Path(sys.argv[2])
OPTIONEN = sys.argv[3:]
sys.path.insert(0, str(PROJEKT / "src"))

from xknx import XKNX  # noqa: E402
from xknx.dpt import DPTBinary  # noqa: E402
from xknx.exceptions import CommunicationError  # noqa: E402

from bridge import __main__ as einstieg  # noqa: E402
from bridge import einstellungen  # noqa: E402
from bridge import knx_kanal as kk  # noqa: E402
from bridge.aktive_konfig import AktiveKonfiguration  # noqa: E402
from bridge.engine import EngineTabelle, MappingEngine  # noqa: E402
from bridge.lebenszyklus import Bridge  # noqa: E402
from common import import_export as ie  # noqa: E402
from common import mapping, topics  # noqa: E402

MOSQUITTO = r"C:\Program Files\mosquitto\mosquitto.exe"
HOST, PORT, KNX_HOST, KNX_PORT = "127.0.0.1", 1883, "127.0.0.1", 3671
BASIS = topics.BASIS_STANDARD                      # wie --einrichten
TEAMS = (1, 2)
V3 = {t: PROJEKT / "config" / "test" / f"mehrteam_v3_team{t}.json" for t in TEAMS}
PRUEFSUMMEN = {
    "config/test/KNX Virtual Schalter.knxproj": "f24b546c909027acc7635f65664ad669591d2ca2b562be7e075c159930c1b4b2",
    "original/Python_und_MQTT.py": "18bb2bd950ad770a91fbc0ea5d5258340ab11abdd0cf03ea99c1d99275fe04c6",
    "original/hallenbad_mit_filterfehler_Teams.py": "3f322dd900a45cddb65c7187f594899e2529334cf2aefeb98df010905caa2d51",
    "original/knx_mqtt_bridge_etsprojekt_licht_dimmer_jalousie_rollladen.py":
        "18c6ce740e8bf240e0bf7a9ca43543b1676146b530f4e9c816058d7bbc944801",
    "original/sabotage_lernplattform_automatisiert_True_statt_true.py":
        "902dbf52181dbc2f08114d5d5af010306d566b05ccae8d6bb70b3ab90c1c968a",
}
G1_FRIST_S, G1_PAUSE_S, G1_VERSUCHE = 60.0, 30.0, 2
KIND_ENV = {**__import__("os").environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
BUERO = {1: "Beleuchtung/Erdgeschoss/Buero/EIN_AUS", 2: "Licht/Buero/SCHALTEN"}
FLUR_2 = "Licht/Flur/SCHALTEN"
ROH = {"ON": 1, "OFF": 0}


def _einzel(team, rel, wert, ga):
    return {"senden": [(team, rel, wert)], "erwartet": [(team, ga, ROH[wert])], "gleichzeitig": False,
            "rueckmeldung": [(team, rel, wert)]}


# Positivliste der Schritte (Testplan AP7.7, nur DPT 1.001). Fremde Topics in T2: kein Telegramm erwartet.
SCHRITTE = {
    "T1_TEAM1_BUERO_ON": _einzel(1, BUERO[1], "ON", "0/0/1"),
    "T1_TEAM1_BUERO_OFF": _einzel(1, BUERO[1], "OFF", "0/0/1"),
    "T1_TEAM2_BUERO_ON": _einzel(2, BUERO[2], "ON", "0/0/1"),
    "T1_TEAM2_BUERO_OFF": _einzel(2, BUERO[2], "OFF", "0/0/1"),
    "T1_TEAM2_FLUR_ON": _einzel(2, FLUR_2, "ON", "0/0/3"),
    "T1_TEAM2_FLUR_OFF": _einzel(2, FLUR_2, "OFF", "0/0/3"),
    "T2_FREMDE_TOPICS": {"roh": [topics.set_topic(2, BUERO[1], BASIS), topics.set_topic(1, BUERO[2], BASIS),
                                 topics.set_topic(1, FLUR_2, BASIS), topics.status_topic(1, BUERO[1], BASIS),
                                 topics.status_topic(2, BUERO[2], BASIS), topics.set_topic(3, BUERO[1], BASIS)],
                         "senden": [], "erwartet": [], "gleichzeitig": False},
    "T4_GLEICHZEITIG": {"senden": [(1, BUERO[1], "ON"), (2, BUERO[2], "OFF")],
                        "erwartet": [(1, "0/0/1", 1), (2, "0/0/1", 0)], "gleichzeitig": True},
    # Fortsetzung 06.12.2026 (--einzeln): Ausgangszustand Büro AUS herstellen (nur falls gelesen EIN) und
    # T4 nur MQTT-seitig (nur Bridge 2 ohne KNX läuft; kein Telegramm, keine Rückmeldung erwartet).
    "G0_BUERO_AUS": _einzel(1, BUERO[1], "OFF", "0/0/1"),
    "T4_NUR_MQTT": {"senden": [(1, BUERO[1], "ON"), (2, BUERO[2], "OFF")],
                    "erwartet": [(1, "0/0/1", 1), (2, "0/0/1", 0)], "gleichzeitig": True,
                    "rueckmeldung": [], "benoetigt": {2}},
}
LESE_GA = ("0/0/1", "0/0/2", "0/0/4")                 # Vorprüfung --einzeln: nur Lesen (GroupValueRead)
STATUS_TOPICS = sorted({topics.status_topic(1, BUERO[1], BASIS), topics.status_topic(2, BUERO[2], BASIS),
                        topics.status_topic(2, FLUR_2, BASIS)} | {topics.online_topic(t, "bridge", BASIS) for t in TEAMS})
STATUS_TOPICS_T5 = sorted({topics.status_topic(2, BUERO[2], BASIS), topics.status_topic(2, FLUR_2, BASIS),
                           topics.online_topic(2, "bridge", BASIS)})
LOG, BEFEHLE = AUS / "ablauf.jsonl", AUS / "befehle.txt"
_sperre = threading.Lock()
ZUSTAND = {"abbruch": None, "selbsttest": False}
T5_MODUS = "--t5" in OPTIONEN
EINZELN_MODUS = "--einzeln" in OPTIONEN or T5_MODUS
T5_FRIST_S = 1200.0                                   # höchstens 20 min Warten auf die Bedienung je Phase
AUSGANG = {}


def zeitstempel(t=None):
    t = time.time() if t is None else t
    return time.strftime("%H:%M:%S", time.localtime(t)) + f".{int(t * 1000) % 1000:03d}"


def schreiben(typ, /, **daten):
    zeile = json.dumps({"zeit": zeitstempel(), "typ": typ, **daten}, ensure_ascii=False, default=str)
    if not ZUSTAND["selbsttest"]:
        with _sperre, LOG.open("a", encoding="utf-8") as f:
            f.write(zeile + "\n")
    return zeile


def abbrechen(grund, **daten):
    if ZUSTAND["abbruch"] is None:
        ZUSTAND["abbruch"] = grund
    schreiben("ABBRUCH", grund=grund, **daten)
    print(f"ABBRUCH: {grund}", flush=True)


# ---------------- Sendewächter ----------------
XKNX_TEAM = {}                                       # id(xknx) → Team
XKNX_OBJEKT = {}                                     # Team → zuletzt erzeugtes xknx (Tunnel-Diagnose)


def tunnel_info(team):
    x = XKNX_OBJEKT.get(team)
    if x is None:
        return None
    schnitt = getattr(x.knxip_interface, "_interface", None)
    return {"adresse": str(x.current_address), "kanal": getattr(schnitt, "communication_channel", None),
            "zustand": str(getattr(x.connection_manager, "state", None))}
WAECHTER = {"offen": collections.Counter(), "erlaubt": [], "verweigert": []}
_waechter_sperre = threading.Lock()


def waechter_oeffnen(erwartet):
    with _waechter_sperre:
        WAECHTER["offen"] = collections.Counter(erwartet)


def waechter_schliessen():
    with _waechter_sperre:
        rest, WAECHTER["offen"] = +WAECHTER["offen"], collections.Counter()
    return rest


def waechter_pruefen(team, ga, roh):
    """(zulässig, Grund): genau ein offener Eintrag (Team, GA, Rohwert) wird verbraucht."""
    with _waechter_sperre:
        if WAECHTER["offen"][(team, ga, roh)] > 0:
            WAECHTER["offen"][(team, ga, roh)] -= 1
            return True, ""
    return False, f"nicht freigegeben: Team {team}, {ga} = {roh}"


async def waechter(xknx, telegram):
    team = XKNX_TEAM.get(id(xknx))
    ga, nutzdaten = str(telegram.destination_address), telegram.payload.value
    roh = int(nutzdaten.value) if isinstance(nutzdaten, DPTBinary) else repr(nutzdaten)
    zulaessig, grund = waechter_pruefen(team, ga, roh)
    eintrag = (zeitstempel(), team, ga, roh)
    if not zulaessig:
        WAECHTER["verweigert"].append(eintrag)
        if not ZUSTAND["selbsttest"]:
            abbrechen("KNX-Sendeversuch verweigert (Sendewächter)", team=team, ga=ga, roh=roh, detail=grund)
        raise CommunicationError("Sendewächter AP7.7: nicht freigegeben")
    WAECHTER["erlaubt"].append(eintrag)
    schreiben("waechter", text="freigegeben", team=team, ga=ga, roh=roh)
    return await kk._original_sende_telegramm(xknx, telegram)


if not hasattr(kk, "_original_sende_telegramm"):
    kk._original_sende_telegramm = kk.sende_telegramm
kk.sende_telegramm = waechter


class OhneKnx(XKNX):
    """P-B1: Bridge 2 ohne KNX-Verbindung – kein Tunnelversuch, nur ein fehlgeschlagener Start (kein Netzverkehr)."""

    async def start(self):
        raise CommunicationError("P-B1: Bridge ohne KNX-Verbindung (Werkzeug, kein Tunnelversuch)")


def fabrik(team, ohne_knx=False):
    def erzeugen():
        x = OhneKnx() if ohne_knx else kk.standard_xknx(KNX_HOST, KNX_PORT)
        XKNX_TEAM[id(x)] = team
        XKNX_OBJEKT[team] = x
        return x
    return erzeugen


# ---------------- reine Hilfsfunktionen (im Selbsttest geprüft) ----------------
BEFEHL_ARTEN = {"merke": None, "schritt": 1, "broker_beenden": 0, "broker_starten": 0, "bridge_stoppen": 1,
                "bridge_starten": (1, 2), "zweitstart": 1, "schliessen": 0, "pause": 1}


def befehl_zerlegen(zeile):
    """'befehl arg …' → (art, argumente) oder (None, Fehlertext). Unbekanntes wird abgewiesen."""
    teile = zeile.strip().split()
    if not teile:
        return None, "leer"
    art, args = teile[0], teile[1:]
    if art not in BEFEHL_ARTEN:
        return None, f"unbekannter Befehl {art!r}"
    if art == "merke":
        return art, [zeile.strip()[len("merke"):].strip()]
    anzahl = BEFEHL_ARTEN[art]
    erlaubt = anzahl if isinstance(anzahl, tuple) else (anzahl,)
    if len(args) not in erlaubt:
        return None, f"{art}: falsche Anzahl Argumente"
    if art == "schritt" and args[0] not in SCHRITTE:
        return None, f"Schritt {args[0]!r} nicht in der Positivliste"
    if art == "pause" and not (args[0].isdigit() and 1 <= int(args[0]) <= 60):
        return None, "pause: 1 bis 60 Sekunden"
    if art in ("bridge_stoppen", "bridge_starten", "zweitstart"):
        if args[0] not in ("1", "2"):
            return None, f"{art}: Team 1 oder 2 erwartet"
        if art == "bridge_starten" and len(args) == 2 and args[1] != "ohne_knx":
            return None, "bridge_starten: nur Zusatz «ohne_knx» zulässig"
    return art, args


def g1_bewerten(proben, frist=G1_FRIST_S):
    """
    proben: [(t_seit_start_bridge2, bridge1_verbunden, bridge2_verbunden), …] in zeitlicher Reihenfolge.
    → "bestanden" (Bridge 2 innert Frist verbunden, Bridge 1 durchgehend verbunden) | "bridge1_verloren" |
      "frist_abgelaufen" | "offen" (noch innerhalb der Frist, Bridge 2 noch nicht verbunden).
    """
    for t, b1, b2 in proben:
        if not b1:
            return "bridge1_verloren"
        if b2 and t <= frist:
            return "bestanden"
        if t > frist:
            return "frist_abgelaufen"
    return "offen"


def schritt_bewerten(erwartet, gesendet, sw_vorher, sw_nachher, ohne_knx=frozenset(), laufend=frozenset(TEAMS)):
    """
    erwartet/gesendet: Listen (Team, GA, Rohwert); sw_*: {Team: Sendewerk-Zähler}. Bestanden, wenn genau die
    erwarteten Telegramme gesendet wurden und jedes Team genau so viele Befehle erhalten hat, wie es senden sollte.
    ohne_knx (P-B1): Bridges dieser Teams laufen ohne KNX; ihre Befehle müssen mit «abgelehnt_getrennt» abgewiesen
    werden, ein Telegramm wird von ihnen nicht erwartet. laufend (--einzeln): nur diese Bridges laufen; für alle
    anderen wird weder ein Telegramm noch ein Eingang erwartet.
    """
    grund = []
    erwartet_gesendet = [e for e in erwartet if e[0] not in ohne_knx and e[0] in laufend]
    if sorted(gesendet) != sorted(erwartet_gesendet):
        grund.append(f"Telegramme {sorted(gesendet)} statt {sorted(erwartet_gesendet)}")
    for team in TEAMS:
        soll = sum(1 for t, _, _ in erwartet if t == team) if team in laufend else 0
        ist = sw_nachher[team]["eingegangen"] - sw_vorher[team]["eingegangen"]
        if ist != soll:
            grund.append(f"Team {team}: «eingegangen» +{ist} statt +{soll}")
        if team in ohne_knx:
            abgelehnt = sw_nachher[team]["abgelehnt_getrennt"] - sw_vorher[team]["abgelehnt_getrennt"]
            if abgelehnt != soll:
                grund.append(f"Team {team} (ohne KNX): «abgelehnt_getrennt» +{abgelehnt} statt +{soll}")
    return ("bestanden" if not grund else "nicht_bestanden"), grund


def rueckmeldung_bewerten(meldungen, schritt_def, knx_teams):
    """
    meldungen: MQTT-Meldungen des Beobachters im Schrittfenster ({"topic", "payload"}). Zulässig sind nur die vom
    Werkzeug selbst gesendeten Topics des Schritts und je erwarteter Rückmeldung (nur Teams mit laufender
    KNX-Bridge) genau eine Status-Meldung mit dem erwarteten Wert. → (ok, Gründe)
    """
    eigene = {topics.set_topic(t, rel, BASIS) for t, rel, _ in schritt_def["senden"]} | set(schritt_def.get("roh", []))
    soll = collections.Counter((topics.status_topic(t, rel, BASIS), w)
                               for t, rel, w in schritt_def.get("rueckmeldung", []) if t in knx_teams)
    ist = collections.Counter((m["topic"], m["payload"]) for m in meldungen if m["topic"] not in eigene)
    grund = []
    if ist != soll:
        grund.append(f"Rückmeldungen {sorted(ist.items())} statt {sorted(soll.items())}")
    return not grund, grund


def pruefsummen():
    return {rel: hashlib.sha256((PROJEKT / rel).read_bytes()).hexdigest() for rel in PRUEFSUMMEN}


def port_1883_belegt():
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex((HOST, PORT)) == 0


def udp_3671_aus_netstat(text):
    return any(re.match(r"^\s*UDP\s+\S+:3671\s", z) for z in text.splitlines())


def knx_virtual_lauscht():
    try:
        ausgabe = subprocess.run(["netstat", "-ano", "-p", "UDP"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    return udp_3671_aus_netstat(ausgabe)


# ---------------- Selbsttest (offline, keine Verbindungen) ----------------
def selbsttest():
    ZUSTAND["selbsttest"] = True
    fehler = []

    def soll(bedingung, text):
        if not bedingung:
            fehler.append(text)

    # Befehle
    soll(befehl_zerlegen("schritt T1_TEAM1_BUERO_ON") == ("schritt", ["T1_TEAM1_BUERO_ON"]), "schritt gültig")
    soll(befehl_zerlegen("schritt T9_BELIEBIG")[0] is None, "unbekannter Schritt abgewiesen")
    soll(befehl_zerlegen("set Licht/Buero/SCHALTEN ON")[0] is None, "freies set abgewiesen")
    soll(befehl_zerlegen("bridge_starten 2 ohne_knx") == ("bridge_starten", ["2", "ohne_knx"]), "ohne_knx")
    soll(befehl_zerlegen("bridge_starten 3")[0] is None, "Team 3 abgewiesen")
    soll(befehl_zerlegen("bridge_starten 2 mit_knx")[0] is None, "falscher Zusatz abgewiesen")
    soll(befehl_zerlegen("merke G0 Ausgangslage bestätigt") == ("merke", ["G0 Ausgangslage bestätigt"]), "merke")
    soll(befehl_zerlegen("schliessen extra")[0] is None, "schliessen ohne Argumente")
    # Positivliste: nur 1.001-GA des V3-Materials, je Team nur eigene GA
    material = {t: ie.importiere_datei(V3[t], erwartetes_team=t) for t in TEAMS}
    sendend = {t: {(z.topic, z.gruppenadresse) for z in material[t].zuordnungen if z.mqtt_zu_knx} for t in TEAMS}
    for name, s in SCHRITTE.items():
        for (team, rel, wert), (t2, ga, roh) in zip(s["senden"], s["erwartet"]):
            soll(team == t2 and (rel, ga) in sendend[team] and ROH[wert] == roh, f"{name}: passt zum V3-Material")
    soll({z.dpt for t in TEAMS for z in material[t].zuordnungen} == {"1.001"}, "nur DPT 1.001")
    for t in SCHRITTE["T2_FREMDE_TOPICS"]["roh"]:
        eigen = {topics.set_topic(team, rel, BASIS) for team in TEAMS for rel, _ in sendend[team]}
        soll(t not in eigen, f"T2: {t} ist kein eigenes …/set-Topic")
    # Sendewächter: ohne Schritt gesperrt; Schritt erlaubt genau die erwarteten Telegramme einmal
    waechter_oeffnen([])
    soll(waechter_pruefen(1, "0/0/1", 1)[0] is False, "ohne Schritt gesperrt")
    waechter_oeffnen(SCHRITTE["T4_GLEICHZEITIG"]["erwartet"])
    soll(waechter_pruefen(2, "0/0/1", 1)[0] is False, "falscher Rohwert gesperrt")
    soll(waechter_pruefen(1, "0/0/1", 1)[0] is True, "erwartet 1 erlaubt")
    soll(waechter_pruefen(1, "0/0/1", 1)[0] is False, "nur einmal")
    soll(waechter_pruefen(2, "0/0/1", 0)[0] is True, "erwartet 2 erlaubt")
    soll(waechter_pruefen(None, "0/0/1", 0)[0] is False, "unbekannte Bridge gesperrt")
    soll(not waechter_schliessen(), "nichts offen")
    waechter_oeffnen(SCHRITTE["T1_TEAM2_FLUR_ON"]["erwartet"])
    soll(dict(waechter_schliessen()) == {(2, "0/0/3", 1): 1}, "Rest bei nicht gesendetem Telegramm")

    class FakeXknx:
        pass
    x = FakeXknx()
    XKNX_TEAM[id(x)] = 1
    telegramm = type("T", (), {"destination_address": "0/0/5",
                               "payload": type("P", (), {"value": DPTBinary(1)})()})()
    try:
        asyncio.run(waechter(x, telegramm))
        fehler.append("Wächter liess 0/0/5 durch")
    except CommunicationError:
        pass
    soll(WAECHTER["verweigert"][-1][1:] == (1, "0/0/5", 1), "verweigerter Versuch protokolliert")
    # G1
    soll(g1_bewerten([(0.5, True, False), (12.0, True, True)]) == "bestanden", "G1 bestanden")
    soll(g1_bewerten([(0.5, True, False), (60.5, True, False)]) == "frist_abgelaufen", "G1 Frist")
    soll(g1_bewerten([(0.5, True, False), (3.0, False, False)]) == "bridge1_verloren", "G1 Bridge 1 verloren")
    soll(g1_bewerten([(3.0, False, True)]) == "bridge1_verloren", "G1: Verlust von Bridge 1 geht vor")
    soll(g1_bewerten([(0.5, True, False)]) == "offen", "G1 offen")
    soll(g1_bewerten([(60.0, True, True)]) == "bestanden", "G1 genau an der Frist")
    # Schrittbewertung
    sw0 = {1: {"eingegangen": 3}, 2: {"eingegangen": 5}}
    soll(schritt_bewerten([(1, "0/0/1", 1)], [(1, "0/0/1", 1)], sw0,
                          {1: {"eingegangen": 4}, 2: {"eingegangen": 5}})[0] == "bestanden", "Schritt bestanden")
    soll(schritt_bewerten([(1, "0/0/1", 1)], [(1, "0/0/1", 1)], sw0,
                          {1: {"eingegangen": 4}, 2: {"eingegangen": 6}})[0] == "nicht_bestanden", "fremd eingegangen")
    soll(schritt_bewerten([], [(1, "0/0/1", 1)], sw0, sw0)[0] == "nicht_bestanden", "unerwartetes Telegramm")
    pb0 = {1: collections.Counter(eingegangen=3), 2: collections.Counter(eingegangen=5, abgelehnt_getrennt=1)}
    pb1 = {1: collections.Counter(eingegangen=4), 2: collections.Counter(eingegangen=6, abgelehnt_getrennt=2)}
    t4 = SCHRITTE["T4_GLEICHZEITIG"]["erwartet"]
    soll(schritt_bewerten(t4, [(1, "0/0/1", 1)], pb0, pb1, ohne_knx={2})[0] == "bestanden", "P-B1 T4 bestanden")
    soll(schritt_bewerten(t4, [(1, "0/0/1", 1)], pb0, pb1)[0] == "nicht_bestanden", "ohne P-B1 fehlt Telegramm")
    pb1[2]["abgelehnt_getrennt"] = 1
    soll(schritt_bewerten(t4, [(1, "0/0/1", 1)], pb0, pb1, ohne_knx={2})[0] == "nicht_bestanden",
         "P-B1 ohne Ablehnung")
    # --einzeln: laufend, Rückmeldungen, pause
    soll(schritt_bewerten([(1, "0/0/1", 1)], [(1, "0/0/1", 1)], sw0, {1: {"eingegangen": 4}, 2: {"eingegangen": 5}},
                          laufend={1})[0] == "bestanden", "einzeln Team 1")
    soll(schritt_bewerten([(1, "0/0/1", 1)], [(1, "0/0/1", 1)], sw0, {1: {"eingegangen": 4}, 2: {"eingegangen": 6}},
                          laufend={1})[0] == "nicht_bestanden", "einzeln: Eingang beim nicht laufenden Team")
    t4m = SCHRITTE["T4_NUR_MQTT"]["erwartet"]
    q0 = {1: collections.Counter(), 2: collections.Counter()}
    q1 = {1: collections.Counter(), 2: collections.Counter(eingegangen=1, abgelehnt_getrennt=1)}
    soll(schritt_bewerten(t4m, [], q0, q1, ohne_knx={2}, laufend={2})[0] == "bestanden", "T4 nur MQTT bestanden")
    soll(schritt_bewerten(t4m, [(2, "0/0/1", 0)], q0, q1, ohne_knx={2}, laufend={2})[0] == "nicht_bestanden",
         "T4 nur MQTT: Telegramm unzulässig")
    s1 = SCHRITTE["T1_TEAM1_BUERO_ON"]
    st1 = topics.status_topic(1, BUERO[1], BASIS)
    set1 = topics.set_topic(1, BUERO[1], BASIS)
    soll(rueckmeldung_bewerten([{"topic": set1, "payload": "ON"}, {"topic": st1, "payload": "ON"}], s1, {1})[0],
         "Rückmeldung ok")
    soll(not rueckmeldung_bewerten([{"topic": st1, "payload": "ON"}] * 2, s1, {1})[0], "doppelte Rückmeldung")
    soll(not rueckmeldung_bewerten([], s1, {1})[0], "fehlende Rückmeldung")
    soll(not rueckmeldung_bewerten([{"topic": st1, "payload": "OFF"}], s1, {1})[0], "falscher Wert")
    soll(not rueckmeldung_bewerten([{"topic": st1, "payload": "ON"},
                                    {"topic": topics.status_topic(2, BUERO[2], BASIS), "payload": "ON"}], s1, {1})[0],
         "Rückmeldung beim anderen Team")
    soll(rueckmeldung_bewerten([{"topic": topics.set_topic(2, BUERO[2], BASIS), "payload": "OFF"},
                                {"topic": set1, "payload": "ON"}], SCHRITTE["T4_NUR_MQTT"], set())[0], "T4 nur MQTT")
    soll(befehl_zerlegen("pause 10") == ("pause", ["10"]), "pause")
    soll(befehl_zerlegen("pause 0")[0] is None and befehl_zerlegen("pause x")[0] is None, "pause ungültig")
    # Prüfsummen, netstat
    soll(pruefsummen() == PRUEFSUMMEN, "Prüfsummen ETS und Originale")
    soll(udp_3671_aus_netstat("  UDP    0.0.0.0:3671           *:*                    4711"), "netstat 3671")
    soll(not udp_3671_aus_netstat("  UDP    0.0.0.0:36710          *:*                    4711"), "netstat 36710")
    ZUSTAND["selbsttest"] = False
    WAECHTER["verweigert"].clear()
    for f in fehler:
        print("SELBSTTEST FEHLER:", f)
    print("SELBSTTEST", "OK" if not fehler else f"FEHLER ({len(fehler)})")
    return not fehler


class XknxWarnung(logging.Handler):
    """--einzeln: jede xknx-Meldung ab WARNING wird protokolliert und beendet den Lauf (Tunnelzustand unklar)."""

    def emit(self, record):
        schreiben("xknx_warnung", logger=record.name, stufe=record.levelname, text=record.getMessage())
        if ZUSTAND.get("lesephase") and record.pathname.replace("\\", "/").endswith("core/value_reader.py"):
            return                                         # Lese-Timeout: als «keine Antwort» bewertet
        if ZUSTAND.get("t5_phase") in ("unterbruch", "wieder"):
            return                                         # T5: erwarteter Ausfall, nur protokolliert
        abbrechen("xknx-Warnung (Tunnelzustand unklar)", text=record.getMessage())


async def knx_lesen():
    """--einzeln, Vorprüfung: ein einziger Tunnel, nur GroupValueRead auf LESE_GA, danach sauber trennen."""
    from xknx.core.value_reader import ValueReader
    from xknx.telegram.address import GroupAddress
    x = kk.standard_xknx(KNX_HOST, KNX_PORT)
    XKNX_OBJEKT["lesen"] = x
    t0 = time.monotonic()
    try:
        await asyncio.wait_for(x.start(), G1_FRIST_S)
    except (Exception, asyncio.TimeoutError) as e:             # noqa: BLE001
        schreiben("lesen", text="Tunnel nicht aufgebaut", fehler=repr(e), dauer_s=round(time.monotonic() - t0, 2))
        return None
    schreiben("lesen", text="Tunnel verbunden", dauer_s=round(time.monotonic() - t0, 2), tunnel=tunnel_info("lesen"))
    werte = {}
    try:
        for ga in LESE_GA:
            antwort = await ValueReader(x, GroupAddress(ga), timeout_in_seconds=3.0).read()
            if antwort is None:
                werte[ga] = None
                schreiben("lesen", ga=ga, text="keine Antwort innert 3 s")
            else:
                nutz = antwort.payload.value
                roh = int(nutz.value) if isinstance(nutz, DPTBinary) else repr(nutz)
                werte[ga] = roh
                schreiben("lesen", ga=ga, roh=roh, quelle=str(antwort.source_address),
                          art=type(antwort.payload).__name__)
    finally:
        t1 = time.monotonic()
        await x.stop()
        schreiben("lesen", text="Tunnel getrennt", dauer_s=round(time.monotonic() - t1, 2), tunnel=tunnel_info("lesen"))
    return werte


# ---------------- Lauf (nur mit --lauf) ----------------
def lauf():
    import paho.mqtt.client as mqtt
    from paho.mqtt.enums import CallbackAPIVersion

    class Client:
        def __init__(self, name, abo=None):
            self.meldungen, self.verbunden, self.name = [], threading.Event(), name
            self.c = mqtt.Client(CallbackAPIVersion.VERSION2, client_id=f"ap77-{name}")

            def bei_verbindung(c, u, f, rc, p=None):
                if getattr(rc, "is_failure", False):
                    return
                if abo:
                    c.subscribe(abo, qos=1)
                self.verbunden.set()
                schreiben("client", client=name, text="verbunden")

            def bei_trennung(c, u, f, rc, p=None):
                self.verbunden.clear()
                schreiben("client", client=name, text=f"getrennt: {rc}")

            def bei_nachricht(c, u, n):
                m = {"topic": n.topic, "payload": n.payload.decode("utf-8", "replace"), "retain": bool(n.retain)}
                self.meldungen.append(m)
                schreiben("mqtt", client=name, **m)
            self.c.on_connect, self.c.on_disconnect, self.c.on_message = bei_verbindung, bei_trennung, bei_nachricht
            self.c.reconnect_delay_set(min_delay=1, max_delay=2)
            self.c.connect(HOST, PORT, keepalive=30)
            self.c.loop_start()
            if not self.verbunden.wait(5):
                raise RuntimeError(f"{name} nicht verbunden")

        def senden(self, topic, payload, retain=False):
            self.c.publish(topic, payload, qos=1, retain=retain).wait_for_publish(5)
            schreiben("gesendet_mqtt", topic=topic, payload=payload, retain=retain)

        def beenden(self):
            self.c.disconnect()
            self.c.loop_stop()

    class Broker:
        def __init__(self):
            self.prozess, self.nr = None, 0

        def starten(self):
            if port_1883_belegt():
                raise RuntimeError("127.0.0.1:1883 ist belegt")
            self.nr += 1
            konf_datei, log_datei = AUS / f"mosquitto_{self.nr}.conf", AUS / f"mosquitto_{self.nr}.log"
            konf_datei.write_text(f"listener {PORT} {HOST}\nallow_anonymous true\npersistence false\n"
                                  f"log_dest file {log_datei.as_posix()}\nlog_type all\nlog_timestamp true\n"
                                  "connection_messages true\n", encoding="utf-8")
            self.prozess = subprocess.Popen([MOSQUITTO, "-c", str(konf_datei)], stdout=subprocess.DEVNULL,
                                            stderr=subprocess.DEVNULL,
                                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            ende = time.monotonic() + 10
            while time.monotonic() < ende and not port_1883_belegt():
                time.sleep(0.05)
            schreiben("broker", text="gestartet", instanz=self.nr, pid=self.prozess.pid)

        def beenden(self):
            if self.prozess is not None and self.prozess.poll() is None:
                self.prozess.terminate()
                self.prozess.wait(10)
                schreiben("broker", text="abrupt beendet", instanz=self.nr)

    stamm = AUS / "teams"
    ordner = {t: stamm / topics.team_segment(t) for t in TEAMS}
    bridges, protokoll_nr, sperren = {}, {t: 0 for t in TEAMS}, {}
    erledigt, broker, beob, sender, ohne_knx_teams = set(), Broker(), None, None, set()

    tunnel_basis = {}

    def bridge_starten(team, ohne_knx=False):
        if EINZELN_MODUS and not ohne_knx and any(t not in ohne_knx_teams for t in bridges):
            schreiben("verweigert", befehl="bridge_starten", team=team, grund="bereits ein KNX-Tunnel aktiv")
            return
        geladen = einstellungen.lade_einstellungen(einstellungen.pfad_bridge_json(team, ordner[team]),
                                                   erwartetes_team=team)
        b = Bridge(geladen.konfiguration, ordner[team], hinweise=geladen.hinweise,
                   xknx_fabrik=fabrik(team, ohne_knx))
        b.starten()
        bridges[team] = b
        (ohne_knx_teams.add if ohne_knx else ohne_knx_teams.discard)(team)
        schreiben("bridge", team=team, text="gestartet", ohne_knx=ohne_knx,
                  client_id=topics.bridge_client_id(team, BASIS))
        if EINZELN_MODUS and not ohne_knx:
            t0 = time.monotonic()
            if not warten_bis(lambda: b.knx.verbunden, G1_FRIST_S):
                abbrechen(f"Bridge {team}: KNX Virtual nimmt innert 60 s keinen Tunnel an (keine Wiederholung)",
                          versuche=b.knx.versuche)
                return
            dauer = round(time.monotonic() - t0, 2)
            time.sleep(3.0)                                # Stabilität vor dem ersten Schritt
            tunnel_basis[team] = (b.knx.verbindungen, (tunnel_info(team) or {}).get("kanal"))
            schreiben("tunnel", team=team, text="verbunden", dauer_s=dauer, tunnel=tunnel_info(team),
                      verbindungen=b.knx.verbindungen, versuche=b.knx.versuche, stabil_3s=b.knx.verbunden)
            tunnel_pruefen(team)

    def tunnel_pruefen(team):
        """--einzeln: Tunnel der laufenden KNX-Bridge muss verbunden sein, ohne Neuverbindung und Kanalwechsel."""
        b = bridges.get(team)
        if not EINZELN_MODUS or b is None or team in ohne_knx_teams or team not in tunnel_basis:
            return True
        if ZUSTAND.get("t5_phase") in ("unterbruch", "wieder"):
            return True
        ist = (b.knx.verbindungen, (tunnel_info(team) or {}).get("kanal"))
        if not b.knx.verbunden or ist != tunnel_basis[team]:
            abbrechen(f"Bridge {team}: Tunnel unerwartet verloren oder Kanal/Verbindung geändert",
                      basis=tunnel_basis[team], ist=ist, verbunden=b.knx.verbunden, tunnel=tunnel_info(team))
            return False
        return True

    def bridge_stoppen(team):
        b = bridges.pop(team, None)
        if b is not None:
            protokoll_sichern(team, b)
            vorher = tunnel_info(team) if team not in ohne_knx_teams else None
            t0 = time.monotonic()
            e = b.beenden()
            schreiben("bridge", team=team, text="beendet", ok=e.ok, fehler=list(e.fehler),
                      dauer_s=round(time.monotonic() - t0, 2), tunnel_vorher=vorher,
                      tunnel_nachher=tunnel_info(team) if vorher else None, knx_verbunden=b.knx.verbunden)
            tunnel_basis.pop(team, None)
            if EINZELN_MODUS and vorher and (not e.ok or b.knx.verbunden):
                abbrechen(f"Bridge {team}: Tunnelabbau nicht sauber", ok=e.ok, fehler=list(e.fehler))

    def protokoll_sichern(team, b):
        for e in b.vermittler.abbild().protokoll:
            if e.nr > protokoll_nr[team]:
                protokoll_nr[team] = e.nr
                schreiben("diagnose", team=team, nr=e.nr, stufe=e.stufe, quelle=e.quelle, text=e.text)

    def zaehler():
        return {t: (bridges[t]._in_schleife(lambda b=bridges[t]: dict(b.sendewerk.zaehler)) if t in bridges
                    else collections.defaultdict(int)) for t in TEAMS}

    def schnappschuss():
        for t, b in list(bridges.items()):
            protokoll_sichern(t, b)
            schreiben("zustand", team=t, tunnel=tunnel_info(t), knx=b.knx.verbunden, mqtt=b.mqtt.ist_verbunden, knx_versuche=b.knx.versuche,
                      knx_verbindungen=b.knx.verbindungen, sendewerk=b._in_schleife(lambda b=b: dict(b.sendewerk.zaehler)))

    def warten_bis(bedingung, frist):
        ende = time.monotonic() + frist
        while time.monotonic() < ende:
            if bedingung():
                return True
            time.sleep(0.1)
        return bedingung()

    def g1():
        bridge_starten(1)
        if not warten_bis(lambda: bridges[1].knx.verbunden, G1_FRIST_S):
            abbrechen("G1: Bridge 1 innert 60 s nicht mit KNX Virtual verbunden")
            return None
        for versuch in range(1, G1_VERSUCHE + 1):
            start, proben = time.monotonic(), []
            bridge_starten(2)
            ergebnis = "offen"
            while ergebnis == "offen":
                proben.append((time.monotonic() - start, bridges[1].knx.verbunden, bridges[2].knx.verbunden))
                ergebnis = g1_bewerten(proben)
                time.sleep(0.1)
            schreiben("G1", versuch=versuch, ergebnis=ergebnis, dauer_s=round(proben[-1][0], 2))
            if ergebnis == "bestanden":
                return "parallel"
            bridge_stoppen(2)
            if not warten_bis(lambda: bridges[1].knx.verbunden, G1_FRIST_S):
                abbrechen("G1: Bridge 1 nach dem Stopp von Bridge 2 nicht wieder verbunden")
                return None
            if versuch < G1_VERSUCHE:
                schreiben("G1", text=f"Pause {G1_PAUSE_S:.0f} s vor dem zweiten Versuch")
                time.sleep(G1_PAUSE_S)
        bridge_starten(2, ohne_knx=True)
        schreiben("G1", text="Plan B (P-B1): Bridge 2 ohne KNX-Verbindung parallel zu Bridge 1")
        return "P-B1"

    def schritt(name):
        if name in erledigt:
            schreiben("verweigert", befehl="schritt", schritt=name, grund="bereits ausgeführt")
            return
        erledigt.add(name)
        s = SCHRITTE[name]
        if name == "G0_BUERO_AUS" and AUSGANG.get("buero") != 1:
            schreiben("schritt", schritt=name, text="übersprungen: Büro gelesen nicht EIN", ausgang=AUSGANG)
            return
        knx_teams = {t for t in bridges if t not in ohne_knx_teams}
        for t in knx_teams:
            if not tunnel_pruefen(t):
                return
        fehlende = sorted(s.get("benoetigt", {t for t, _, _ in s["senden"]}) - set(bridges))
        if fehlende:
            schreiben("verweigert", befehl="schritt", schritt=name, grund=f"Bridge(s) {fehlende} läuft nicht")
            return
        vorher, start_erlaubt, start_mqtt = zaehler(), len(WAECHTER["erlaubt"]), len(beob.meldungen)
        waechter_oeffnen(s["erwartet"])
        schreiben("schritt", schritt=name, text="Beginn", erwartet=s["erwartet"])
        for topic in s.get("roh", []):
            sender.senden(topic, "ON")
        if s["gleichzeitig"]:
            sperre = threading.Barrier(len(s["senden"]))

            def senden(team, rel, wert):
                sperre.wait(5)
                sender_eigen[team].senden(topics.set_topic(team, rel, BASIS), wert)
            sender_eigen = {t: Client(f"sender{t}") for t, _, _ in s["senden"]}
            threads = [threading.Thread(target=senden, args=a) for a in s["senden"]]
            for th in threads:
                th.start()
            for th in threads:
                th.join(10)
            for c in sender_eigen.values():
                c.beenden()
        else:
            for team, rel, wert in s["senden"]:
                sender.senden(topics.set_topic(team, rel, BASIS), wert)
        time.sleep(2.0)                                   # Bestätigung, Status und Ruhezeit
        rest = waechter_schliessen()
        gesendet = [(t, ga, roh) for _, t, ga, roh in WAECHTER["erlaubt"][start_erlaubt:]]
        if EINZELN_MODUS:
            ergebnis, grund = schritt_bewerten(s["erwartet"], gesendet, vorher, zaehler(),
                                               ohne_knx=frozenset(ohne_knx_teams & set(bridges)),
                                               laufend=frozenset(bridges))
            fenster = beob.meldungen[start_mqtt:]
            ok_r, grund_r = rueckmeldung_bewerten(fenster, s, knx_teams)
            if not ok_r:
                ergebnis, grund = "nicht_bestanden", grund + grund_r
            tunnel_ok = all(tunnel_pruefen(t) for t in knx_teams)
            if not tunnel_ok:
                ergebnis, grund = "nicht_bestanden", grund + ["Tunnel verloren oder geändert"]
        else:
            ergebnis, grund = schritt_bewerten(s["erwartet"], gesendet, vorher, zaehler(),
                                               ohne_knx=frozenset(ohne_knx_teams & set(bridges)))
            fenster = None
        schreiben("schritt", schritt=name, text="Ende", ergebnis=ergebnis, grund=grund, gesendet=gesendet,
                  nicht_gesendet=[list(k) for k in rest.elements()], mqtt_fenster=fenster,
                  zaehler={t: dict(z) for t, z in zaehler().items() if t in bridges},
                  tunnel={t: tunnel_info(t) for t in knx_teams})
        print(f"{name}: {ergebnis} {grund}", flush=True)
        if EINZELN_MODUS and ergebnis != "bestanden":
            abbrechen(f"Schritt {name} nicht bestanden: keine Wiederholung", grund=grund)

    def zweitstart(team):
        start = time.monotonic()
        laufend = bridges.get(team)
        vorher = (zaehler()[team], laufend.knx.verbunden, laufend.mqtt.ist_verbunden) if laufend else None
        try:
            r = subprocess.run([sys.executable, "-B", "-m", "bridge", "--team", str(team), "--konfig", str(stamm)],
                               cwd=PROJEKT / "src", capture_output=True, text=True, encoding="utf-8", errors="replace", env=KIND_ENV, timeout=30,
                               stdin=subprocess.DEVNULL)
            time.sleep(1.0)
            nachher = (zaehler()[team], laufend.knx.verbunden, laufend.mqtt.ist_verbunden) if laufend else None
            abgewiesen = r.returncode == 2 and "läuft bereits" in r.stderr
            unbeeinflusst = laufend is not None and bridges.get(team) is laufend and vorher == nachher
            schreiben("zweitstart", team=team, exit=r.returncode, dauer_s=round(time.monotonic() - start, 2),
                      meldung=r.stderr.strip()[-300:], erste_instanz_vorher=vorher, erste_instanz_nachher=nachher,
                      ergebnis="bestanden" if abgewiesen and unbeeinflusst else "nicht_bestanden")
        except subprocess.TimeoutExpired:
            abbrechen("T6: zweiter Start nicht innert 30 s abgewiesen (Prozess beendet)", team=team)

    def t5():
        """T5 KNX-Unterbruch mit Bedienung: nur Bridge 2, ein Tunnel, Sendewächter durchgehend geschlossen."""
        waechter_oeffnen([])
        bridge_starten(2)
        if ZUSTAND["abbruch"] is not None:
            return 1
        b = bridges[2]
        status2 = set(STATUS_TOPICS_T5) - {topics.online_topic(2, "bridge", BASIS)}

        def beobachten(dauer):
            ende = time.monotonic() + dauer
            letzter = 0.0
            while time.monotonic() < ende and ZUSTAND["abbruch"] is None:
                tunnel_pruefen(2)
                if time.monotonic() - letzter >= 1.0:
                    schnappschuss()
                    letzter = time.monotonic()
                time.sleep(0.2)

        beobachten(10.0)
        if ZUSTAND["abbruch"] is not None:
            return 1
        z0 = zaehler()[2]
        schreiben("t5_ausgangslage", tunnel=tunnel_info(2), knx=b.knx.verbunden, mqtt=b.mqtt.ist_verbunden,
                  verbindungen=b.knx.verbindungen, versuche=b.knx.versuche, sendewerk=dict(z0),
                  online=[m for m in beob.meldungen if m["topic"] == topics.online_topic(2, "bridge", BASIS)])
        print("BEREIT_UNTERBRUCH", flush=True)

        # ---- Phase Unterbruch: warten auf Beenden von KNX Virtual und Erkennung ----
        ZUSTAND["t5_phase"] = "unterbruch"
        t_start, t_weg, t_erkannt, letzter, start_mqtt = time.monotonic(), None, None, 0.0, len(beob.meldungen)
        while ZUSTAND["abbruch"] is None:
            jetzt = time.monotonic()
            if t_weg is None and knx_virtual_lauscht() is False:
                t_weg = jetzt
                schreiben("t5", text="UDP-Endpunkt 3671 verschwunden")
                print("ENDPUNKT_WEG", flush=True)
            if not b.knx.verbunden:
                t_erkannt = jetzt
                schreiben("t5", text="KNX-Ausfall von der Bridge erkannt", erkennung_ab_endpunkt_s=
                          round(t_erkannt - t_weg, 2) if t_weg else None, verbindungen=b.knx.verbindungen,
                          mqtt=b.mqtt.ist_verbunden, sendewerk=dict(zaehler()[2]))
                print("AUSFALL_ERKANNT", flush=True)
                break
            if jetzt - t_start > T5_FRIST_S:
                abbrechen("T5: kein KNX-Ausfall innert 20 min erkannt")
                return 1
            if jetzt - letzter >= 1.0:
                schnappschuss()
                letzter = jetzt
            time.sleep(0.5)
        if ZUSTAND["abbruch"] is not None:
            return 1
        beobachten(3.0)
        if b.knx.verbunden or knx_virtual_lauscht() is not False:
            abbrechen("T5: Zustand vor dem Befehl unklar (KNX wieder verbunden oder Endpunkt vorhanden)",
                      knx=b.knx.verbunden)
            return 1
        # ---- Befehl während des Ausfalls (Wächter geschlossen: kein Sendeversuch zulässig) ----
        vorher, n_erlaubt, n_verw, start_b = zaehler()[2], len(WAECHTER["erlaubt"]), len(WAECHTER["verweigert"]), \
            len(beob.meldungen)
        set2 = topics.set_topic(2, BUERO[2], BASIS)
        schreiben("t5", text="Befehl während des Ausfalls", topic=set2, payload="ON")
        sender.senden(set2, "ON")
        beobachten(3.0)
        nachher = zaehler()[2]
        delta = {k: nachher.get(k, 0) - vorher.get(k, 0) for k in set(nachher) | set(vorher)}
        fenster = beob.meldungen[start_b:]
        grund = []
        if delta.get("eingegangen") != 1 or delta.get("abgelehnt_getrennt") != 1:
            grund.append("eingegangen/abgelehnt_getrennt nicht je +1")
        if any(delta.get(k, 0) for k in ("angenommen", "ausgefuehrt", "sendefehler")):
            grund.append("Befehl angenommen oder ausgeführt")
        if len(WAECHTER["erlaubt"]) != n_erlaubt or len(WAECHTER["verweigert"]) != n_verw:
            grund.append("KNX-Sendeversuch")
        if [m for m in fenster if m["topic"] != set2]:
            grund.append("weitere MQTT-Meldungen")
        schreiben("t5_befehl", ergebnis="bestanden" if not grund else "nicht_bestanden", grund=grund,
                  delta={k: v for k, v in delta.items() if v}, mqtt_fenster=fenster)
        if grund:
            abbrechen("T5: Befehl während des Ausfalls nicht wie erwartet behandelt", grund=grund)
            return 1
        print("BEREIT_WIEDERHERSTELLUNG", flush=True)

        # ---- Phase Wiederherstellung ----
        ZUSTAND["t5_phase"] = "wieder"
        nach_befehl = zaehler()[2]
        t_start, t_da, letzter = time.monotonic(), None, 0.0
        while ZUSTAND["abbruch"] is None:
            jetzt = time.monotonic()
            if t_da is None and knx_virtual_lauscht() is True:
                t_da = jetzt
                schreiben("t5", text="UDP-Endpunkt 3671 wieder vorhanden")
                print("ENDPUNKT_DA", flush=True)
            if b.knx.verbunden:
                schreiben("t5", text="KNX wieder verbunden (ohne Neustart der Bridge)",
                          ab_endpunkt_s=round(jetzt - t_da, 2) if t_da else None, verbindungen=b.knx.verbindungen,
                          versuche=b.knx.versuche, tunnel=tunnel_info(2), mqtt=b.mqtt.ist_verbunden)
                print("WIEDER_VERBUNDEN", flush=True)
                break
            if jetzt - t_start > T5_FRIST_S:
                abbrechen("T5: keine Wiederverbindung innert 20 min")
                return 1
            if jetzt - letzter >= 1.0:
                schnappschuss()
                letzter = jetzt
            time.sleep(0.25)
        if ZUSTAND["abbruch"] is not None:
            return 1
        time.sleep(3.0)
        tunnel_basis[2] = (b.knx.verbindungen, (tunnel_info(2) or {}).get("kanal"))
        ZUSTAND["t5_phase"] = "nach"
        start_n = len(beob.meldungen)
        beobachten(60.0)                                   # Replay-Beobachtung im selben Prozess
        ende = zaehler()[2]
        delta = {k: ende.get(k, 0) - nach_befehl.get(k, 0) for k in set(ende) | set(nach_befehl)}
        fenster = beob.meldungen[start_n:]
        grund = []
        if any(delta.get(k, 0) for k in ("eingegangen", "angenommen", "ausgefuehrt", "sendefehler")):
            grund.append("Sendewerk-Zähler verändert")
        if len(WAECHTER["erlaubt"]) != n_erlaubt or len(WAECHTER["verweigert"]) != n_verw:
            grund.append("KNX-Sendeversuch nach der Wiederverbindung")
        if [m for m in fenster if m["topic"] in status2 or m["topic"].endswith("/set")]:
            grund.append("Status- oder Befehlsmeldung nach der Wiederverbindung")
        schreiben("t5_wiederanlauf", ergebnis="bestanden" if not grund and ZUSTAND["abbruch"] is None
                  else "nicht_bestanden", grund=grund, delta={k: v for k, v in delta.items() if v},
                  mqtt_fenster=fenster, knx=b.knx.verbunden, mqtt=b.mqtt.ist_verbunden, tunnel=tunnel_info(2),
                  verbindungen=b.knx.verbindungen, waechter_erlaubt=len(WAECHTER["erlaubt"]),
                  waechter_verweigert=len(WAECHTER["verweigert"]))
        print("T5_ENDE", flush=True)
        return 0 if ZUSTAND["abbruch"] is None else 1

    # ---- V: Vorprüfung ----
    AUS.mkdir(parents=True, exist_ok=True)
    summen = pruefsummen()
    schreiben("vorpruefung", pruefsummen_ok=summen == PRUEFSUMMEN, port_1883_belegt=port_1883_belegt(),
              knx_virtual=knx_virtual_lauscht())
    if summen != PRUEFSUMMEN or port_1883_belegt() or ("--ohne-knx" not in OPTIONEN and knx_virtual_lauscht() is not True):
        abbrechen("Vorprüfung nicht bestanden (Prüfsummen, Port 1883 oder KNX Virtual)")
        return 1
    BEFEHLE.touch()
    gelesen = len(BEFEHLE.read_text(encoding="utf-8").splitlines())
    if EINZELN_MODUS and "--ausgang-aus-bestaetigt" in OPTIONEN:
        # Lesen nicht möglich (Lauf 6): Ausgangszustand vom Benutzer per Sichtprüfung bestätigt, kein Lese-Tunnel
        AUSGANG.update(werte=None, buero=0, quelle="Benutzer: Sichtprüfung KNX Virtual, Büro und Flur AUS")
        schreiben("ausgangszustand", **AUSGANG)
    elif EINZELN_MODUS and not T5_MODUS:
        ZUSTAND["lesephase"] = True
        try:
            werte = asyncio.run(knx_lesen())
        finally:
            ZUSTAND["lesephase"] = False
        if ZUSTAND["abbruch"] is not None:
            return 1
        if werte is None:
            abbrechen("Vorprüfung: KNX Virtual nimmt keinen Tunnel an")
            return 1
        buero = {werte.get("0/0/1"), werte.get("0/0/2")} - {None}
        AUSGANG.update(werte=werte, buero=buero.pop() if len(buero) == 1 else None)
        schreiben("ausgangszustand", **AUSGANG)
        if AUSGANG["buero"] not in (0, 1):
            abbrechen("Ausgangszustand Büro nicht eindeutig: keine Telegramme", werte=werte)
            return 1
        time.sleep(5.0)                                    # Tunnelplatz freigeben, bevor Bridge 1 verbindet
    try:
        broker.starten()
        # ---- E: Einrichtung mit dem echten --einrichten (S1) ----
        for t in ((2,) if T5_MODUS else TEAMS):
            r = subprocess.run([sys.executable, "-B", "-m", "bridge", "--einrichten", "--team", str(t), "--broker", HOST,
                                "--knx", KNX_HOST, "--konfig", str(stamm)], cwd=PROJEKT / "src", capture_output=True,
                               text=True, encoding="utf-8", errors="replace", env=KIND_ENV, timeout=30, stdin=subprocess.DEVNULL)
            schreiben("einrichten", team=t, exit=r.returncode, meldung=r.stderr.strip()[-300:])
            if r.returncode != 0:
                abbrechen("Einrichtung fehlgeschlagen", team=t)
                return 1
            leer = mapping.MappingKonfiguration(name="leer", team=t)
            ak = AktiveKonfiguration(einstellungen.pfad_aktive_konfig(t, ordner[t]), t,
                                     MappingEngine(EngineTabelle.aus_konfiguration(leer)))
            u = ak.uebernehmen(V3[t])
            schreiben("mapping", team=t, ok=u.ok, name=getattr(u, "name", None), fehler=getattr(u, "fehler", None))
            if not u.ok:
                abbrechen("Mapping-Übernahme fehlgeschlagen", team=t)
                return 1
            sperren[t] = einstieg.instanz_sperren(t, ordner[t])     # wie python -m bridge (S2)
        beob = Client("beobachter", abo=f"{BASIS}/#")
        sender = Client("sender")
        # ---- G1 bzw. Plan B P-B1 (--plan-b: kein paralleler Tunnelversuch) ----
        if T5_MODUS:
            schreiben("modus", modus="t5")
            return t5()
        if EINZELN_MODUS:                                  # Fortsetzung: Bridges nur per Befehl, je ein Tunnel
            modus = "einzeln"
        elif "--ohne-knx" in OPTIONEN:                      # P-B1, Teil «nur MQTT»: kein KNX-Tunnel
            bridge_starten(1, ohne_knx=True)
            bridge_starten(2, ohne_knx=True)
            schreiben("G1", text="P-B1 nur MQTT: beide Bridges ohne KNX-Verbindung")
            modus = "nur_mqtt"
        elif "--plan-b" in OPTIONEN:
            bridge_starten(1)
            if not warten_bis(lambda: bridges[1].knx.verbunden, G1_FRIST_S):
                abbrechen("P-B1: Bridge 1 innert 60 s nicht mit KNX Virtual verbunden")
                modus = None
            else:
                bridge_starten(2, ohne_knx=True)
                schreiben("G1", text="Plan B (P-B1) direkt: Bridge 1 mit KNX, Bridge 2 ohne KNX")
                modus = "P-B1"
        else:
            modus = g1()
        schreiben("modus", modus=modus)
        print(f"G1 abgeschlossen: Modus {modus}", flush=True)
        letzter = 0.0
        while modus is not None and ZUSTAND["abbruch"] is None:
            zeilen = BEFEHLE.read_text(encoding="utf-8").splitlines()
            for zeile in zeilen[gelesen:]:
                gelesen += 1
                art, args = befehl_zerlegen(zeile)
                schreiben("befehl", zeile=zeile, art=art, args=args)
                if art is None:
                    continue
                if art == "merke":
                    continue
                if art == "schliessen":
                    modus = None
                    break
                if art == "pause":
                    time.sleep(int(args[0]))
                elif art == "schritt":
                    schritt(args[0])
                elif art == "broker_beenden":
                    broker.beenden()
                elif art == "broker_starten":
                    broker.starten()
                elif art == "bridge_stoppen":
                    bridge_stoppen(int(args[0]))
                elif art == "bridge_starten":
                    if int(args[0]) in bridges:
                        schreiben("verweigert", befehl=zeile, grund="läuft bereits")
                    else:
                        bridge_starten(int(args[0]), ohne_knx=len(args) == 2)
                elif art == "zweitstart":
                    zweitstart(int(args[0]))
                if ZUSTAND["abbruch"] is not None:
                    break
            for t in list(bridges):
                tunnel_pruefen(t)
            if time.monotonic() - letzter >= 1.0:
                schnappschuss()
                letzter = time.monotonic()
            time.sleep(0.2)
        return 0 if ZUSTAND["abbruch"] is None else 1
    finally:
        # ---- Bereinigung ----
        waechter_schliessen()
        for t in list(bridges):
            try:
                bridge_stoppen(t)
            except Exception as e:                         # noqa: BLE001
                schreiben("FEHLER", text=f"Bridge {t} beenden: {e}")
        try:
            if broker.prozess is not None and broker.prozess.poll() is None:
                aufraeumer = sender or Client("aufraeumen")
                for topic in (STATUS_TOPICS_T5 if T5_MODUS else STATUS_TOPICS):
                    aufraeumer.senden(topic, "", retain=True)
                time.sleep(1.0)
                pruefer = Client("pruefer", abo=f"{BASIS}/#")
                time.sleep(1.5)
                rest = [m for m in pruefer.meldungen if m["retain"]]
                schreiben("bereinigung", retained_rest=rest)
                pruefer.beenden()
        except Exception as e:                             # noqa: BLE001
            schreiben("FEHLER", text=f"Bereinigung retained: {e}")
        for c in (beob, sender):
            if c is not None:
                try:
                    c.beenden()
                except Exception:                          # noqa: BLE001
                    pass
        broker.beenden()
        for s in sperren.values():
            s.freigeben()
        schreiben("ende", port_1883_belegt=port_1883_belegt(), pruefsummen_ok=pruefsummen() == PRUEFSUMMEN,
                  waechter_erlaubt=len(WAECHTER["erlaubt"]), waechter_verweigert=len(WAECHTER["verweigert"]),
                  abbruch=ZUSTAND["abbruch"])


def main():
    if OPTIONEN == ["--selbsttest"]:
        return 0 if selbsttest() else 1
    if OPTIONEN in (["--lauf"], ["--lauf", "--plan-b"], ["--lauf", "--ohne-knx"], ["--lauf", "--einzeln"],
                    ["--lauf", "--einzeln", "--ausgang-aus-bestaetigt"], ["--lauf", "--t5"]):
        if not selbsttest():
            print("Lauf nicht gestartet: Selbsttest fehlgeschlagen.")
            return 1
        if EINZELN_MODUS:
            handler = XknxWarnung(level=logging.WARNING)
            xl = logging.getLogger("xknx")
            xl.addHandler(handler)
            if xl.level == logging.NOTSET or xl.level > logging.WARNING:
                xl.setLevel(logging.WARNING)
        return lauf()
    print("Aufruf: python -B werkzeug_mehrteam.py <projekt> <ausgabe> (--selbsttest | --lauf)")
    return 2


if __name__ == "__main__":
    sys.exit(main())
