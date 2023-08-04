import warnings
warnings.filterwarnings("ignore")

# import requests as r
import pandas as pd
import time
import sys
from datetime import datetime
from csv import reader
# from datetime import date
# import datetime as day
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
from Crypto.Hash import SHA1
from Crypto.Signature import pkcs1_15
from cryptography.fernet import Fernet
sym_Key = ""

# Load the Keys
with open('data/Node_verifier_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())
with open('data/Node_verifier_pub.pem', 'r') as f:
    public_key = RSA.importKey(f.read())
with open('data/Node_Validator_pub.pem', 'r') as f:
    public_key_Node_Validator = RSA.importKey(f.read())
with open('data/Node_Display_pub.pem', 'r') as f:
    pub_CADS = RSA.importKey(f.read())
with open('data/Node_verifier_pub.pem', 'r') as f:
    pub_logi_verifier = RSA.importKey(f.read())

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
# def prepareForPublish1(detail,topic,key,host):
#     cipher_text = encrypt(key,detail)
#     # print(detail)
#     # print(topic)
#     publishResult(cipher_text,topic,host)
def encFile(filename,key,topic1,topic2,destinationIp):
    # global time_pharma_to_logi
    start=time.time()
    f=open(filename)
    file=f.read()
    byteFile= bytes(file,"utf-8")
    symKey=Fernet.generate_key() # generate symmetric key
    hex1=symKey.hex()
    # print(symKey)
    f=Fernet(symKey)
    fileToSend = f.encrypt(byteFile)
    cipher_text = encrypt(key,hex1)
    signature = sign(private_key,hex1)
    publishResult(cipher_text+b'signature'+signature,topic1,destinationIp)
    # print("send key")
    time.sleep(1)
    publishResult(fileToSend,topic2,destinationIp)
    # time_pharma_to_logi= time.time()
    # print("sent file to query")
    end=time.time()
    # print("file encryption time  ",end-start)
# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************

def askForData():
    print("1. Single data verification ")
    print("2. Multiple data Verification ")
    # print("3. Benchmarking process ")
    option1 = input("Enter the option  ")
    if(option1==str(1)):
        data_for_verification = input("Enter the data to be verified  ")
        mess=data_for_verification.split(",")
        # result_1=mess[0]+","+mess[1]+","+mess[2]+","+mess[3]+","+mess[4]+","+mess[5]+","+mess[6]+","+mess[7]+","+mess[8]
        data_logistics = mess[0]+","+mess[7]

        cipher_text = encrypt(pub_CADS,data_for_verification)
        signature = sign(private_key,data_for_verification)
        # print("Send data to be verified at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
        
        publishResult(cipher_text+b'signature'+signature,"pharma_verifier_to_storage_for_VO",host_cloud_ads_1)
        # prepareForPublish1(data_for_verification,"pharma_verifier_to_storage_for_VO",public_key_Node_Display,host_cloud_ads_1)
    
        # for the logistic data verification 
        cipher_text1 = encrypt(pub_logi_verifier,data_logistics)
        signature1 = sign(private_key,data_logistics)
        publishResult(cipher_text1+b'signature'+signature1,"pharma_to_logi_verifier_for_VO",host_cloud_ads_1)
        publishResult(str(time.time()),"NVer_query_sent",host_local)
        print("\n")
    elif(option1==str(2)):
        no_records = input("Number of records : ")
        df_temp=pd.read_csv("data/pharmaceutical.csv",header=0)
        df_temp=df_temp[0:2500]
        df= df_temp.sample(n=int(no_records))
        start_process= time.time()
        df.to_csv("data/verification_file.csv",index=False,mode="w")
        # print("\nProcess started at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
        # df=pd.read_csv("data/verification_file.csv",header = 0)
        df.drop(["pro_name","pro_mfg_date","pro_exp_date","plant","prod_country","weight","deli_location"],axis=1, inplace=True)
        df.to_csv("data/verification_to_logistics.csv",index=False,mode="w")
        # print("\nPreparation completed at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
        file_pre = time.time()
        encFile("data/verification_file.csv", pub_CADS, "pharma_multi_veri_to_cads_symKey","pharma_multi_veri_to_cads_file",host_cloud_ads_1)
        enc_file1 = time.time()
        # print("\nFile sent to pharma at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
        encFile("data/verification_to_logistics.csv",pub_logi_verifier, "pharma_multi_veri_to_logiV_symKey","pharma_multi_veri_to_logiV_file",host_cloud_ads_1)
        enc_file2 = time.time()
        
        bencmarking = str(start_process) +","+ str(file_pre)+","+ str(enc_file1)+","+str(enc_file2)
        publishResult(bencmarking,"NVer_query_sent_multi",host_local)
        # print("\nFile sent to logi at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
        # print(len(df))
        time.sleep(1)

    

# looping=True
# while(looping):
#     option1=input("\nVerification of Data - y/n :  ")
#     if(option1=="y"):
#         askForData()
#         time.sleep(5)
#     elif(option1=="n"):
#         # looping==False
#         # cipher_text = encrypt(public_key,"exit")
#         # publishResult(cipher_text,"exit")
#         print("exit the subscribe")
#         sys.exit()
        