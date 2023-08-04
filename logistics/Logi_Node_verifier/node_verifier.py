import warnings
warnings.filterwarnings("ignore")

import requests as r
import pandas as pd
import time
import sys
import os
from csv import reader
from datetime import date
import datetime as day
from subprocess import call
from  threading import Thread
import threading

# Load the json file with walle addresses
import json
with open('../mqtt_ip.json') as f:
    ip=json.load(f)
# print(config['ip_address'])
host_local=ip["local"]
host_validator=ip["validator_1"]
host_verifier = ip["host_veri_and_query_1"]
host_cloud_ads_1 = ip["cloud_ads_1"]
# ip =[host_local,host_cloud_ads_1,host_validator,host_verifier]
PORT = 1883

print_result =input("print the result  y/n   ")

class subscribe(Thread):
    def run(self):
        call(["python3", "Node_verifier_subscribe.py",print_result])
subs = subscribe()
subs.start()

no_of_devices =3    # tells the number of devices to collect data from

# *****************************************************************************************************************************************************
                                            # *********** Cryptography Related Start ***********
# *****************************************************************************************************************************************************
#pycryptodome for cryptography
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
import hashlib
from cryptography.fernet import Fernet
sym_Key = ""
from Crypto.Hash import SHA1
from Crypto.Signature import pkcs1_15

# Load the Keys
with open('data/Node_verifier_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())
with open('data/Node_verifier_pub.pem', 'r') as f:
    public_key = RSA.importKey(f.read())
# with open('data/Node_Validator_pub.pem', 'r') as f:
#     public_key_Node_Validator = RSA.importKey(f.read())

with open('data/Node_miner_1_pub.pem', 'r') as f:
    public_key_Node_Miner = RSA.importKey(f.read())

with open('data/Cloud_ADS_pub.pem', 'r') as f:
    Cloud_ADS_pub = RSA.importKey(f.read())

#Encryption adn Decryption
def encrypt(key,data):
    cipher = Cipher_PKCS1_v1_5.new(key)
    return cipher.encrypt(data.encode())
def decrypt(key,data):
    decipher = Cipher_PKCS1_v1_5.new(key)
    return decipher.decrypt(data, None).decode()

# Signature 
def sign(pvt,message):
    digest = SHA1.new()
    digest.update(message.encode())
    signer = pkcs1_15.new(pvt)
    signature = signer.sign(digest)
    return signature

# *****************************************************************************************************************************************************
                                                # *********** Cryptography Related End ***********
# *****************************************************************************************************************************************************


# *****************************************************************************************************************************************************
                                            # *********** MQTT Related Start ***********
# *****************************************************************************************************************************************************
# # import paho.mqtt.client as mqtt
import paho.mqtt.publish as pb
# import paho.mqtt.subscribe as sub

# function to publish
def publishResult(value,publish_topic,host):
    pb.single(publish_topic, value, 0, False, host, PORT)

#Prepare for Publish
def prepareForPublish1(detail,topic,key,host):
    cipher_text = encrypt(key,detail)
    # print(detail)
    # print(topic)
    publishResult(cipher_text,topic,host)

# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************
# Encrypting files
def encFile(filename):
    global time_pharma_to_logi
    f=open(filename)
    file=f.read()
    byteFile= bytes(file,"utf-8")
    symKey=Fernet.generate_key() # generate symmetric key
    hex1=symKey.hex()
    # print(symKey)
    f=Fernet(symKey)
    fileToSend = f.encrypt(byteFile)
    cipher_text = encrypt(Cloud_ADS_pub,hex1)
    signature = sign(private_key,hex1)
    publishResult(cipher_text+b'signature'+signature,"logi_multi_verification_to_CADS",host_local)
    # print("send key")
    time.sleep(1)
    publishResult(fileToSend,"logi_multi_veri_to_CADS",host_local)
    # time_pharma_to_logi= time.time()
    # print("sent file to query")


def askForData():
    print("1. Single data verification ")
    print("2. Multiple data Verification ")
    # print("3. Benchmarking process ")
    option1 = input("Enter the option  ")
    if(option1==str(1)):
        data_for_verification = input("Enter the data to be verified  ")
        prepareForPublish1(data_for_verification,"logi_verifier_to_storage_for_VO",Cloud_ADS_pub,host_cloud_ads_1)
        print("\n")   
    elif(option1==str(2)):
        encFile("data/verification_file.csv")
        time.sleep(1)

# looping=True
# while(looping):
#     option1=input("Verification of Data - y/n :  ")
#     if(option1=="y"):
#         askForData()
#         time.sleep(5)
#     elif(option1=="n"):
#         # looping==False
#         # cipher_text = encrypt(public_key,"exit")
#         # publishResult(cipher_text,"exit")
#         print("exit the subscribe")
#         sys.exit()
        