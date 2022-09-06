import time
import sys
from subprocess import call
from  threading import Thread
import paho.mqtt.publish as pb
from datetime import datetime

# Load the json file with walle addresses
import json
with open('../mqtt_ip.json') as f:
    ip=json.load(f)
host_local=ip["local"]
host_validator=ip["validator_1"]
host_verifier = ip["host_veri_and_query_1"]
host_cloud_ads_1 = ip["cloud_ads_1"]
# ip =[host_local,host_cloud_ads_1,host_validator,host_verifier]
PORT = 1883

class subscribe(Thread):
    def run(self):
        call(["python3", "Node_Query_subscribe.py"])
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
def publishResult(value,publish_topic,host):
    pb.single(publish_topic, value, 0, False, host, PORT)

# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************

def askForOptions():
    print("1. General data")
    print("2. Get date range data ")
    print("3. Get date range query of specific variables ")
    print("4. Benchmarking ")
    option1 = input("\nEnter the option  ")
    if(option1==str(1)):
        unique_id = input("Enter the medicine id    ")
        cipher_text=encrypt(Cloud_ADS_pub,unique_id)    
        signature = sign(private_key,unique_id)
        publishResult(cipher_text+ b'signature'+signature,"pharma_NQ_to_CADS_GeneralData01",host_cloud_ads_1)
        publishResult(str(time.time()),"NQ_query_sent",host_local)
        # print("\nSend specific request for data at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])      
    elif(option1==str(2)):
        access_control = input("provide access id   ")
        if(access_control == ("sany05")):
            date1 = input("Starting date (yyyy-mm-dd) :  ")
            date2 = input("Ending date (yyyy-mm-dd)   :  ")
            cipher_text=encrypt(Cloud_ADS_pub,(date1+","+date2))    
            signature = sign(private_key,date1+","+date2)
            publishResult(cipher_text+ b'signature'+signature,"pharma_NQ_to_CADS_Date_range_01",host_cloud_ads_1)
            publishResult(str(time.time()),"NQ_query_sent",host_local)
            # print("\nSend range request for data at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])          
        # time.sleep(1)
        else:
            print("Invalid access id")
    elif(option1==str(3)):
        access_control = input("provide access id   ")
        if(access_control == ("sany05")):
            date1 = input("Starting date (yyyy-mm-dd) :  ")
            date2 = input("Ending date (yyyy-mm-dd)   :  ")
            variable = input("Enter the name of Medicine    :  ")
            cipher_text=encrypt(Cloud_ADS_pub,(date1+","+date2+","+variable))    
            signature = sign(private_key,(date1+","+date2+","+variable))
            publishResult(cipher_text+ b'signature'+signature,"pharma_NQ_to_CADS_Date_variable_01",host_cloud_ads_1) 
            publishResult(str(time.time()),"NQ_query_sent",host_local)
            # print("\nSend range and variable request for data at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])         
        # time.sleep(1)
        else:
            print("Invalid access id")
    elif(option1==str(4)):
        access_control = input("provide access id   ")
        if(access_control == ("sany05")):
            no_or_records = input("Number of records    : ")
            cipher_text=encrypt(Cloud_ADS_pub,no_or_records)    
            signature = sign(private_key,no_or_records)
            publishResult(cipher_text+ b'signature'+signature,"pharma_NQ_to_CADS_benchmark_1",host_cloud_ads_1) 
            publishResult(str(time.time()),"NQ_query_sent",host_local)
            # print("\nSend range and variable request for data at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])         
        # time.sleep(1)
        else:
            print("Invalid access id")
looping=True
while(looping):
    option1=input("\nQuery - y/n :  ")
    if(option1=="y"):
        askForOptions()
        time.sleep(5)
    elif(option1=="n"):
        # looping==False
        publishResult("exit the subscribe","NQ_exit",host_local)
        publishResult("exit the subscribe","NQ_exit",host_cloud_ads_1)

        publishResult("exit the subscribe","NV_exit",host_local)
        print("exit the subscribe Validator")

        publishResult("exit the subscribe","CADS_exit",host_local)
        print("exit the subscribe cloud ADS")

        publishResult("exit the subscribe","NVer_exit",host_local)
        publishResult("exit the subscribe","NVer_exit",host_cloud_ads_1)
        publishResult("exit the subscribe","NVer_exit",host_validator)
        print("exit the subscribe verifier")
        looping==False
        sys.exit()        