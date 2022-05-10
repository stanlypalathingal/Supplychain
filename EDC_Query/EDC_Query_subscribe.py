import time
import sys
import paho.mqtt.client as mqtt
import paho.mqtt.subscribe as sub

HOST = sys.argv[1]  # for accepting the ip dynamically
PORT = 1883

#pycryptodome for cryptography
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
from Crypto.Signature import pkcs1_15

# Load its own Keys
with open('data/EDC_Query_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())
with open('data/EDC_Query_pub.pem', 'r') as f:
    public_key = RSA.importKey(f.read())

#Encryption adn Decryption
def encrypt(key,data):
    cipher = Cipher_PKCS1_v1_5.new(key)
    return cipher.encrypt(data.encode())
def decrypt(key,data):
    decipher = Cipher_PKCS1_v1_5.new(key)
    return decipher.decrypt(data, None).decode()

def on_message_print(client, userdata, message):
    # print(message.topic)
    mess =(decrypt(private_key,(message.payload)))
    # print(mess)
    if(message.topic=="IoTD01/Sensor_names"):
        print(mess)
    elif(message.topic=="IoTD02/Sensor_names"):
        print(mess)
    elif(message.topic=="IoTD03/Sensor_names"):
        print(mess)
    elif(message.topic=="general_data01"):
        print(mess)
    elif(message.topic=="general_data02"):
        print(mess)
    elif(message.topic=="general_data03"):
        print(mess)
    elif(message.topic=="Column_Data01_01"):
        print(mess)
    elif(message.topic=="Column_Data02_01"):
        print(mess)
    elif(message.topic=="Column_Data03_01"):
        print(mess)
    elif(message.topic=="Column_Data01_02"):
        print(mess)
    elif(message.topic=="Column_Data02_02"):
        print(mess)
    elif(message.topic=="Column_Data03_02"):
        print(mess)
    elif(message.topic=="exit"):
        client.disconnect()

topic_terminate="exit"
topic01 = "IoTD01/Sensor_names"
topic02 = "IoTD02/Sensor_names"
topic03 = "IoTD03/Sensor_names"

topic04 = "general_data01"
topic05 = "general_data02"
topic06 = "general_data03"

topic07 = "Column_Data01_01"
topic08 = "Column_Data02_01"
topic09 = "Column_Data03_01"

topic10 = "Column_Data01_02"
topic11 = "Column_Data02_02"
topic12 = "Column_Data03_02"

with open('data/IoTD01_pub.pem', 'r') as f:
    pub_key01 = RSA.importKey(f.read())
with open('data/IoTD02_pub.pem', 'r') as f:
    pub_key02 = RSA.importKey(f.read())
with open('data/IoTD03_pub.pem', 'r') as f:
    pub_key03 = RSA.importKey(f.read())

sub.callback(on_message_print, [topic01,topic02,topic03,topic04,topic05,topic06,topic07,topic08,topic09,
                                topic10,topic11,topic12,topic_terminate], hostname=HOST, port=PORT)