import time
import random
import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

# --- KONFIGURATION ---
MQTT_BROKER = "192.168.1.200"  # Die Broker-IP
MQTT_PORT = 1883

# Definiere hier fest die Teams, auf die der Bot reagieren soll
TEAMS = ["TLP1", "TLP2", "TLP3"]

# Globale Kontroll-Variablen 
MODUS_LICHT_FLACKERN = False
MODUS_JALOUSIE_SPERRE = False
MODUS_FENSTER_STRING_SABOTAGE = False  # Neu benannt für die String-Sabotage

# Das on_connect-Callback für Paho-MQTT v2
def on_connect(client, userdata, flags, reason_code, properties=None):
    if reason_code == 0:
        print("[INFO] Erfolgreich mit Broker verbunden!")
        for team in TEAMS:
            client.subscribe(f"{team}/teko/taster/t0")
            client.subscribe(f"{team}/teko/joystick/joystick/up")
            client.subscribe(f"{team}/teko/schalter/s0") 
        print(f"[INFO] Lausche auf Hardware-Aktionen von: {', '.join(TEAMS)}...\n")
    else:
        print(f"[FEHLER] Verbindung fehlgeschlagen mit Code: {reason_code}")

# Das on_message-Callback wertet die eingehenden Daten aus
def on_message(client, userdata, msg):
    global MODUS_LICHT_FLACKERN, MODUS_JALOUSIE_SPERRE, MODUS_FENSTER_STRING_SABOTAGE
    
    topic_parts = msg.topic.split('/')
    team = topic_parts[0] 
    payload = msg.payload.decode().strip()

    # FALLE 1: Lichttaster prellen & LED flackern lassen
    if MODUS_LICHT_FLACKERN and "taster/t0" in msg.topic and payload.lower() == "true":
        print(f"😈 [TRIGGER] {team} drückt den Lichttaster t0! Starte Licht-Sabotage...")
        for _ in range(8):
            client.publish(f"{team}/teko/taster/t0", "false")
            time.sleep(0.05)
            client.publish(f"{team}/teko/taster/t0", "true")
            time.sleep(0.05)
            
        print(f"😈 [INFO] Lasse LED bei {team} flackern...")
        for _ in range(12):
            zustand = random.choice(["true", "false"])
            client.publish(f"{team}/teko/led/l0", zustand)
            time.sleep(random.uniform(0.03, 0.12))
            
        client.publish(f"{team}/teko/led/l0", "false")
        print(f"😈 [INFO] Licht-Attacke auf {team} beendet.")

    # FALLE 2: Jalousie-Blockade
    elif MODUS_JALOUSIE_SPERRE and "joystick/up" in msg.topic and payload.lower() == "true":
        print(f"😈 [TRIGGER] {team} will Jalousie öffnen! Schieße Gegenfeuer...")
        topic_down = f"{team}/teko/joystick/joystick/down"
        for _ in range(5):
            client.publish(topic_down, "true")
            time.sleep(0.1)
            client.publish(topic_down, "false")
            time.sleep(0.1)
        print(f"😈 [INFO] Jalousie-Blockade gegen {team} abgefeuert.")

    # FALLE 3: Boolean true in String "True" umwandeln
    elif MODUS_FENSTER_STRING_SABOTAGE and "schalter/s0" in msg.topic and payload == "true":
        # Kurze Verzögerung, damit die originale Nachricht durch ist
        time.sleep(0.05)
        
        # Wir überschreiben das echte true mit dem fiesen String "True"
        sabotage_payload = "True"
        
        print(f"😈 [TRIGGER] {team} öffnet Fenster s0. Ersetze Boolean durch String: '{sabotage_payload}'")
        client.publish(f"{team}/teko/schalter/s0", sabotage_payload)

# MQTT Client Setup
client = mqtt.Client(callback_api_version=CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_message = on_message

client.connect(MQTT_BROKER, MQTT_PORT, 60)
client.loop_start()

print("=" * 50)
print("  TEKO REAKTIVER SABOTAGE-BOT v2.8 (String-Edition) ")
print("=" * 50)

while True:
    print(f"\n[AKTUELLER STATUS]")
    print(f"  [1] Lichttaster prellen & LED flackern:       {'🔴 AKTIV' if MODUS_LICHT_FLACKERN else '⚪ AUS'}")
    print(f"  [2] Automatisch Sperren bei Jalousie-Up:      {'🔴 AKTIV' if MODUS_JALOUSIE_SPERRE else '⚪ AUS'}")
    print(f"  [3] Boolean zu String ('True') bei Fenster:  {'🔴 AKTIV' if MODUS_FENSTER_STRING_SABOTAGE else '⚪ AUS'}")
    print("  [q] Beenden")
    
    wahl = input("\nModus umschalten (Zahl drücken) oder q: ").strip()
    
    if wahl == "1":
        MODUS_LICHT_FLACKERN = not MODUS_LICHT_FLACKERN
    elif wahl == "2":
        MODUS_JALOUSIE_SPERRE = not MODUS_JALOUSIE_SPERRE
    elif wahl == "3":
        MODUS_FENSTER_STRING_SABOTAGE = not MODUS_FENSTER_STRING_SABOTAGE
    elif wahl == "q":
        print("[INFO] Sabotage-Bot wird heruntergefahren.")
        break
    else:
        print("[!] Ungültige Auswahl.")

client.loop_stop()
client.disconnect()