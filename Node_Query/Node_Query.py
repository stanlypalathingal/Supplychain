import requests as r
import pandas as pd
import time
import sys
import os
from csv import reader
from datetime import date, datetime
import datetime as day
from subprocess import call
import threading

import paho.mqtt.client as mqtt
import paho.mqtt.publish as pb
import paho.mqtt.subscribe as sub
import hashlib
# HOST = sys.argv[1]  # for accepting the ip dynamically
HOST='127.0.0.1'
PORT = 1883

class subscribe(threading.Thread):
    def run(self):
        call(["python3", "Node_Query_subscribe.py",HOST])
subs = subscribe()
subs.start()

no_of_devices =3    # tells the number of devices to collect data from

# *****************************************************************************************************************************************************
                                            # *********** Cryptography Related Start ***********
# *****************************************************************************************************************************************************
#pycryptodome for cryptography
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
from Crypto.Hash import SHA1
from Crypto.Signature import pkcs1_15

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

#Encryption adn Decryption
def encrypt(key,data):
    cipher = Cipher_PKCS1_v1_5.new(key)
    return cipher.encrypt(data.encode())
def decrypt(key,data):
    decipher = Cipher_PKCS1_v1_5.new(key)
    return decipher.decrypt(data, None).decode()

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

# function to 
def publishResult(value,publish_topic):
    pb.single(publish_topic, value, 0, False, HOST, PORT)

#publish and Subscribe
def prepareForPublish1(detail,topic,key):
    cipher_text = encrypt(key,detail)
    # print(detail)
    # print(topic)
    publishResult(cipher_text,topic)

#Ask for the sensor details  to the devices
def askSensorDetails():
    for x in range(1,no_of_devices+1):
        with open('data/IoTD0'+str(x)+'_pub.pem', 'r') as f:
            pub_key = RSA.importKey(f.read())
            prepareForPublish1("Sensor_names","EDC_Query0"+str(x)+"/sensors",pub_key)
            # print("EDC_Query0"+str(x)+"/sensors")

# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************
# topic01 = "IoTD01/Sensor_names"
# topic02 = "IoTD02/Sensor_names"
# topic03 = "IoTD03/Sensor_names"
# topic04 = "IoTD01/Sensor_names"
# topic04 = "general_data01"
# topic05 = "general_data02"
# topic06 = "general_data03"
# askSensorDetails()

# print(topic)
# print(topic02)
# sub.callback(on_message_print, [topic01,topic02,topic03,topic04,topic05,topic06], hostname=HOST, port=PORT)

def askForOptions():
    print("1. General data")
    print("2. Get specific data from the nodes")
    print("3. Get date range data ")
    option1 = input("Enter the option  ")
    if(option1==str(1)):
        prepareForPublish1("some data","NQ_to_CADS_GeneralData01",Cloud_ADS_pub)
        # print("1. Node01")
        # print("2. Node02")
        # print("3. Node03")
        # a=list(map(int,input("Enter the option  ").split()))
        # for x in range(0,len(a)):
        #     if(a[x]==1):
        #         prepareForPublish1("some data","NQ_to_CADS_GeneralData01",Cloud_ADS_pub)
        #     elif(a[x]==2):
        #         prepareForPublish1("Node02","EDC_Q_to_V_GeneralData02",Cloud_ADS_pub)
        #     elif(a[x]==3):
        #         prepareForPublish1("Node03","EDC_Q_to_V_GeneralData03",Cloud_ADS_pub)
    elif(option1==str(2)):
        print("Enter the node to get the column details")
        print("1. Node01")
        print("2. Node02")
        print("3. Node03")
        a=list(map(int,input("Enter the option  ").split()))
        for x in range(0,len(a)):
            if(a[x]==1):
                prepareForPublish1("Node01","EDC_Q_Column_Data01_01",Cloud_ADS_pub)
            elif(a[x]==2):
                prepareForPublish1("Node02","EDC_Q_Column_Data02_01",Cloud_ADS_pub)
            elif(a[x]==3):
                prepareForPublish1("Node03","EDC_Q_Column_Data03_01",Cloud_ADS_pub)
        time.sleep(1)
        optionCol_01=input("Get the columns - y/n :  ")
        if(optionCol_01=="y"):
            b=list(map(int,input("Enter the sensor nos  ").split()))
            for x in range(0,len(b)):
                if(b[x]==1):
                    cols1=input("Enter the columns with a space  ")
                    prepareForPublish1(cols1,"EDC_Q_Column_Data01_02",Cloud_ADS_pub)
                elif(b[x]==2):
                    prepareForPublish1("PER_AIRMON_MESH1911150","EDC_Query_Column_Data02_01",Cloud_ADS_pub)
                elif(b[x]==3):
                    prepareForPublish1("PER_EMOTE_1902","EDC_Query_Column_Data03_01",Cloud_ADS_pub)
    elif(option1==str(3)):
        date1 = input("Starting date    ")
        date2 = input("Ending date  ")
        cipher_text=encrypt(Cloud_ADS_pub,(date1+","+date2))
        print(cipher_text)
        
        signature = sign(private_key,date1+","+date2)
        print(signature)
        publishResult(cipher_text+ b'signature'+signature,"NQ_to_CADS_Date_range_01")

        # print(datetime.strptime(date1, '%Y-%m-%d %H:%M:%S'))
        # print(datetime.strptime(date2, '%Y-%m-%d %H:%M:%S'))
        # print("Enter the node to get the column details")
        # print("1. Node01")
        # print("2. Node02")
        # print("3. Node03")
        # a=list(map(int,input("Enter the option  ").split()))
        # for x in range(0,len(a)):
        #     if(a[x]==1):
        #         prepareForPublish1("Node01","Node_Q_Column_Range01_01",Cloud_ADS_pub)
        #     elif(a[x]==2):
        #         prepareForPublish1("Node02","EDC_Q_Column_Range02_01",Cloud_ADS_pub)
        #     elif(a[x]==3):
        #         prepareForPublish1("Node03","EDC_Q_Column_Range03_01",Cloud_ADS_pub)
        time.sleep(1)
        # optionCol_01=input("Get the columns - y/n :  ")
        # if(optionCol_01=="y"):
        #     b=list(map(int,input("Enter the sensor nos  ").split()))
        #     for x in range(0,len(b)):
        #         if(b[x]==1):
        #             cols1=input("Enter the columns with a space  ")
        #             prepareForPublish1(cols1,"EDC_Q_Column_Data01_02",Node_validator_pub)
        #         elif(b[x]==2):
        #             prepareForPublish1("PER_AIRMON_MESH1911150","EDC_Query_Column_Data02_01",Node_validator_pub)
        #         elif(b[x]==3):
        #             prepareForPublish1("PER_EMOTE_1902","EDC_Query_Column_Data03_01",Node_validator_pub)

looping=True
while(looping):
    option1=input("Query - y/n :  ")
    if(option1=="y"):
        askForOptions()
        time.sleep(5)
    elif(option1=="n"):
        # looping==False
        cipher_text = encrypt(public_key,"exit")
        publishResult(cipher_text,"exit")
        print("exit the subscribe")
        sys.exit()
        