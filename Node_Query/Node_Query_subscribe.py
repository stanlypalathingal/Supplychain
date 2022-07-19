import requests as r
import pandas as pd
import time
import sys
import os
from datetime import datetime
from csv import reader
from datetime import date
import datetime as day
# from subprocess import call

import paho.mqtt.client as mqtt
import paho.mqtt.publish as pb
import paho.mqtt.subscribe as sub

# HOST = sys.argv[1]  # for accepting the ip dynamically
HOST='127.0.0.1'
PORT = 1883

# *****************************************************************************************************************************************************
                                            # *********** Cryptography Related Start ***********
# *****************************************************************************************************************************************************
#pycryptodome for cryptography
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
from Crypto.Signature import pkcs1_15
from Crypto.Hash import SHA1
import hashlib

no_of_devices =3    # tells the number of devices to collect data from

# Load the Keys
with open('data/Node_Query_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())
with open('data/Node_Query_pub.pem', 'r') as f:
    public_key = RSA.importKey(f.read())
with open('data/Node_Validator_pub.pem', 'r') as f:
    Node_validator_pub = RSA.importKey(f.read())
with open('data/Node_01_pub.pem', 'r') as f:
    Node_01_pub = RSA.importKey(f.read())
with open('data/Node_02_pub.pem', 'r') as f:
    Node_02_pub = RSA.importKey(f.read())
with open('data/Node_03_pub.pem', 'r') as f:
    Node_03_pub = RSA.importKey(f.read())
with open('data/Cloud_ADS_pub.pem', 'r') as f:
    Cloud_ADS_pub = RSA.importKey(f.read())


#Encryption and Decryption
def encrypt(key,data):
    cipher = Cipher_PKCS1_v1_5.new(key)
    return cipher.encrypt(data.encode())
def decrypt(key,data):
    decipher = Cipher_PKCS1_v1_5.new(key)
    return decipher.decrypt(data, None).decode()

# Signature and verification 
def sign(pvt,message):
    digest = SHA1.new()
    digest.update(message.encode())
    signer = pkcs1_15.new(pvt)
    signature = signer.sign(digest)
    return signature

def verify(pub,message,signature):
    # print("verify")
    h = SHA1.new()
    h.update(message.encode())
    try:
        pkcs1_15.new(pub).verify(h, signature)
        # print(message)
        # publishResult(str(dtm.datetime.now()),"verify_time")
        # prepareForPublish1(hashing_details(message),topic,display_key)
        return True
    except (ValueError, TypeError):
        return False

def hashing_details(mess):
    result = hashlib.sha256(mess.encode()) 
    hash=(result.hexdigest())
    return hash
# *****************************************************************************************************************************************************
                                            # *********** Cryptography Related End ***********
# *****************************************************************************************************************************************************

def splitTheMessage(mess):
    # print(mess)
    mess1=mess.split(b'signature')
    mess =(decrypt(private_key,(mess1[0])))
    return mess,mess1[1] # first variable is message and second variable is the

def hash_verify(mess):
    mess=mess.split(",")
    result=mess[0]+","+mess[1]+","+mess[2]+","+mess[3]+","+mess[4]+","+mess[5]
    if(hashing_details(result) == mess[6]):     # mess[6] is the hash value from cloud_cds
        print(result)
    elif(hashing_details(result) != mess[6]):
        print("Hash not verified of ",result)

# *****************************************************************************************************************************************************
                                            # *********** MQTT Related Start ***********
# *****************************************************************************************************************************************************
# function to publish
def publishResult(value,publish_topic):
    pb.single(publish_topic, value, 0, False, HOST, PORT)


#publish and Subscribe
def prepareForPublish1(detail,topic,key):
    cipher_text = encrypt(key,detail)
    # print(detail)
    # print(topic)
    publishResult(cipher_text,topic)


def on_message_print(client, userdata, message):
    # print(message.topic)
    # print("123")
    # mess =(decrypt(private_key,(message.payload)))
    # print(mess)
    if(message.topic=="IoTD01/Sensor_names"):
        print(mess)
    elif(message.topic=="IoTD02/Sensor_names"):
        print(mess)
    elif(message.topic=="IoTD03/Sensor_names"):
        print(mess)
    elif(message.topic=="general_data_node01"):
        # print("123")
        # print("data sent to Node query at ", datetime.now().strftime("%H:%M:%S.%f")[:-3])
        mess,signature = splitTheMessage(message.payload)
        # print(message)
        # print(mess)
        if verify(Node_01_pub,mess,signature):
            print(mess)
    elif(message.topic=="general_data_node02"):
        print(mess)
    elif(message.topic=="general_data_node03"):
        print(mess)
    elif(message.topic=="Node01_Co_Data01_01"):
        # print("data sent to Node query at ", datetime.now().strftime("%H:%M:%S.%f")[:-3])
        mess,signature = splitTheMessage(message.payload)
        # print(message)
        # print(mess)
        if verify(Node_01_pub,mess,signature):
            print(mess)
    elif(message.topic=="Column_Data02_01"):
        print(mess)
    elif(message.topic=="Column_Data03_01"):
        print(mess)
    elif(message.topic=="Node01_Co_Data01_02"):
        # print("data sent to Node query at ", datetime.now().strftime("%H:%M:%S.%f")[:-3])
        mess,signature = splitTheMessage(message.payload)
        # print(message)
        # print(mess)
        if verify(Node_01_pub,mess,signature):
            print(mess)
    elif(message.topic=="Column_Data02_02"):
        print(mess)
    elif(message.topic=="Column_Data03_02"):
        print(mess)
    elif(message.topic=="Node01_Co_Range01_01"):
        # print("data sent to Node query at ", datetime.now().strftime("%H:%M:%S.%f")[:-3])
        mess,signature = splitTheMessage(message.payload)
        if verify(Node_01_pub,mess,signature):
            print(mess)
    elif(message.topic=="CADS_to_NQ_GeneralData01"):
        mess,signature = splitTheMessage(message.payload)
        if verify(Cloud_ADS_pub,mess,signature):
           hash_verify(mess)
    elif(message.topic=="exit"):
        client.disconnect()

# Subscribe the data
sub.callback(on_message_print, ["IoTD01/Sensor_names","IoTD02/Sensor_names","IoTD03/Sensor_names",
                                "general_data_node01","general_data_node02","general_data_node03",
                                "Node01_Co_Data01_01","Column_Data02_01","Column_Data03_01",
                                "Node01_Co_Data01_02","Column_Data02_02","Column_Data03_02",
                                "Node01_Co_Range01_01",
                                "CADS_to_NQ_GeneralData01",
                                "exit"], hostname=HOST, port=PORT)

# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************