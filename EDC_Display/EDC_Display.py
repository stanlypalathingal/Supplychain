import paho.mqtt.subscribe as sub
import paho.mqtt.publish as pb
from pymongo import MongoClient
import pandas as pd
import datetime as dtm
import sys
import time

from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
from Crypto.Hash import SHA1
from Crypto.Signature import pkcs1_15
import hashlib

HOST = sys.argv[1]
PORT = 1883
# Mongodb connection
client = MongoClient(HOST, 27017) # monog client
IoTClient = client['test']
IoTDB = IoTClient["IoT"]     #mongo Database
IoTColl = IoTDB["sensorData"] # mongo table

topic1 = "IoTD01/encrypted"
topic2 = "IoTD02/encrypted"

f = open("data/data.csv", "w+")
f.truncate()
f.close()

# def publishResult(value,publish_topic):
#     pb.single(publish_topic, value, 0, False, HOST, PORT)

with open('data/EDC_Display_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())

def decrypt(key,data):
    decipher = Cipher_PKCS1_v1_5.new(key)
    return decipher.decrypt(data, None).decode()

def on_message_print(client, userdata, message):
    # global i, previous_hash, previous_message
    mess =(decrypt(private_key,(message.payload)))
    print(mess)
    # Insert the data to DB
    # IoTColl.insert_one(mess)

sub.callback(on_message_print, [topic1,topic2], hostname=HOST, port=PORT)
