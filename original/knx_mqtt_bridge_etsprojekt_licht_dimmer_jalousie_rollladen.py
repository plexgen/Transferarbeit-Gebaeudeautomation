"""
B-TGA-23-T-a
KNX <-> MQTT Demonstrator für das ETS-Projekt
"KNX Virtual Schalter"

Das Programm verwendet die tatsächlich im hochgeladenen ETS-Projekt
vorhandenen Gruppenadressen:

0/0/1  Büro EIN/AUS
0/0/2  Büro EIN/AUS STATUS
0/0/3  Flur EIN/AUS
0/0/4  Flur EIN/AUS STATUS
0/0/5  Hauptschalter EIN/AUS
0/0/6  Dimmen EIN/AUS
0/0/7  Dimmen FEEDBACK
0/0/8  Dimmen CONTROL          DPT 3.007

0/0/9  Rollladen BEWEGEN AUF/AB
0/0/10 Rollladen SCHRITT/STOP
0/0/11 Rollladen FEEDBACK
0/0/12 Jalousie BEWEGEN AUF/AB
0/0/13 Jalousie SCHRITT/STOP
0/0/14 Jalousie FEEDBACK
0/0/15 Jalousie ANGLE             DPT 5.003 (Winkel 0..360°)

Die GUI/MQTT-Demo implementiert Beleuchtung, Dimmen, Rollladen 
und Jalousie. \nDie Jalousie besitzt zusätzlich GA 0/0/15 für CH-2: Angle (DPT 5.003).

Python >= 3.11
"""

# asyncio wird für asynchrone KNX-Aufrufe verwendet. Einige Aktionen
# können dadurch ausgeführt werden, ohne die GUI währenddessen zu blockieren.
# asyncio erlaubt es, Funktionen später auszuführen, ohne dabei auf jede einzelne
# Aufgabe warten zu müssen. Das wird hier vor allem für die KNX-Kommunikation benutzt.
import asyncio
# threading ermöglicht es, den KNX-Teil in einem eigenen Thread laufen zu lassen.
# Das ist wichtig, weil Tkinter seine eigene Ereignisschleife besitzt und
# der KNX-Event-Loop parallel dazu weiterlaufen soll.
# Mit threading können mehrere Programmteile parallel in eigenen Threads laufen.
# Hier bekommt die KNX-Kommunikation einen eigenen Thread.
import threading
# tkinter ist die Python-Standardbibliothek für die grafische Oberfläche (GUI).
import tkinter as tk
from tkinter import ttk
from datetime import datetime

# Diese Bibliothek übernimmt die Kommunikation mit dem MQTT-Broker.
# paho-mqtt stellt die Verbindung zum MQTT-Broker her und verarbeitet
# MQTT-Nachrichten wie SUBSCRIBE und PUBLISH.
import paho.mqtt.client as mqtt

# XKNX ist die Bibliothek, über die dieses Programm mit KNX kommuniziert.
# XKNX ist die zentrale Bibliothek für die Kommunikation mit dem KNX-System.
from xknx import XKNX
from xknx.io import ConnectionConfig, ConnectionType
from xknx.devices import Switch, NumericValue, Cover
from xknx.tools import group_value_read, group_value_write


# ============================================================
# KONFIGURATION
# ============================================================

# ---------------- KNX Virtual ----------------

# IP-Adresse des KNX-Gateways. 127.0.0.1 bedeutet: Das KNX-Gateway läuft auf
# demselben Computer wie dieses Programm.
KNX_HOST = "127.0.0.1"
KNX_PORT = 3671


# ---------------- MQTT / Mosquitto ----------------
#
# Für einen externen Mosquitto-Broker TLS verwenden.
# Standardmäßig: MQTT über TLS auf Port 8883.
# Zu Untersichtszwecken verwenden wir den uns bekannten Mosquito
#

# Adresse des MQTT-Brokers, zu dem sich das Programm verbindet.
MQTT_HOST = "test.mosquitto.org"
MQTT_PORT = 1883

# MQTT bewusst ohne Benutzer/Passwort und ohne TLS.
# Der Broker und Port können oben frei angepasst werden.
# und ohne TLS.
MQTT_TLS = False


# ---------------- Topic-Präfix ----------------

MQTT_BASE = "B-TGA-23-T-a"


# ============================================================
# ETS-GRUPPENADRESSEN
# ============================================================

# Büro
# Eine Gruppenadresse ist bei KNX so etwas wie eine gemeinsame Kommunikationsadresse.
# Geräte können darüber Befehle und Statusinformationen austauschen.
GA_BUERO_SET = "0/0/1"
GA_BUERO_STATUS = "0/0/2"

# Flur
GA_FLUR_SET = "0/0/3"
GA_FLUR_STATUS = "0/0/4"

# Hauptschalter
GA_HAUPTSCHALTER = "0/0/5"

# Dimmer
GA_DIMMEN_ONOFF = "0/0/6"
GA_DIMMEN_FEEDBACK = "0/0/7"
GA_DIMMEN_CONTROL = "0/0/8"

# Weitere GAs aus dem ETS-Projekt
GA_ROLLLADEN_MOVE = "0/0/9"
GA_ROLLLADEN_STEP = "0/0/10"
GA_ROLLLADEN_FEEDBACK = "0/0/11"

GA_JALOUSIE_MOVE = "0/0/12"
GA_JALOUSIE_STEP = "0/0/13"
GA_JALOUSIE_FEEDBACK = "0/0/14"
GA_JALOUSIE_ANGLE = "0/0/15"


# ============================================================
# MQTT TOPICS
# ============================================================

# Die Topics sind bewusst ASCII geschrieben.
# "Büro" wird zu "Buero", damit die Topics in allen MQTT-Tools
# problemlos lesbar und kopierbar bleiben.

# Aus den einzelnen Textbausteinen wird mit einem f-String ein vollständiges MQTT-Topic gebaut.
TOPIC_BUERO_SET = (
    f"{MQTT_BASE}/Beleuchtung/Erdgeschoss/Buero/EIN_AUS/set"
)
TOPIC_BUERO_STATUS = (
    f"{MQTT_BASE}/Beleuchtung/Erdgeschoss/Buero/EIN_AUS/status"
)

TOPIC_FLUR_SET = (
    f"{MQTT_BASE}/Beleuchtung/Erdgeschoss/Flur/EIN_AUS/set"
)
TOPIC_FLUR_STATUS = (
    f"{MQTT_BASE}/Beleuchtung/Erdgeschoss/Flur/EIN_AUS/status"
)

TOPIC_HAUPTSCHALTER_SET = (
    f"{MQTT_BASE}/Beleuchtung/Erdgeschoss/Hauptschalter/EIN_AUS/set"
)

# Dimmer:
#   EIN_AUS = GA 0/0/6
#   FEEDBACK = GA 0/0/7
#   CONTROL = GA 0/0/8
TOPIC_DIMMEN_ONOFF_SET = (
    f"{MQTT_BASE}/Beleuchtung/Erdgeschoss/Dimmen/EIN_AUS/set"
)
TOPIC_DIMMEN_FEEDBACK_STATUS = (
    f"{MQTT_BASE}/Beleuchtung/Erdgeschoss/Dimmen/FEEDBACK/status"
)
TOPIC_DIMMEN_CONTROL_SET = (
    f"{MQTT_BASE}/Beleuchtung/Erdgeschoss/Dimmen/CONTROL/set"
)

# ------------------------------------------------------------
# Beschattung
#
# Das ETS-Projekt enthält:
#   0/0/9-11 = Rollladen
#   0/0/12-14 = Jalousie
#
# Position bleibt bei Rollladen/Jalousie Feedback.
# Die Jalousie besitzt zusätzlich seit der ETS-Erweiterung
# die GA 0/0/15 für CH-2: Angle (DPT 5.003).
# Diese GA wird für den absoluten Lamellenwinkel verwendet.
# ------------------------------------------------------------

TOPIC_ROLLLADEN_MOVE_SET = (
    f"{MQTT_BASE}/Beschattung/Rollladen/BEWEGEN/set"
)
TOPIC_ROLLLADEN_STEP_SET = (
    f"{MQTT_BASE}/Beschattung/Rollladen/SCHRITT_STOP/set"
)
TOPIC_ROLLLADEN_POSITION_STATUS = (
    f"{MQTT_BASE}/Beschattung/Rollladen/POSITION/status"
)

TOPIC_JALOUSIE_MOVE_SET = (
    f"{MQTT_BASE}/Beschattung/Jalousie/BEWEGEN/set"
)
TOPIC_JALOUSIE_STEP_SET = (
    f"{MQTT_BASE}/Beschattung/Jalousie/SCHRITT_STOP/set"
)
TOPIC_JALOUSIE_POSITION_STATUS = (
    f"{MQTT_BASE}/Beschattung/Jalousie/POSITION/status"
)
TOPIC_JALOUSIE_ANGLE_SET = (
    f"{MQTT_BASE}/Beschattung/Jalousie/LAMELLEN_WINKEL/set"
)
TOPIC_JALOUSIE_ANGLE_STATUS = (
    f"{MQTT_BASE}/Beschattung/Jalousie/LAMELLEN_WINKEL/status"
)


# ============================================================
# MQTT-BEFEHLE
# ============================================================

# DPT 3.007:
# control = increase/decrease
# step_code = 0..7
#
# 0 = STOP
# 1 = 6.25 %
# 2 = 12.5 %
# 3 = 25 %
# 4 = 50 %
# 5 = 100 %
#
# Für eine Unterrichtsdemo sind 1, 2, 3 und 4 besonders anschaulich.

# Dictionary: Zu jedem Step-Code gehört die entsprechende prozentuale Dimmstufe.
# Beispiel: DIM_STEP_CODES[3] ergibt 25.0.
DIM_STEP_CODES = {
    1: 6.25,
    2: 12.5,
    3: 25.0,
    4: 50.0,
    5: 100.0,
}


# ============================================================
# XKNX
# ============================================================

xknx = None

buero = None
flur = None
hauptschalter = None

# Für GA 0/0/7 (DPT 5.001)
dimmer_feedback = None

rollladen = None
jalousie = None

knx_loop = None


# ============================================================
# MQTT
# ============================================================

mqtt_client = None


# ============================================================
# GUI
# ============================================================

gui = None


# ============================================================
# MONITOR
# ============================================================

MONITORED_GAS = {
    GA_BUERO_SET,
    GA_BUERO_STATUS,
    GA_FLUR_SET,
    GA_FLUR_STATUS,
    GA_HAUPTSCHALTER,
    GA_DIMMEN_ONOFF,
    GA_DIMMEN_FEEDBACK,
    GA_DIMMEN_CONTROL,
    GA_ROLLLADEN_MOVE,
    GA_ROLLLADEN_STEP,
    GA_ROLLLADEN_FEEDBACK,
    GA_JALOUSIE_MOVE,
    GA_JALOUSIE_STEP,
    GA_JALOUSIE_FEEDBACK,
    GA_JALOUSIE_ANGLE,
}


GA_NAMES = {
    GA_BUERO_SET: "Büro EIN/AUS",
    GA_BUERO_STATUS: "Büro EIN/AUS STATUS",
    GA_FLUR_SET: "Flur EIN/AUS",
    GA_FLUR_STATUS: "Flur EIN/AUS STATUS",
    GA_HAUPTSCHALTER: "Hauptschalter EIN/AUS",
    GA_DIMMEN_ONOFF: "Dimmen EIN/AUS",
    GA_DIMMEN_FEEDBACK: "Dimmen FEEDBACK",
    GA_DIMMEN_CONTROL: "Dimmen CONTROL",
    GA_ROLLLADEN_MOVE: "Rollladen BEWEGEN AUF/AB",
    GA_ROLLLADEN_STEP: "Rollladen SCHRITT/STOP",
    GA_ROLLLADEN_FEEDBACK: "Rollladen FEEDBACK",
    GA_JALOUSIE_MOVE: "Jalousie BEWEGEN AUF/AB",
    GA_JALOUSIE_STEP: "Jalousie SCHRITT/STOP",
    GA_JALOUSIE_FEEDBACK: "Jalousie FEEDBACK",
    GA_JALOUSIE_ANGLE: "Jalousie LAMELLENWINKEL",
}


# Liefert die aktuelle Uhrzeit als Text. Die Millisekunden sind für den
# Telegramm-Monitor hilfreich, weil man damit die zeitliche Reihenfolge
# von KNX- und MQTT-Ereignissen besser erkennen kann.
# Diese Funktion liefert die aktuelle Uhrzeit als Zeichenkette zurück.
def now():
    return datetime.now().strftime("%H:%M:%S.%f")[:-3]


# Zentrale Logging-Funktion: schreibt eine Meldung sowohl ins Terminal
# als auch – sofern die GUI bereits existiert – in den GUI-Monitor.
# Eine Hilfsfunktion zum Ausgeben von Meldungen. Dadurch muss der gleiche
# Ausgabe-Code nicht an vielen Stellen wiederholt werden.
def log(message):
    print(f"[{now()}] {message}")

    if gui:
        gui.add_log(message)


# Wandelt den technisch dekodierten KNX-Wert in eine für Menschen
# verständliche Darstellung um. Je nach Gruppenadresse gelten andere
# Datentypen, z. B. ON/OFF, Prozent, Winkel oder Dimmrichtung.
def knx_value_text(ga, telegram):
# telegram enthält die vom KNX-System empfangenen Informationen.
# Aus diesen Informationen wird hier ein verständlicher Text für den Monitor erzeugt.
    """
    Lesbare Darstellung für den Telegramm-Monitor.
    """
    try:
        value = telegram.payload.value.value
    except AttributeError:
        return "unbekannt"

    if ga in {
        GA_BUERO_SET,
        GA_BUERO_STATUS,
        GA_FLUR_SET,
        GA_FLUR_STATUS,
        GA_HAUPTSCHALTER,
        GA_DIMMEN_ONOFF,
        GA_ROLLLADEN_MOVE,
        GA_ROLLLADEN_STEP,
        GA_JALOUSIE_MOVE,
        GA_JALOUSIE_STEP,
    }:
        return "ON" if bool(value) else "OFF"

    if ga in {
        GA_DIMMEN_FEEDBACK,
        GA_ROLLLADEN_FEEDBACK,
        GA_JALOUSIE_FEEDBACK,
    }:
        try:
            return f"{float(value):.0f}%"
        except (TypeError, ValueError):
            return str(value)

    if ga == GA_JALOUSIE_ANGLE:
        try:
            return f"{float(value):.0f}°"
        except (TypeError, ValueError):
            return str(value)

    if ga == GA_DIMMEN_CONTROL:
        try:
            control = value.control.name.upper()
            step_code = int(value.step_code)

            if step_code == 0:
                return "STOP"

            direction = "UP" if control == "INCREASE" else "DOWN"
            return (
                f"{direction}, step={step_code} "
                f"({DIM_STEP_CODES.get(step_code, '?')}%)"
            )
        except AttributeError:
            return str(value)

    return str(value)


# Diese Funktion wird von XKNX automatisch aufgerufen, sobald ein
# KNX-Telegramm empfangen wurde. Sie ist damit der zentrale Einstiegspunkt
# für den Telegramm-Monitor.
#
# Wichtig: Die Funktion sendet nicht grundsätzlich jedes Telegramm weiter,
# sondern filtert zunächst auf die in MONITORED_GAS festgelegten Adressen.
# Diese Funktion wird automatisch aufgerufen, wenn ein KNX-Telegramm ankommt.
# Sie entscheidet zuerst, ob die Gruppenadresse für unsere Demo interessant ist.
def knx_telegram_callback(telegram):
    """
    Globaler XKNX-Telegrammmonitor.
    Nur die für diese Unterrichtsdemo relevanten GAs werden angezeigt.
    """
    try:
        ga = str(telegram.destination_address)
    except Exception:
        return

    if ga not in MONITORED_GAS:
        return

    source = str(telegram.source_address)
    direction = getattr(
        telegram.direction,
        "value",
        str(telegram.direction),
    )

    ga_name = GA_NAMES.get(ga, "")

    value = knx_value_text(ga, telegram)

    log(
        f"KNX {direction:<8} "
        f"{source:>7} -> {ga:<5} "
        f"{ga_name:<28} "
        f"Wert={value}"
    )

    # Die neue ETS-GA 0/0/15 ist DPT 5.003:
    # Lamellenwinkel in Grad.
    if ga == GA_JALOUSIE_ANGLE:
        try:
            angle = float(telegram.payload.value.value)
        except (AttributeError, TypeError, ValueError):
            return

        angle = max(0.0, min(360.0, angle))

        if gui:
            gui.set_jalousie_angle(angle)

        if mqtt_client and mqtt_client.is_connected():
            payload = str(round(angle))
            mqtt_client.publish(
                TOPIC_JALOUSIE_ANGLE_STATUS,
                payload,
                qos=1,
                retain=True,
            )
            log(
                f"MQTT TX       "
                f"{TOPIC_JALOUSIE_ANGLE_STATUS} = "
                f"{payload}°"
            )


# ============================================================
# KNX DEVICE CALLBACKS
# ============================================================

# Callback für das KNX-Gerät 'Büro'. XKNX ruft diese Funktion auf,
# wenn sich der bekannte Zustand des Switch-Objekts ändert.
# Callback für Änderungen des Büro-Schalters.
# Ein Callback ist eine Funktion, die automatisch aufgerufen wird, wenn etwas passiert.
def buero_updated(device):
    state = device.state

    if state is None:
        return

    value = "ON" if state else "OFF"

    if gui:
        gui.set_buero_state(state)

    if mqtt_client and mqtt_client.is_connected():
        mqtt_client.publish(
            TOPIC_BUERO_STATUS,
            value,
            qos=1,
            retain=True,
        )

        log(
            f"MQTT TX       "
            f"{TOPIC_BUERO_STATUS} = {value}"
        )


# Callback für den Flur-Schalter. Der aktuelle KNX-Zustand wird
# gleichzeitig an GUI und MQTT weitergegeben.
# Gleiche Aufgabe wie buero_updated(), aber für den Flur.
def flur_updated(device):
    state = device.state

    if state is None:
        return

    value = "ON" if state else "OFF"

    if gui:
        gui.set_flur_state(state)

    if mqtt_client and mqtt_client.is_connected():
        mqtt_client.publish(
            TOPIC_FLUR_STATUS,
            value,
            qos=1,
            retain=True,
        )

        log(
            f"MQTT TX       "
            f"{TOPIC_FLUR_STATUS} = {value}"
        )


# Callback für das Rückmeldeobjekt des Dimmers. Hier wird ausschließlich
# der von KNX gemeldete Prozentwert beobachtet; das Objekt steuert den
# Dimmer nicht direkt.
# Hier wird nur der vom Dimmer zurückgemeldete Prozentwert verarbeitet.
def dimmer_feedback_updated(device):
    value = device.sensor_value.value

    if value is None:
        return

    try:
        percent = float(value)
    except (TypeError, ValueError):
        return

    if gui:
        gui.set_dimmer_feedback(percent)

    if mqtt_client and mqtt_client.is_connected():
        payload = str(round(percent))

        mqtt_client.publish(
            TOPIC_DIMMEN_FEEDBACK_STATUS,
            payload,
            qos=1,
            retain=True,
        )

        log(
            f"MQTT TX       "
            f"{TOPIC_DIMMEN_FEEDBACK_STATUS} = "
            f"{payload}%"
        )


# Gemeinsamer Callback für Rollladen und Jalousie.
# Beide XKNX-Cover liefern eine berechnete Position. Anhand des übergebenen
# Geräteobjekts wird entschieden, welches MQTT-Topic und welches GUI-Feld
# aktualisiert werden müssen.
# Diese Funktion verarbeitet Positionsänderungen von Rollladen und Jalousie.
def cover_updated(device):
    """Spiegelt die berechnete/empfangene Position nach MQTT."""
    if device is rollladen:
        topic = TOPIC_ROLLLADEN_POSITION_STATUS
        name = "Rollladen"
    elif device is jalousie:
        topic = TOPIC_JALOUSIE_POSITION_STATUS
        name = "Jalousie"
    else:
        return

    position = device.current_position()
    if position is None:
        return

    percent = round(float(position))

    if gui:
        gui.set_cover_position(name, percent)

    if mqtt_client and mqtt_client.is_connected():
        mqtt_client.publish(
            topic,
            str(percent),
            qos=1,
            retain=True,
        )
        log(
            f"MQTT TX       {topic} = {percent}%"
        )


# Übersetzt die vereinheitlichten Befehle UP, DOWN, STEP_UP, STEP_DOWN
# und STOP in die entsprechenden XKNX-Cover-Methoden.
# Dadurch können GUI und MQTT dieselbe Befehlslogik verwenden.
# async def bedeutet: Die Funktion kann asynchron ausgeführt werden.
# await wartet auf eine asynchrone Aktion, ohne den Event-Loop unnötig zu blockieren.
async def send_cover_command(cover, command):
    """Aus MQTT/GUI abgeleitete Beschattungsbefehle."""
    command = command.upper()

    if command == "UP":
        await cover.set_up()
    elif command == "DOWN":
        await cover.set_down()
    elif command in ("STEP_UP", "UP_STEP"):
        await cover.set_short_up()
    elif command in ("STEP_DOWN", "DOWN_STEP"):
        await cover.set_short_down()
    elif command == "STOP":
        await cover.stop()
    else:
        raise ValueError(
            "Erlaubt: UP, DOWN, STEP_UP, STEP_DOWN, STOP"
        )


# ============================================================
# KNX SETUP
# ============================================================

# Baut die komplette KNX-Seite der Bridge auf.
#
# Reihenfolge vereinfacht:
# 1. Verbindungsparameter festlegen
# 2. XKNX-Objekt erzeugen
# 3. Datentypen der überwachten Gruppenadressen bekannt machen
# 4. Geräteobjekte für Schalter, Dimmer und Beschattung anlegen
# 5. Callbacks registrieren
# 6. Verbindung starten und Anfangszustände lesen
# Hier wird die KNX-Verbindung vollständig vorbereitet.
async def setup_knx():
    global xknx
    global buero
    global flur
    global hauptschalter
    global dimmer_feedback
    global rollladen
    global jalousie

# ConnectionConfig enthält die Einstellungen für die Verbindung zum KNX-Gateway.
    connection_config = ConnectionConfig(
        connection_type=ConnectionType.TUNNELING,
        gateway_ip=KNX_HOST,
        gateway_port=KNX_PORT,
    )

    xknx = XKNX(
        connection_config=connection_config,
        telegram_received_cb=knx_telegram_callback,
    )

    # DPT-Information für den globalen Telegrammmonitor.
    # Damit XKNX auch Telegramme dekodiert, die nicht an ein
    # Device-Objekt gebunden sind.
# Hier wird festgelegt, welchen KNX-Datentyp jede Gruppenadresse verwendet.
# Das ist wichtig, damit empfangene Werte richtig interpretiert werden können.
    xknx.group_address_dpt.set({
        GA_BUERO_SET: "1.001",
        GA_BUERO_STATUS: "1.001",
        GA_FLUR_SET: "1.001",
        GA_FLUR_STATUS: "1.001",
        GA_HAUPTSCHALTER: "1.001",
        GA_DIMMEN_ONOFF: "1.001",
        GA_DIMMEN_FEEDBACK: "5.001",
        GA_DIMMEN_CONTROL: "3.007",
        GA_ROLLLADEN_MOVE: "1.008",
        GA_ROLLLADEN_STEP: "1.007",
        GA_ROLLLADEN_FEEDBACK: "5.001",
        GA_JALOUSIE_MOVE: "1.008",
        GA_JALOUSIE_STEP: "1.007",
        GA_JALOUSIE_FEEDBACK: "5.001",
        GA_JALOUSIE_ANGLE: "5.003",
    })

    # --------------------------------------------------------
    # Büro
    # --------------------------------------------------------

# Ein Switch ist hier ein XKNX-Objekt für einen einfachen EIN/AUS-Verbraucher.
    buero = Switch(
        xknx,
        name="Büro",
        group_address=GA_BUERO_SET,
        group_address_state=GA_BUERO_STATUS,
    )

# Beim Büro registrieren wir unsere Callback-Funktion.
# Ändert sich der Zustand, wird buero_updated() aufgerufen.
    buero.register_device_updated_cb(
        buero_updated
    )

    xknx.devices.async_add(buero)

    # --------------------------------------------------------
    # Flur
    # --------------------------------------------------------

    flur = Switch(
        xknx,
        name="Flur",
        group_address=GA_FLUR_SET,
        group_address_state=GA_FLUR_STATUS,
    )

    flur.register_device_updated_cb(
        flur_updated
    )

    xknx.devices.async_add(flur)

    # --------------------------------------------------------
    # Hauptschalter
    # --------------------------------------------------------

    hauptschalter = Switch(
        xknx,
        name="Hauptschalter",
        group_address=GA_HAUPTSCHALTER,
        sync_state=False,
    )

    xknx.devices.async_add(hauptschalter)

    # --------------------------------------------------------
    # Dimmer FEEDBACK
    #
    # GA 0/0/7 ist laut ETS DPT 5.001.
    # Wir verwenden NumericValue nur zum Beobachten/Lesen.
    # --------------------------------------------------------

    dimmer_feedback = NumericValue(
        xknx,
        name="Dimmen FEEDBACK",
        group_address_state=GA_DIMMEN_FEEDBACK,
        value_type="percent",
    )

    dimmer_feedback.register_device_updated_cb(
        dimmer_feedback_updated
    )

    xknx.devices.async_add(
        dimmer_feedback
    )

    # --------------------------------------------------------
    # Rollladen
    #
    # ETS hat keine absolute Positions-GA zum Schreiben.
    # Deshalb: long/short/stop + position_state.
    # XKNX berechnet die Position zusätzlich während der Fahrt.
    # --------------------------------------------------------

# Ein Cover-Objekt wird für Rollladen/Jalousien verwendet.
# long = längere Bewegung, short = kurzer Schritt, stop = stoppen.
    rollladen = Cover(
        xknx,
        name="Rollladen",
        group_address_long=GA_ROLLLADEN_MOVE,
        group_address_short=GA_ROLLLADEN_STEP,
        group_address_stop=GA_ROLLLADEN_STEP,
        group_address_position_state=GA_ROLLLADEN_FEEDBACK,
        travel_time_down=22,
        travel_time_up=22,
    )

    rollladen.register_device_updated_cb(
        cover_updated
    )

    xknx.devices.async_add(rollladen)

    # --------------------------------------------------------
    # Jalousie
    # --------------------------------------------------------

    jalousie = Cover(
        xknx,
        name="Jalousie",
        group_address_long=GA_JALOUSIE_MOVE,
        group_address_short=GA_JALOUSIE_STEP,
        group_address_stop=GA_JALOUSIE_STEP,
        group_address_position_state=GA_JALOUSIE_FEEDBACK,
        travel_time_down=22,
        travel_time_up=22,
    )

    jalousie.register_device_updated_cb(
        cover_updated
    )

    xknx.devices.async_add(jalousie)

    # --------------------------------------------------------
    # Verbindung
    # --------------------------------------------------------

# Erst jetzt wird die eigentliche KNX-Verbindung gestartet.
    await xknx.start()

    log("KNX: Verbindung hergestellt")

    # Jalousie-Lamellenwinkel lesen.
    # GA 0/0/15 ist DPT 5.003 (Winkel 0..360°).
    try:
        group_value_read(
            xknx,
            GA_JALOUSIE_ANGLE,
        )
        log(
            f"KNX: Lese Jalousie-Lamellenwinkel "
            f"von {GA_JALOUSIE_ANGLE}"
        )
    except Exception as error:
        log(
            f"KNX: Lamellenwinkel konnte nicht gelesen werden: "
            f"{error}"
        )

    # --------------------------------------------------------
    # Anfangszustände lesen
    # --------------------------------------------------------

# Nach dem Verbinden werden die aktuellen Zustände der Geräte abgefragt.
    for device, name in (
        (buero, "Büro"),
        (flur, "Flur"),
        (dimmer_feedback, "Dimmen FEEDBACK"),
        (rollladen, "Rollladen"),
        (jalousie, "Jalousie"),
    ):
        try:
            await device.sync(
                wait_for_result=True
            )
            log(
                f"KNX: {name} Status gelesen"
            )
        except Exception as error:
            log(
                f"KNX: {name} Status nicht gelesen: "
                f"{error}"
            )


# ============================================================
# KNX ACTIONS
# ============================================================

# Erzeugt ein DPT-3.007-Dimmtelegramm und schreibt es auf die
# Gruppenadresse GA_DIMMEN_CONTROL. Anders als ein absoluter Prozentwert
# beschreibt DPT 3.007 eine relative Änderung wie 'heller um Schritt X'.
# Diese Funktion baut einen relativen Dimm-Befehl zusammen.
# Relativ bedeutet: nicht 'setze auf 50 %', sondern z. B. 'werde 25 % heller'.
async def send_dimming_control(
    direction,
    step_code,
):
    """
    Sendet DPT 3.007 auf GA 0/0/8.

    direction:
        "increase"
        "decrease"

    step_code:
        0..7
    """

    if direction == "increase":
        control = "increase"
    elif direction == "decrease":
        control = "decrease"
    else:
        raise ValueError(
            "direction muss increase/decrease sein"
        )

    if not 0 <= step_code <= 7:
        raise ValueError(
            "step_code muss zwischen 0 und 7 liegen"
        )

    # XKNX kennt DPT 3.007 als "control_dimming".
    #
    # Die Mapping-Struktur wird von DPTComplex.from_dict()
    # verarbeitet:
    # {"control": "increase", "step_code": 4}
    group_value_write(
        xknx,
        GA_DIMMEN_CONTROL,
        {
            "control": control,
            "step_code": step_code,
        },
        value_type="control_dimming",
    )


# Sendet den speziellen DPT-3.007-Wert step_code=0.
# Dieser Wert bedeutet bei der hier verwendeten Dimmsteuerung STOP/BREAK.
async def send_dimming_stop():
    """
    DPT 3.007 step_code=0 = Stop/Break.
    """
    group_value_write(
        xknx,
        GA_DIMMEN_CONTROL,
        {
            "control": "increase",
            "step_code": 0,
        },
        value_type="control_dimming",
    )


# ============================================================
# MQTT
# ============================================================

# MQTT-Callback: wird automatisch ausgeführt, sobald die Verbindung
# zum Broker erfolgreich hergestellt wurde. Erst hier werden die SET-Topics
# abonniert, weil vorher noch keine aktive MQTT-Verbindung vorhanden ist.
# Callback für eine erfolgreiche MQTT-Verbindung.
# Erst wenn die Verbindung steht, können wir die gewünschten Topics abonnieren.
def mqtt_on_connect(
    client,
    userdata,
    flags,
    reason_code,
    properties,
):
    if reason_code == 0:
        log("MQTT: Verbindung hergestellt")

        client.subscribe(
            TOPIC_BUERO_SET,
            qos=1,
        )

        client.subscribe(
            TOPIC_FLUR_SET,
            qos=1,
        )

        client.subscribe(
            TOPIC_HAUPTSCHALTER_SET,
            qos=1,
        )

        client.subscribe(
            TOPIC_DIMMEN_ONOFF_SET,
            qos=1,
        )

        client.subscribe(
            TOPIC_DIMMEN_CONTROL_SET,
            qos=1,
        )

        client.subscribe(TOPIC_ROLLLADEN_MOVE_SET, qos=1)
        client.subscribe(TOPIC_ROLLLADEN_STEP_SET, qos=1)
        client.subscribe(TOPIC_JALOUSIE_MOVE_SET, qos=1)
        client.subscribe(TOPIC_JALOUSIE_STEP_SET, qos=1)
        client.subscribe(TOPIC_JALOUSIE_ANGLE_SET, qos=1)

        log(
            f"MQTT SUB     {TOPIC_BUERO_SET}"
        )
        log(
            f"MQTT SUB     {TOPIC_FLUR_SET}"
        )
        log(
            f"MQTT SUB     {TOPIC_HAUPTSCHALTER_SET}"
        )
        log(
            f"MQTT SUB     {TOPIC_DIMMEN_ONOFF_SET}"
        )
        log(
            f"MQTT SUB     {TOPIC_DIMMEN_CONTROL_SET}"
        )
        log(f"MQTT SUB     {TOPIC_ROLLLADEN_MOVE_SET}")
        log(f"MQTT SUB     {TOPIC_ROLLLADEN_STEP_SET}")
        log(f"MQTT SUB     {TOPIC_JALOUSIE_MOVE_SET}")
        log(f"MQTT SUB     {TOPIC_JALOUSIE_STEP_SET}")
        log(f"MQTT SUB     {TOPIC_JALOUSIE_ANGLE_SET}")

        if gui:
            gui.set_mqtt_status(True)

    else:
        log(
            f"MQTT: Verbindung fehlgeschlagen: "
            f"{reason_code}"
        )

        if gui:
            gui.set_mqtt_status(False)


# MQTT-Callback für eine getrennte Verbindung. Die GUI bekommt dadurch
# sofort die Information, dass der Broker momentan nicht erreichbar ist.
def mqtt_on_disconnect(
    client,
    userdata,
    disconnect_flags,
    reason_code,
    properties,
):
    log(
        f"MQTT: Verbindung getrennt: {reason_code}"
    )

    if gui:
        gui.set_mqtt_status(False)


# Zentraler Eingang für MQTT-Befehle.
#
# Ablauf:
# 1. Topic und Payload aus der MQTT-Nachricht lesen.
# 2. Anhand des Topics erkennen, welches Gerät gemeint ist.
# 3. Payload prüfen und in einen internen Befehl übersetzen.
# 4. Die eigentliche KNX-Aktion in den KNX-Event-Loop einreihen.
#
# MQTT verwendet hier bewusst Textbefehle wie ON, OFF, UP:3 oder STOP,
# während auf KNX-Seite die passenden DPT-Werte geschrieben werden.
# Hier landen alle eingehenden MQTT-Nachrichten.
# Anhand des Topics wird entschieden, was mit der Nachricht passieren soll.
def mqtt_on_message(
    client,
    userdata,
    message,
):
# Topic = Adresse/Name der MQTT-Nachricht, Payload = eigentlicher Inhalt.
    topic = message.topic
    payload = message.payload.decode(
        "utf-8",
        errors="replace",
    ).strip()

    log(
        f"MQTT RX       {topic} = {payload}"
    )

    # --------------------------------------------------------
    # Büro
    # --------------------------------------------------------

# Prüfen, ob die Nachricht für das Büro bestimmt ist.
    if topic == TOPIC_BUERO_SET:

        if payload.upper() == "ON":
            asyncio.run_coroutine_threadsafe(
                buero.set_on(),
                knx_loop,
            )

            log(
                "Python -> KNX  Büro EIN"
            )

        elif payload.upper() == "OFF":
            asyncio.run_coroutine_threadsafe(
                buero.set_off(),
                knx_loop,
            )

            log(
                "Python -> KNX  Büro AUS"
            )

        else:
            log(
                "MQTT Fehler: Büro erwartet ON/OFF"
            )

    # --------------------------------------------------------
    # Flur
    # --------------------------------------------------------

# Prüfen, ob die Nachricht für den Flur bestimmt ist.
    elif topic == TOPIC_FLUR_SET:

        if payload.upper() == "ON":
            asyncio.run_coroutine_threadsafe(
                flur.set_on(),
                knx_loop,
            )

            log(
                "Python -> KNX  Flur EIN"
            )

        elif payload.upper() == "OFF":
            asyncio.run_coroutine_threadsafe(
                flur.set_off(),
                knx_loop,
            )

            log(
                "Python -> KNX  Flur AUS"
            )

        else:
            log(
                "MQTT Fehler: Flur erwartet ON/OFF"
            )

    # --------------------------------------------------------
    # Hauptschalter
    # --------------------------------------------------------

# Der Hauptschalter wird ebenfalls über ON/OFF gesteuert.
    elif topic == TOPIC_HAUPTSCHALTER_SET:

        if payload.upper() == "ON":

            asyncio.run_coroutine_threadsafe(
                hauptschalter.set_on(),
                knx_loop,
            )

            log(
                "Python -> KNX  Hauptschalter EIN"
            )

        elif payload.upper() == "OFF":

            asyncio.run_coroutine_threadsafe(
                hauptschalter.set_off(),
                knx_loop,
            )

            log(
                "Python -> KNX  Hauptschalter AUS"
            )

        else:
            log(
                "MQTT Fehler: Hauptschalter erwartet ON/OFF"
            )

    # --------------------------------------------------------
    # Dimmer EIN/AUS
    # --------------------------------------------------------

# Ein/Aus für den Dimmer wird über eine eigene KNX-Gruppenadresse gesendet.
    elif topic == TOPIC_DIMMEN_ONOFF_SET:

        if payload.upper() == "ON":

            asyncio.run_coroutine_threadsafe(
                send_switch_ga(
                    GA_DIMMEN_ONOFF,
                    True,
                ),
                knx_loop,
            )

            log(
                "Python -> KNX  Dimmen EIN"
            )

        elif payload.upper() == "OFF":

            asyncio.run_coroutine_threadsafe(
                send_switch_ga(
                    GA_DIMMEN_ONOFF,
                    False,
                ),
                knx_loop,
            )

            log(
                "Python -> KNX  Dimmen AUS"
            )

        else:
            log(
                "MQTT Fehler: Dimmen EIN_AUS "
                "erwartet ON/OFF"
            )

    # --------------------------------------------------------
    # Dimmen CONTROL
    #
    # Beispiele:
    #   UP
    #   DOWN
    #   STOP
    #   UP:4
    #   DOWN:4
    #
    # UP:4   = heller mit Step-Code 4
    # DOWN:4 = dunkler mit Step-Code 4
    # STOP   = Break
    # --------------------------------------------------------

# Hier werden die möglichen Dimm-Befehle ausgewertet.
# Ein Befehl kann z. B. 'UP', 'DOWN', 'STOP' oder 'UP:4' sein.
    elif topic == TOPIC_DIMMEN_CONTROL_SET:

        command = payload.upper()

        if command == "STOP":

            asyncio.run_coroutine_threadsafe(
                send_dimming_stop(),
                knx_loop,
            )

            log(
                "Python -> KNX  Dimmen CONTROL STOP"
            )

            return

        if command in ("UP", "DOWN"):
            step_code = 3
        else:
            parts = command.split(":")

# split(':') teilt einen Text am Doppelpunkt auf.
# Aus 'UP:4' werden dadurch die beiden Teile 'UP' und '4'.
            if len(parts) != 2:
                log(
                    "MQTT Fehler: CONTROL erwartet "
                    "UP, DOWN, STOP, UP:n oder DOWN:n"
                )
                return

            direction_text, step_text = parts

            if direction_text not in ("UP", "DOWN"):
                log(
                    "MQTT Fehler: Richtung muss UP oder DOWN sein"
                )
                return

            try:
                step_code = int(step_text)
            except ValueError:
                log(
                    "MQTT Fehler: Step-Code muss 0..7 sein"
                )
                return

            command = direction_text

        if step_code < 1 or step_code > 5:
            log(
                "MQTT Fehler: Für diese Demo sind "
                "Step-Codes 1..5 erlaubt"
            )
            return

        direction = (
            "increase"
            if command == "UP"
            else "decrease"
        )

# Der fertige Befehl wird an den KNX-Event-Loop übergeben.
        asyncio.run_coroutine_threadsafe(
            send_dimming_control(
                direction,
                step_code,
            ),
            knx_loop,
        )

        log(
            f"Python -> KNX  Dimmen CONTROL "
            f"{command} step={step_code} "
            f"({DIM_STEP_CODES[step_code]}%)"
        )


    # --------------------------------------------------------
    # Rollladen
    # --------------------------------------------------------

# Rollladen kann entweder lange fahren oder einen kurzen Schritt/Stop ausführen.
    elif topic in (
        TOPIC_ROLLLADEN_MOVE_SET,
        TOPIC_ROLLLADEN_STEP_SET,
    ):
        try:
            command = payload.upper()

            if topic == TOPIC_ROLLLADEN_MOVE_SET:
                if command not in ("UP", "DOWN"):
                    raise ValueError("BEWEGEN erwartet UP oder DOWN")
            else:
                if command not in ("STEP_UP", "STEP_DOWN", "STOP"):
                    raise ValueError(
                        "SCHRITT_STOP erwartet "
                        "STEP_UP, STEP_DOWN oder STOP"
                    )

            log(f"Python -> KNX  Rollladen: {command}")

            asyncio.run_coroutine_threadsafe(
                send_cover_command(rollladen, command),
                knx_loop,
            )

        except ValueError as error:
            log(f"MQTT Fehler: Rollladen: {error}")

    # --------------------------------------------------------
    # Jalousie
    # --------------------------------------------------------

# Jalousie funktioniert bei der Auf/Ab-/Step-/Stop-Steuerung ähnlich wie der Rollladen.
    elif topic in (
        TOPIC_JALOUSIE_MOVE_SET,
        TOPIC_JALOUSIE_STEP_SET,
    ):
        try:
            command = payload.upper()

            if topic == TOPIC_JALOUSIE_MOVE_SET:
                if command not in ("UP", "DOWN"):
                    raise ValueError("BEWEGEN erwartet UP oder DOWN")
            else:
                if command not in ("STEP_UP", "STEP_DOWN", "STOP"):
                    raise ValueError(
                        "SCHRITT_STOP erwartet "
                        "STEP_UP, STEP_DOWN oder STOP"
                    )

            log(f"Python -> KNX  Jalousie: {command}")

            asyncio.run_coroutine_threadsafe(
                send_cover_command(jalousie, command),
                knx_loop,
            )

        except ValueError as error:
            log(f"MQTT Fehler: Jalousie: {error}")

    # --------------------------------------------------------
    # Jalousie Lamellenwinkel
    #
    # ETS Objekt CH-2: Angle
    # GA 0/0/15
    # DPT 5.003 = Winkel 0..360°
    # --------------------------------------------------------

# Der Payload wird zuerst in eine Zahl mit Nachkommastellen umgewandelt.
    elif topic == TOPIC_JALOUSIE_ANGLE_SET:
        try:
            angle = float(payload)

            if not 0 <= angle <= 360:
                raise ValueError(
                    "LAMELLEN_WINKEL erwartet 0 bis 360 Grad"
                )

            asyncio.run_coroutine_threadsafe(
                send_jalousie_angle(angle),
                knx_loop,
            )

            log(
                f"Python -> KNX  Jalousie Lamellenwinkel "
                f"{angle:.0f}°"
            )

        except ValueError as error:
            log(
                f"MQTT Fehler: Jalousie Lamellenwinkel: {error}"
            )


# Schreibt einen absoluten Lamellenwinkel auf GA_JALOUSIE_ANGLE.
# Die Umwandlung in den KNX-Datentyp 'angle' übernimmt XKNX.
# Schreibt den gewünschten Lamellenwinkel auf die KNX-Gruppenadresse.
async def send_jalousie_angle(angle):
    """Sendet DPT 5.003 Winkel auf die ETS-GA 0/0/15."""
    group_value_write(
        xknx,
        GA_JALOUSIE_ANGLE,
        float(angle),
        value_type="angle",
    )


# Allgemeine Hilfsfunktion für einen DPT-1-Schreibvorgang.
# Sie nimmt eine Gruppenadresse und einen booleschen Zustand entgegen
# und übergibt beides an XKNX.
# Allgemeine Funktion zum Schreiben eines EIN/AUS-Wertes auf eine Gruppenadresse.
async def send_switch_ga(
    group_address,
    state,
):
    """
    Generischer DPT-1-Schreibvorgang.
    """
    group_value_write(
        xknx,
        group_address,
        state,
    )


# Erstellt den MQTT-Client, registriert die Callback-Funktionen und
# startet die MQTT-Netzwerkschleife. Diese Schleife läuft in einem
# separaten Paho-Thread, damit die Tkinter-GUI nicht blockiert wird.
# Hier wird der MQTT-Client eingerichtet und mit seinen Callback-Funktionen verbunden.
def setup_mqtt():
    global mqtt_client

    mqtt_client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id="B-TGA-23-T-a-KNX-Bridge",
    )

    # Keine MQTT-Authentifizierung:
    # weder Benutzername/Passwort noch TLS.
    mqtt_client.on_connect = mqtt_on_connect
    mqtt_client.on_disconnect = mqtt_on_disconnect
    mqtt_client.on_message = mqtt_on_message

    mqtt_client.reconnect_delay_set(
        min_delay=1,
        max_delay=30,
    )

    mqtt_client.connect(
        MQTT_HOST,
        MQTT_PORT,
        keepalive=60,
    )

    mqtt_client.loop_start()


# ============================================================
# KNX THREAD
# ============================================================

# Die KNX-Kommunikation läuft in einem eigenen asyncio-Event-Loop.
# So können KNX, MQTT und die Tkinter-GUI getrennt voneinander arbeiten.
# Der KNX-Teil besitzt einen eigenen asyncio-Event-Loop.
# Tkinter läuft im Hauptthread, MQTT über Paho in dessen Hintergrundschleife
# und KNX in diesem Thread. Befehle zwischen den Bereichen werden deshalb
# gezielt an den jeweils zuständigen Event-Loop übergeben.
def knx_thread():
    global knx_loop

# Einen neuen Event-Loop erzeugen und als aktuellen Loop für diesen Thread setzen.
    knx_loop = asyncio.new_event_loop()
    asyncio.set_event_loop(knx_loop)

    try:
        knx_loop.run_until_complete(
            setup_knx()
        )

        knx_loop.run_forever()

    except Exception as error:
        log(
            f"KNX Fehler: {error}"
        )


# ============================================================
# GUI
# ============================================================

# Die GUI-Klasse kapselt alle sichtbaren Elemente und Benutzeraktionen.
# Sie verändert nicht direkt die KNX-Kommunikation, sondern ruft die dafür
# vorgesehenen Funktionen auf.
# Eine Klasse bündelt Daten und Funktionen, die zusammengehören.
# Die GUI-Klasse enthält deshalb alle sichtbaren Fenster-Elemente und deren Aktionen.
class GUI:
        # Konstruktor der GUI. Er erhält das bereits erzeugte Tkinter-Hauptfenster
        # und baut darin nacheinander Header, Verbindungsanzeige und Tabs auf.
# __init__ wird automatisch ausgeführt, wenn ein GUI-Objekt erzeugt wird.
    def __init__(self, root):
        self.root = root

        root.title(
            "B-TGA-23-T-a | KNX ↔ MQTT"
        )

        root.geometry(
            "1120x780"
        )

        root.minsize(
            900,
            650,
        )

        # ----------------------------------------------------
        # Header
        # ----------------------------------------------------

# Frame = unsichtbarer Container, in dem weitere GUI-Elemente angeordnet werden.
        header = ttk.Frame(root)
        header.pack(
            fill="x",
            padx=20,
            pady=(15, 5),
        )

        ttk.Label(
            header,
            text="B-TGA-23-T-a",
            font=("Arial", 22, "bold"),
        ).pack(
            anchor="w"
        )

        ttk.Label(
            header,
            text=(
                "KNX ↔ MQTT Demonstrator | "
                "KNX Virtual Schalter"
            ),
            font=("Arial", 11),
        ).pack(
            anchor="w"
        )

        # ----------------------------------------------------
        # Verbindungen
        # ----------------------------------------------------

        status_frame = ttk.LabelFrame(
            root,
            text="Verbindungen",
        )

        status_frame.pack(
            fill="x",
            padx=20,
            pady=8,
        )

        self.knx_status = ttk.Label(
            status_frame,
            text="● KNX: wird verbunden ..."
        )

        self.knx_status.pack(
            side="left",
            padx=15,
            pady=8,
        )

        self.mqtt_status = ttk.Label(
            status_frame,
            text="● MQTT: wird verbunden ..."
        )

        self.mqtt_status.pack(
            side="left",
            padx=15,
            pady=8,
        )

        # ----------------------------------------------------
        # Tabs
        # ----------------------------------------------------

# Notebook stellt mehrere Tabs bereit, zwischen denen der Benutzer wechseln kann.
        notebook = ttk.Notebook(root)
        notebook.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=10,
        )

        control_tab = ttk.Frame(notebook)
        cover_tab = ttk.Frame(notebook)
        monitor_tab = ttk.Frame(notebook)
        topics_tab = ttk.Frame(notebook)

        notebook.add(control_tab, text="Bedienung")
        notebook.add(cover_tab, text="Beschattung")
        notebook.add(monitor_tab, text="Telegramm-Monitor")
        notebook.add(topics_tab, text="MQTT Topics")

        self.build_control_tab(control_tab)
        self.build_cover_tab(cover_tab)
        self.build_monitor_tab(monitor_tab)
        self.build_topics_tab(topics_tab)

    # ========================================================
    # BEDIENUNG
    # ========================================================

        # Erstellt den Tab für Beleuchtung und Dimmen.
        # 'parent' ist der Tab-Container, in den alle Steuerelemente eingefügt werden.
# Erstellt die Bedienelemente für Beleuchtung und Dimmer.
    def build_control_tab(self, parent):

        # ----------------------------------------------------
        # Büro / Flur
        # ----------------------------------------------------

        lighting = ttk.LabelFrame(
            parent,
            text="Beleuchtung Erdgeschoss",
        )

        lighting.pack(
            fill="x",
            padx=15,
            pady=15,
        )

        # Büro
        buero_frame = ttk.Frame(lighting)
        buero_frame.pack(
            fill="x",
            padx=10,
            pady=8,
        )

        ttk.Label(
            buero_frame,
            text="Büro",
            font=("Arial", 14, "bold"),
        ).pack(
            side="left",
            padx=10,
        )

        self.buero_label = ttk.Label(
            buero_frame,
            text="STATUS: unbekannt",
        )

        self.buero_label.pack(
            side="left",
            padx=20,
        )

        ttk.Button(
            buero_frame,
            text="EIN",
            command=self.buero_on,
        ).pack(
            side="right",
            padx=4,
        )

        ttk.Button(
            buero_frame,
            text="AUS",
            command=self.buero_off,
        ).pack(
            side="right",
            padx=4,
        )

        # Flur
        flur_frame = ttk.Frame(lighting)
        flur_frame.pack(
            fill="x",
            padx=10,
            pady=8,
        )

        ttk.Label(
            flur_frame,
            text="Flur",
            font=("Arial", 14, "bold"),
        ).pack(
            side="left",
            padx=10,
        )

        self.flur_label = ttk.Label(
            flur_frame,
            text="STATUS: unbekannt",
        )

        self.flur_label.pack(
            side="left",
            padx=20,
        )

        ttk.Button(
            flur_frame,
            text="EIN",
            command=self.flur_on,
        ).pack(
            side="right",
            padx=4,
        )

        ttk.Button(
            flur_frame,
            text="AUS",
            command=self.flur_off,
        ).pack(
            side="right",
            padx=4,
        )

        # Hauptschalter
        main_frame = ttk.Frame(lighting)
        main_frame.pack(
            fill="x",
            padx=10,
            pady=8,
        )

        ttk.Label(
            main_frame,
            text="Hauptschalter",
            font=("Arial", 14, "bold"),
        ).pack(
            side="left",
            padx=10,
        )

        ttk.Button(
            main_frame,
            text="EIN",
            command=self.main_on,
        ).pack(
            side="right",
            padx=4,
        )

        ttk.Button(
            main_frame,
            text="AUS",
            command=self.main_off,
        ).pack(
            side="right",
            padx=4,
        )

        # ----------------------------------------------------
        # Dimmer
        # ----------------------------------------------------

        dimming = ttk.LabelFrame(
            parent,
            text="Dimmen",
        )

        dimming.pack(
            fill="x",
            padx=15,
            pady=10,
        )

        self.dimmer_feedback_label = ttk.Label(
            dimming,
            text="FEEDBACK: unbekannt",
            font=("Arial", 17, "bold"),
        )

        self.dimmer_feedback_label.pack(
            pady=10,
        )

        ttk.Label(
            dimming,
            text=(
                "GA 0/0/8 DPT 3.007 – relative Dimmsteuerung"
            ),
        ).pack(
            pady=2,
        )

        step_frame = ttk.Frame(dimming)
        step_frame.pack(
            pady=10,
        )

        ttk.Label(
            step_frame,
            text="Schritt:",
        ).pack(
            side="left",
            padx=5,
        )

# StringVar speichert einen Textwert, der mit einem Tkinter-Element verbunden werden kann.
        self.step_var = tk.StringVar(
            value="3"
        )

# Eine Combobox ist eine Auswahlliste, aus der der Benutzer einen Wert auswählen kann.
        step_combo = ttk.Combobox(
            step_frame,
            textvariable=self.step_var,
            values=[
                "1",
                "2",
                "3",
                "4",
                "5",
            ],
            width=5,
            state="readonly",
        )

        step_combo.pack(
            side="left",
            padx=5,
        )

        ttk.Label(
            step_frame,
            text=(
                "1=6.25 %   2=12.5 %   "
                "3=25 %   4=50 %   5=100 %"
            ),
        ).pack(
            side="left",
            padx=10,
        )

        button_frame = ttk.Frame(dimming)
        button_frame.pack(
            pady=(5, 15),
        )

        ttk.Button(
            button_frame,
            text="HELLER",
            command=self.dim_up,
        ).pack(
            side="left",
            padx=5,
        )

        ttk.Button(
            button_frame,
            text="STOP",
            command=self.dim_stop,
        ).pack(
            side="left",
            padx=5,
        )

        ttk.Button(
            button_frame,
            text="DUNKLER",
            command=self.dim_down,
        ).pack(
            side="left",
            padx=5,
        )

        # ----------------------------------------------------
        # Hinweis
        # ----------------------------------------------------

        ttk.Label(
            parent,
            text=(
                "Hinweis: Der Dimmer verwendet im ETS-Projekt "
                "kein absolutes DPT 5.001-Steuerobjekt. "
                "GA 0/0/7 ist FEEDBACK und GA 0/0/8 ist "
                "DPT 3.007 CONTROL. Deshalb arbeitet die GUI "
                "mit HELLER/DUNKLER/STOP statt mit einem "
                "0–100-%-Schreibslider."
            ),
            wraplength=850,
            justify="left",
        ).pack(
            anchor="w",
            padx=25,
            pady=15,
        )

    # ========================================================
    # BESCHATTUNG
    # ========================================================

        # Erstellt den Tab für Rollladen und Jalousie.
        # Zusätzlich zur Auf/Ab-/Step-/Stop-Steuerung besitzt die Jalousie
# Zusätzlich zur normalen Auf/Ab-Steuerung kann die Jalousie hier ihren Lamellenwinkel setzen.
        # einen separaten Slider für den absoluten Lamellenwinkel.
    def build_cover_tab(self, parent):
        ttk.Label(parent, text="Beschattung", font=("Arial", 18, "bold")).pack(anchor="w", padx=15, pady=(15,5))
        ttk.Label(parent, text="Rollladen und Jalousie entsprechend den ETS-Gruppenadressen 0/0/9–0/0/14.", wraplength=850).pack(anchor="w", padx=15, pady=(0,15))
        self.cover_position_labels = {}
        self._build_cover_control(parent, "Rollladen", self.rollladen_up, self.rollladen_step, self.rollladen_stop, self.rollladen_down)
        self._build_cover_control(parent, "Jalousie", self.jalousie_up, self.jalousie_step, self.jalousie_stop, self.jalousie_down)

        # ----------------------------------------------------
        # Lamellenwinkel
        # ----------------------------------------------------

        angle_frame = ttk.LabelFrame(
            parent,
            text="Jalousie – Lamellenstellung",
        )
        angle_frame.pack(
            fill="x",
            padx=15,
            pady=10,
        )

        self.jalousie_angle_value = tk.DoubleVar(value=0)

        self.jalousie_angle_label = ttk.Label(
            angle_frame,
            text="LAMELLENWINKEL: unbekannt",
            font=("Arial", 16, "bold"),
        )
        self.jalousie_angle_label.pack(
            pady=(10, 5),
        )

# Scale ist ein Schieberegler. Der Benutzer kann damit einen Wert zwischen 0 und 360 auswählen.
        self.jalousie_angle_scale = ttk.Scale(
            angle_frame,
            from_=0,
            to=360,
            orient="horizontal",
            variable=self.jalousie_angle_value,
            command=self._preview_jalousie_angle,
        )
        self.jalousie_angle_scale.pack(
            fill="x",
            padx=35,
            pady=10,
        )

        ttk.Label(
            angle_frame,
            text="0° ───────────────────────────── 360°",
        ).pack()

        ttk.Button(
            angle_frame,
            text="LAMELLENWINKEL SETZEN",
            command=self.jalousie_angle_set,
        ).pack(
            pady=10,
        )

        ttk.Label(
            angle_frame,
            text=(
                "ETS: GA 0/0/15 | DPT 5.003 | "
                "Winkel 0…360°"
            ),
        ).pack(
            pady=(0, 10),
        )

        # Wird während der Bewegung des GUI-Sliders aufgerufen.
        # Hier wird zunächst nur die Anzeige aktualisiert. Das KNX-Telegramm
        # wird erst durch 'jalousie_angle_set' beim Drücken des Buttons gesendet.
# Während der Slider bewegt wird, aktualisieren wir nur die Anzeige.
# Erst der SETZEN-Button sendet den Wert wirklich an KNX.
    def _preview_jalousie_angle(self, value):
        angle = round(float(value))
        self.jalousie_angle_label.config(
            text=f"LAMELLENWINKEL: {angle}°"
        )

        # Baut ein einheitliches Bedienfeld für einen Beschattungsaktor.
        # Durch die Übergabe der Button-Funktionen kann derselbe GUI-Aufbau
        # sowohl für Rollladen als auch für Jalousie verwendet werden.
# Diese Hilfsfunktion erzeugt ein gemeinsames Bedienfeld für Rollladen und Jalousie.
# Dadurch muss der gleiche GUI-Aufbau nicht zweimal programmiert werden.
    def _build_cover_control(self, parent, name, up_command, step_command, stop_command, down_command):
        frame = ttk.LabelFrame(parent, text=name)
        frame.pack(fill="x", padx=15, pady=10)
        label = ttk.Label(frame, text="FEEDBACK: unbekannt", font=("Arial", 16, "bold"))
        label.pack(pady=(10,8))
        self.cover_position_labels[name] = label
        buttons = ttk.Frame(frame)
        buttons.pack(pady=(0,12))
        ttk.Button(buttons, text="▲ AUF", width=14, command=up_command).pack(side="left", padx=4)
        ttk.Button(buttons, text="STEP", width=14, command=step_command).pack(side="left", padx=4)
        ttk.Button(buttons, text="■ STOP", width=14, command=stop_command).pack(side="left", padx=4)
        ttk.Button(buttons, text="▼ AB", width=14, command=down_command).pack(side="left", padx=4)
        ttk.Label(frame, text="BEWEGEN: Auf/Ab | SCHRITT/STOP: Step bzw. Stop | FEEDBACK: Position").pack(pady=(0,10))

    # ========================================================
    # MONITOR
    # ========================================================

        # Erstellt den Telegramm-Monitor. Die Textbox ist zunächst schreibgeschützt.
        # Einträge werden über add_log/_add_log hinzugefügt.
# Im Monitor werden KNX- und MQTT-Ereignisse als Text angezeigt.
    def build_monitor_tab(self, parent):

        ttk.Label(
            parent,
            text=(
                "KNX-Telegramme der relevanten Gruppenadressen "
                "und MQTT-Nachrichten der Bridge."
            ),
        ).pack(
            anchor="w",
            padx=10,
            pady=10,
        )

        frame = ttk.Frame(parent)
        frame.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=5,
        )

        scrollbar = ttk.Scrollbar(frame)
        scrollbar.pack(
            side="right",
            fill="y",
        )

        self.log_text = tk.Text(
            frame,
            state="disabled",
            font=("Consolas", 10),
            yscrollcommand=scrollbar.set,
        )

        self.log_text.pack(
            side="left",
            fill="both",
            expand=True,
        )

        scrollbar.config(
            command=self.log_text.yview
        )

        ttk.Button(
            parent,
            text="Monitor leeren",
            command=self.clear_log,
        ).pack(
            anchor="w",
            padx=10,
            pady=8,
        )

    # ========================================================
    # TOPICS
    # ========================================================

        # Zeigt alle in dieser Bridge verwendeten MQTT-Topics an.
        # Das ist besonders für Tests mit MQTT Explorer oder einem anderen
        # MQTT-Client hilfreich.
    def build_topics_tab(self, parent):

        topics = [
            ("Büro SET", TOPIC_BUERO_SET),
            ("Büro STATUS", TOPIC_BUERO_STATUS),
            ("Flur SET", TOPIC_FLUR_SET),
            ("Flur STATUS", TOPIC_FLUR_STATUS),
            ("Hauptschalter SET", TOPIC_HAUPTSCHALTER_SET),
            ("Dimmen EIN/AUS SET", TOPIC_DIMMEN_ONOFF_SET),
            ("Dimmen FEEDBACK STATUS", TOPIC_DIMMEN_FEEDBACK_STATUS),
            ("Dimmen CONTROL SET", TOPIC_DIMMEN_CONTROL_SET),
            ("Rollladen BEWEGEN SET", TOPIC_ROLLLADEN_MOVE_SET),
            ("Rollladen SCHRITT/STOP SET", TOPIC_ROLLLADEN_STEP_SET),
            ("Rollladen POSITION STATUS", TOPIC_ROLLLADEN_POSITION_STATUS),
            ("Jalousie BEWEGEN SET", TOPIC_JALOUSIE_MOVE_SET),
            ("Jalousie SCHRITT/STOP SET", TOPIC_JALOUSIE_STEP_SET),
            ("Jalousie POSITION STATUS", TOPIC_JALOUSIE_POSITION_STATUS),
            ("Jalousie LAMELLENWINKEL SET", TOPIC_JALOUSIE_ANGLE_SET),
            ("Jalousie LAMELLENWINKEL STATUS", TOPIC_JALOUSIE_ANGLE_STATUS),
        ]

        for name, topic in topics:

            frame = ttk.Frame(parent)
            frame.pack(
                fill="x",
                padx=10,
                pady=5,
            )

            ttk.Label(
                frame,
                text=f"{name}:",
                width=24,
            ).pack(
                side="left"
            )

            ttk.Label(
                frame,
                text=topic,
                font=("Consolas", 9),
            ).pack(
                side="left"
            )

        ttk.Separator(
            parent,
            orient="horizontal",
        ).pack(
            fill="x",
            padx=10,
            pady=15,
        )

        ttk.Label(
            parent,
            text=(
                "Beispiele für MQTT Explorer:\n\n"
                "Büro:\n"
                "  Topic = .../Buero/EIN_AUS/set\n"
                "  Payload = ON\n\n"
                "Dimmen:\n"
                "  Topic = .../Dimmen/CONTROL/set\n"
                "  Payload = UP:3\n"
                "  Payload = DOWN:3\n"
                "  Payload = STOP"
            ),
            justify="left",
            font=("Consolas", 10),
        ).pack(
            anchor="w",
            padx=10,
        )

    # ========================================================
    # GUI ACTIONS
    # ========================================================

        # GUI-Aktion für 'Büro EIN'. Der eigentliche KNX-Aufruf wird nicht
        # direkt im Tkinter-Thread ausgeführt, sondern an den KNX-Event-Loop übergeben.
    def buero_on(self):
        if buero and knx_loop:
            log("GUI -> KNX  Büro EIN")
            asyncio.run_coroutine_threadsafe(
                buero.set_on(),
                knx_loop,
            )

    def buero_off(self):
        if buero and knx_loop:
            log("GUI -> KNX  Büro AUS")
            asyncio.run_coroutine_threadsafe(
                buero.set_off(),
                knx_loop,
            )

    def flur_on(self):
        if flur and knx_loop:
            log("GUI -> KNX  Flur EIN")
            asyncio.run_coroutine_threadsafe(
                flur.set_on(),
                knx_loop,
            )

    def flur_off(self):
        if flur and knx_loop:
            log("GUI -> KNX  Flur AUS")
            asyncio.run_coroutine_threadsafe(
                flur.set_off(),
                knx_loop,
            )

    def main_on(self):
        if hauptschalter and knx_loop:
            log("GUI -> KNX  Hauptschalter EIN")
            asyncio.run_coroutine_threadsafe(
                hauptschalter.set_on(),
                knx_loop,
            )

    def main_off(self):
        if hauptschalter and knx_loop:
            log("GUI -> KNX  Hauptschalter AUS")
            asyncio.run_coroutine_threadsafe(
                hauptschalter.set_off(),
                knx_loop,
            )

        # Startet eine relative Erhöhung der Dimmstufe mit dem aktuell
        # ausgewählten Step-Code.
    def dim_up(self):
        self.send_dim_command(
            "increase"
        )

    def dim_down(self):
        self.send_dim_command(
            "decrease"
        )

    def dim_stop(self):
        if knx_loop and xknx:
            log("GUI -> KNX  Dimmen CONTROL STOP")

            asyncio.run_coroutine_threadsafe(
                send_dimming_stop(),
                knx_loop,
            )

        # Liest die aktuelle Schrittweite aus der GUI und startet danach
        # den asynchronen KNX-Dimmvorgang.
    def send_dim_command(self, direction):

        try:
            step_code = int(
                self.step_var.get()
            )
        except ValueError:
            step_code = 3

        if not knx_loop or not xknx:
            return

        direction_name = (
            "HELLER"
            if direction == "increase"
            else "DUNKLER"
        )

        log(
            f"GUI -> KNX  Dimmen CONTROL "
            f"{direction_name} "
            f"step={step_code}"
        )

        asyncio.run_coroutine_threadsafe(
            send_dimming_control(
                direction,
                step_code,
            ),
            knx_loop,
        )

    # ========================================================
    # BESCHATTUNG ACTIONS
    # ========================================================

        # Gemeinsame Hilfsfunktion für alle Beschattungsbuttons.
        # Dadurch muss die Logik zum Übergang von GUI -> KNX nur einmal
        # geschrieben werden.
    def _cover_command(self, cover, command, name):
        if cover and knx_loop:
            log(f"GUI -> KNX  {name}: {command}")
            asyncio.run_coroutine_threadsafe(send_cover_command(cover, command), knx_loop)

    def rollladen_up(self): self._cover_command(rollladen, "UP", "Rollladen")
    def rollladen_step(self): self._cover_command(rollladen, "STEP_UP", "Rollladen")
    def rollladen_stop(self): self._cover_command(rollladen, "STOP", "Rollladen")
    def rollladen_down(self): self._cover_command(rollladen, "DOWN", "Rollladen")
    def jalousie_up(self): self._cover_command(jalousie, "UP", "Jalousie")
    def jalousie_step(self): self._cover_command(jalousie, "STEP_UP", "Jalousie")
    def jalousie_stop(self): self._cover_command(jalousie, "STOP", "Jalousie")
    def jalousie_down(self): self._cover_command(jalousie, "DOWN", "Jalousie")

        # Übernimmt den aktuell im Slider ausgewählten Winkel und sendet ihn
        # als absoluten DPT-5.003-Wert an die Jalousie.
    def jalousie_angle_set(self):
        angle = round(float(self.jalousie_angle_value.get()))

        if not 0 <= angle <= 360:
            return

        log(
            f"GUI -> KNX  Jalousie Lamellenwinkel: {angle}°"
        )

        asyncio.run_coroutine_threadsafe(
            send_jalousie_angle(angle),
            knx_loop,
        )

    # ========================================================
    # GUI STATE
    # ========================================================

        # Aktualisiert die Büro-Statusanzeige in der GUI.
        # root.after(0, ...) sorgt dafür, dass die Änderung im Tkinter-Thread
        # ausgeführt wird. Das ist wichtig, weil Tkinter nicht thread-sicher ist.
    def set_buero_state(self, state):
        self.root.after(
            0,
            lambda: self.buero_label.config(
                text=(
                    "STATUS: EIN"
                    if state
                    else "STATUS: AUS"
                )
            ),
        )

        # Wie bei set_buero_state, aber für die Flur-Anzeige.
    def set_flur_state(self, state):
        self.root.after(
            0,
            lambda: self.flur_label.config(
                text=(
                    "STATUS: EIN"
                    if state
                    else "STATUS: AUS"
                )
            ),
        )

        # Aktualisiert die Prozentanzeige des Dimm-Feedbacks in der GUI.
    def set_dimmer_feedback(self, percent):
        self.root.after(
            0,
            lambda: self.dimmer_feedback_label.config(
                text=f"FEEDBACK: {percent:.0f} %"
            ),
        )

        # Übergibt eine Positionsänderung sicher an den Tkinter-Thread.
    def set_cover_position(self, name, percent):
        self.root.after(0, lambda: self._set_cover_position(name, percent))

    def _set_cover_position(self, name, percent):
        label = self.cover_position_labels.get(name)
        if label:
            label.config(text=f"FEEDBACK: {percent} %")

        # Übergibt eine Winkeländerung sicher an die GUI.
    def set_jalousie_angle(self, angle):
        self.root.after(
            0,
            lambda: self._set_jalousie_angle(angle),
        )

    def _set_jalousie_angle(self, angle):
        angle = max(0.0, min(360.0, float(angle)))
        self.jalousie_angle_value.set(angle)
        self.jalousie_angle_label.config(
            text=f"LAMELLENWINKEL: {angle:.0f}°"
        )

        # Aktualisiert die MQTT-Verbindungsanzeige.
    def set_mqtt_status(self, connected):
        self.root.after(
            0,
            lambda: self.mqtt_status.config(
                text=(
                    "● MQTT: verbunden"
                    if connected
                    else "● MQTT: getrennt"
                )
            ),
        )

    # ========================================================
    # LOG
    # ========================================================

        # Fügt eine Meldung zum GUI-Monitor hinzu.
        # Die eigentliche Änderung des Textfeldes erfolgt über root.after,
        # damit sie im Tkinter-Hauptthread ausgeführt wird.
    def add_log(self, message):
        if not hasattr(self, "log_text"):
            return

        self.root.after(
            0,
            lambda: self._add_log(message),
        )

        # Interne Funktion, die tatsächlich in das Textfeld schreibt.
        # Das Textfeld wird kurz entsperrt, beschrieben und anschließend
        # wieder schreibgeschützt.
    def _add_log(self, message):
        self.log_text.config(
            state="normal"
        )

        self.log_text.insert(
            "end",
            f"[{now()}] {message}\n",
        )

        self.log_text.see(
            "end"
        )

        self.log_text.config(
            state="disabled"
        )

        # Löscht den gesamten Inhalt des Telegramm-Monitors.
    def clear_log(self):
        self.log_text.config(
            state="normal"
        )

        self.log_text.delete(
            "1.0",
            "end",
        )

        self.log_text.config(
            state="disabled"
        )


# ============================================================
# MAIN
# ============================================================

# Hauptfunktion des Programms.
# Sie erzeugt zuerst die GUI, startet anschließend den KNX-Thread und
# richtet MQTT ein. Danach übernimmt Tkinter mit mainloop() die Kontrolle
# und wartet auf Benutzeraktionen bzw. GUI-Ereignisse.
def main():
    global gui

    root = tk.Tk()

    gui = GUI(root)

    thread = threading.Thread(
        target=knx_thread,
        daemon=True,
    )

    thread.start()

    try:
        setup_mqtt()
    except Exception as error:
        log(
            f"MQTT Fehler: {error}"
        )

    root.mainloop()


# Dieser Test stellt sicher, dass main() nur ausgeführt wird, wenn diese
# Datei direkt gestartet wird. Wird sie dagegen als Modul importiert,
# startet die Anwendung nicht automatisch.
# Startpunkt des Programms.
# Von hier aus werden GUI, KNX und MQTT gestartet.
if __name__ == "__main__":
    main()
