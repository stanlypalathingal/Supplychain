import requests as r
import pandas as pd
import time
import json
import sys
from csv import reader
from datetime import date
import datetime as day


import paho.mqtt.client as mqtt
import paho.mqtt.publish as pb
import paho.mqtt.subscribe as sub
import hashlib
HOST = sys.argv[1]  # for accepting the ip dynamically
PORT = 1883
topic01 = "IoTD01/Sensor_names"
topic02 = "IoTD02/Sensor_names"

no_of_devices =3    # tells the number of devices to collect data from

#pycryptodome for cryptography
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
from Crypto.Hash import SHA1
from Crypto.Signature import pkcs1_15

# function to 
def publishResult(value,publish_topic):
    pb.single(publish_topic, value, 0, False, HOST, PORT)

# Load the Keys
with open('data/EDC_Query_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())

#Encryption adn Decryption
def encrypt(key,data):
    cipher = Cipher_PKCS1_v1_5.new(key)
    return cipher.encrypt(data.encode())
def decrypt(key,data):
    decipher = Cipher_PKCS1_v1_5.new(key)
    return decipher.decrypt(data, None).decode()

#publish and Subscribe
def prepareForPublish1(detail,topic,key):
    cipher_text = encrypt(key,detail)
    print(detail)
    print(topic)
    publishResult(cipher_text,topic)

def on_message_print(client, userdata, message):
    print(message.topic)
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

    # print(type(mess))

#Ask for the sensor details  to the devices
def askSensorDetails():
    for x in range(1,no_of_devices+1):
        with open('data/IoTD0'+str(x)+'_pub.pem', 'r') as f:
            pub_key = RSA.importKey(f.read())
            prepareForPublish1("Sensor_names","EDC_Query0"+str(x)+"/sensors",pub_key)
            print("EDC_Query0"+str(x)+"/sensors")

topic01 = "IoTD01/Sensor_names"
topic02 = "IoTD02/Sensor_names"
topic03 = "IoTD03/Sensor_names"
# topic04 = "IoTD01/Sensor_names"
topic04 = "general_data01"
topic05 = "general_data02"
topic06 = "general_data03"
# askSensorDetails()

# print(topic)
# print(topic02)
with open('data/IoTD01_pub.pem', 'r') as f:
    pub_key01 = RSA.importKey(f.read())
with open('data/IoTD02_pub.pem', 'r') as f:
    pub_key02 = RSA.importKey(f.read())
with open('data/IoTD03_pub.pem', 'r') as f:
    pub_key03 = RSA.importKey(f.read())

print("1. PER_AIRMON_MESH301245")
print("2. PER_AIRMON_MESH1911150 ")
print("3. PER_EMOTE_1902 ")
a=list(map(int,input("Enter the option  ").split()))
for x in range(0,len(a)):
    if(a[x]==1):
        prepareForPublish1("PER_AIRMON_MESH301245","EDC_Query_GeneralData01",pub_key01)
    elif(a[x]==2):
        prepareForPublish1("PER_AIRMON_MESH1911150","EDC_Query_GeneralData02",pub_key02)
    elif(a[x]==3):
        prepareForPublish1("PER_EMOTE_1902","EDC_Query_GeneralData03",pub_key03)

sub.callback(on_message_print, [topic01,topic02,topic03,topic04,topic05,topic06], hostname=HOST, port=PORT)