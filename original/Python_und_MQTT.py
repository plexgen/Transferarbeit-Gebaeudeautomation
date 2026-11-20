import paho.mqtt.client as mqtt

BROKER = "test.mosquitto.org"
PORT = 1883
TOPIC = ""

def on_connect(client, userdata, flags, reason_code, properties):
    print("Verbunden:", reason_code)
    client.subscribe(TOPIC)

def on_message(client, userdata, msg):
    print(f"Nachricht: {msg.topic} -> {msg.payload.decode()}")

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

client.on_connect = on_connect
client.on_message = on_message

client.connect(BROKER, PORT, 60)

client.loop_forever()