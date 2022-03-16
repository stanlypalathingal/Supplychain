import paho.mqtt.subscribe as sub
import paho.mqtt.publish as pb
from pymongo import MongoClient
import pandas as pd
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
DisplayDB = client["Display"]     #mongo Database
DisplayData = DisplayDB["sensorData"] # mongo table

topic1 = "IoTD01/encrypted"
topic2 = "IoTD02/encrypted"

f = open("data/data.csv", "w+")
f.truncate()
f.close()

with open('data/EDC_Display_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())

def decrypt(key,data):
    decipher = Cipher_PKCS1_v1_5.new(key)
    return decipher.decrypt(data, None).decode()

def on_message_print(client, userdata, message):
    mess =(decrypt(private_key,(message.payload)))
    print(mess)
    mess=mess.split(",")
    mydict={'Sensor':mess[0],'Type':mess[1],'Units':mess[2],'time':mess[3],'Value':mess[4],
            'Flag':mess[5],'Hash':mess[6]}

    # Insert the data to DB
    DisplayData.insert_one(mydict)

sub.callback(on_message_print, [topic1,topic2], hostname=HOST, port=PORT)
