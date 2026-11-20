import sys
import random
import time
import threading
import math
import datetime
import paho.mqtt.client as mqtt

# --- DYNAMISCHE TEAM-ERKENNUNG ---
# Standardmäßig Team 1, außer es wird beim Start eine Nummer übergeben. start mit: python hallenbad_mit_filterfehler_Teams.py 1
team_nr = "1"
if len(sys.argv) > 1:
    team_nr = sys.argv[1]

BROKER = "test.mosquitto.org"
PORT = 1883

# Das Topic passt sich jetzt automatisch an das jeweilige Team an!
PREFIX = f"B-TGA-23-T-a/team{team_nr}/hallenbad"

print("==================================================")
print(f" STARTING SIMULATOR FOR TEAM {team_nr}")
print(f" MQTT PREFIX: {PREFIX}")
print("==================================================")

# -------------------
# Anlagenzustände
# -------------------
temp_aussen = 15.0
wind = 5.0
regen = 0

temp_wasser = 28.0
temp_luft = 30.0

co2 = 700
feuchte = 55.0  

ph = 7.2
chlor = 0.6

pumpe = "EIN"
filterstatus = "OK"
steuerung_pumpe = "EIN" 

stoerung_aktiv = False  
betriebsstunden = 0     

strom = 220
waerme = 450
pv = 50

ventilator = "AUS"
heizung = "AUS"
alarm = "OK"

# -------------------
# MQTT
# -------------------
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

def on_message(client, userdata, msg):
    global ventilator, heizung, steuerung_pumpe, stoerung_aktiv, betriebsstunden
    payload = msg.payload.decode()

    if msg.topic.endswith("steuerung/ventilator"):
        ventilator = payload
        print(f"[Team {team_nr}] Ventilator:", ventilator)

    if msg.topic.endswith("steuerung/heizung"):
        heizung = payload
        print(f"[Team {team_nr}] Heizung:", heizung)

    if msg.topic.endswith("steuerung/pumpe"):
        steuerung_pumpe = payload
        print(f"[Team {team_nr}] Pumpe:", steuerung_pumpe)

    if msg.topic.endswith("steuerung/reset"):
        if payload == "RESET":
            stoerung_aktiv = False
            betriebsstunden = 0  
            print(f"--> [Team {team_nr}-INFO] Filter erfolgreich rückgespült!")

client.on_message = on_message
client.connect(BROKER, PORT)
client.subscribe(f"{PREFIX}/steuerung/#")
client.loop_start()

# -------------------
# Simulation
# -------------------
def simulate():
    global temp_aussen, wind, regen, temp_wasser, temp_luft, co2, feuchte
    global ph, chlor, pumpe, filterstatus, strom, waerme, pv, alarm
    global stoerung_aktiv, betriebsstunden

    while True:
        # Wetter
        temp_aussen += random.uniform(-0.5, 0.5)
        wind += random.uniform(-1, 1)
        wind = max(0, wind)
        regen = random.choice([0,0,0,0,0,0,0,0,1])

        # Lüftung
        if ventilator == "EIN":
            co2 -= random.randint(80, 120)
            if feuchte > 45.0: feuchte -= random.uniform(0.5, 1.2)
            else: feuchte += random.uniform(-0.2, 0.2)
            temp_luft += random.uniform(0.1, 0.25)
        else:
            co2 += random.randint(50, 100)
            if feuchte < 75.0: feuchte += random.uniform(0.3, 0.8)
            else: feuchte += random.uniform(-0.2, 0.2)
            if temp_luft > temp_aussen: temp_luft -= random.uniform(0.02, 0.05)
            else: temp_luft += random.uniform(0.01, 0.03)

        if temp_wasser > temp_luft: temp_luft += 0.02

        co2 = max(400, min(co2, 2500))
        feuchte = max(20, min(feuchte, 90))
        temp_luft = max(15, min(temp_luft, 35))

        # Wasser-Heizung
        if heizung == "EIN": temp_wasser += 0.15
        else: temp_wasser -= 0.05
        temp_wasser = max(22, min(temp_wasser, 32))

        # Filterverschleiß
        if not stoerung_aktiv and steuerung_pumpe == "EIN":
            betriebsstunden += random.randint(1, 5)
            if betriebsstunden > 50:
                if random.random() < 0.08:
                    stoerung_aktiv = True

        # Wasserwerte
        if stoerung_aktiv:
            pumpe = "AUS"            
            filterstatus = "STÖRUNG"
            ph += random.uniform(0.005, 0.015)   
            chlor -= random.uniform(0.02, 0.04)
        elif steuerung_pumpe == "EIN":
            pumpe = "EIN"
            filterstatus = "OK"
            if ph > 7.25: ph -= random.uniform(0.005, 0.015) 
            elif ph < 7.15: ph += random.uniform(0.005, 0.015) 
            else: ph += random.uniform(-0.005, 0.005) 
            if chlor < 0.6: chlor += random.uniform(0.01, 0.03)
            else: chlor += random.uniform(-0.02, 0.02)
        else:
            pumpe = "AUS"
            filterstatus = "AUS"
            ph += random.uniform(0.002, 0.008)
            chlor -= random.uniform(0.01, 0.03)

        ph = max(6.5, min(ph, 8.0))
        chlor = max(0.1, min(chlor, 2.0))

        # Energie & PV
        strom = 220
        if ventilator == "EIN": strom += 40
        if heizung == "EIN": strom += 20
        if pumpe == "EIN": strom += 15
        waerme = 450
        if heizung == "EIN": waerme += 100

        jetzt = datetime.datetime.now()
        stunde = jetzt.hour + jetzt.minute / 60.0
        if 6.0 <= stunde <= 18.0:
            faktor = math.sin((stunde - 6.0) / 12.0 * math.pi)
            pv = max(0, int(120 * faktor * (1 + random.uniform(-0.15, 0.05))))
        else:
            pv = 0

        # Alarme
        alarm = "OK"
        if co2 > 1000: alarm = f"CO2 zu hoch ({co2} ppm)"
        if ph < 6.8 or ph > 7.8: alarm = f"pH-Wert ausserhalb Toleranz ({round(ph,2)})"
        if pumpe == "AUS" and not stoerung_aktiv: alarm = "Hinweis: Pumpe manuell ausgeschaltet."
        if stoerung_aktiv: alarm = "ALARM: Umwälzung abgebrochen - Filterdruck-Überwachung ausgelöst!"

        publish()
        time.sleep(5)

def publish():
    client.publish(f"{PREFIX}/alarm", alarm)
    client.publish(f"{PREFIX}/wetter/temp", round(temp_aussen,1))
    client.publish(f"{PREFIX}/wetter/wind", round(wind,1))
    client.publish(f"{PREFIX}/wetter/regen", regen)
    client.publish(f"{PREFIX}/schwimmhalle/temp_wasser", round(temp_wasser,1))
    client.publish(f"{PREFIX}/schwimmhalle/temp_luft", round(temp_luft,1))
    client.publish(f"{PREFIX}/schwimmhalle/co2", int(co2))
    client.publish(f"{PREFIX}/schwimmhalle/feuchte", round(feuchte,1))
    client.publish(f"{PREFIX}/wasser/ph", round(ph,2))
    client.publish(f"{PREFIX}/wasser/chlor", round(chlor,2))
    client.publish(f"{PREFIX}/wasser/pumpe", pumpe)
    
    life = max(0, min(100, int((1 - (betriebsstunden / 50.0)) * 100)))
    if filterstatus == "STÖRUNG": filter_msg = "STÖRUNG (0%)"
    elif filterstatus == "OK": filter_msg = f"OK ({life}%)"
    else: filter_msg = f"AUS ({life}%)"
    client.publish(f"{PREFIX}/wasser/filter", filter_msg)
    
    client.publish(f"{PREFIX}/energie/strom", strom)
    client.publish(f"{PREFIX}/energie/waerme", waerme)
    client.publish(f"{PREFIX}/energie/pv", pv)
    client.publish(f"{PREFIX}/status/ventilator", ventilator)
    client.publish(f"{PREFIX}/status/heizung", heizung)

threading.Thread(target=simulate, daemon=True).start()

while True:
    time.sleep(1)