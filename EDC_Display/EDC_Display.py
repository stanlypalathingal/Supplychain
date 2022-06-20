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

# HOST = sys.argv[1]
HOST='127.0.0.1'
PORT = 1883
# Mongodb connection
client = MongoClient(HOST, 27017) # monog 
# client = MongoClient('localhost', 27017)
DisplayDB = client["Display"]     #mongo Database
DisplayData = DisplayDB["sensorData"] # mongo table

f = open("data/data.csv", "w+")
f.truncate()
f.close()

with open('data/EDC_Display_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())

def decrypt(key,data):
    decipher = Cipher_PKCS1_v1_5.new(key)
    return decipher.decrypt(data, None).decode()

def on_message_print(client, userdata, message):
    # print(message)
    mess =(decrypt(private_key,(message.payload)))
    print(mess)
    mess_temp=mess.split(",")
    # result = hashlib.sha256(mess.encode()) 
    # hash=(result.hexdigest())
    # print(mess+","+hash)
    mydict={'Sensor':mess_temp[0],'Type':mess_temp[1],'Units':mess_temp[2],'time':mess_temp[3],
            'Value':mess_temp[4],'Flag':mess_temp[5],'Hash':mess_temp[6]}

    # Insert the data to DB
    DisplayData.insert_one(mydict)
    
topic01 = "Validator_Display_01/encrypted"
topic02 = "Validator_Display_02/encrypted"
topic03 = "Validator_Display_03/encrypted"

with open('data/IoTD01_pub.pem', 'r') as f:
    pub_key01 = RSA.importKey(f.read())
with open('data/IoTD02_pub.pem', 'r') as f:
    pub_key02 = RSA.importKey(f.read())
with open('data/IoTD03_pub.pem', 'r') as f:
    pub_key03 = RSA.importKey(f.read())

sub.callback(on_message_print, [topic01,topic02,topic03], hostname=HOST, port=PORT)
