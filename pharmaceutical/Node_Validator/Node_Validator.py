import paho.mqtt.subscribe as sub
import paho.mqtt.publish as pb
import paho.mqtt.client as mqtt
from threading import Thread

from inbound_oracle import *

# HOST = sys.argv[1]  # for accepting the ip dynamically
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

# *****************************************************************************************************************************************************
                                            # *********** MongoDB Related Start ***********
# *****************************************************************************************************************************************************
from pymongo import MongoClient
# Mongodb connection
# client = MongoClient(HOST, 27017) # monog 
client = MongoClient('localhost', 27017)
DisplayDB = client["Validator_data"]     #mongo Database
DisplayData = DisplayDB["Onchain_data"] # mongo table

def data_to_DB(message):
    mess_temp=message.split(",")
    mydict={'uni_pro_id':mess_temp[0],'pro_name':mess_temp[1],'pro_mfg_date':mess_temp[2],'pro_exp_date':mess_temp[3], 'plant':mess_temp[4],'prod_country':mess_temp[5],'weight':mess_temp[6],'logi_id':mess_temp[7],'deli_location':mess_temp[8],'hash':mess_temp[9]}

    # Insert the data to DB
    DisplayData.insert_one(mydict)

# *****************************************************************************************************************************************************
                                                # *********** MongoDB Related End ***********
# *****************************************************************************************************************************************************


# *****************************************************************************************************************************************************
                                            # *********** Cryptography Related Start ***********
# *****************************************************************************************************************************************************
#pycryptodome for cryptography
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
from Crypto.Signature import pkcs1_15
from Crypto.Hash import SHA1

import hashlib

# Load its own Keys
with open('data/Node_Validator_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())
with open('data/Node_Validator_pub.pem', 'r') as f:
    public_key = RSA.importKey(f.read())

# Load public keys of iot devices and display node
with open('data/Node_01_pub.pem', 'r') as f:
    Node01_pub = RSA.importKey(f.read())
with open('data/Node_02_pub.pem', 'r') as f:
    Node02_pub = RSA.importKey(f.read())
with open('data/Node_03_pub.pem', 'r') as f:
    Nodeo3_pub = RSA.importKey(f.read())
with open('data/Node_storage_pub.pem', 'r') as f:
    Node_storage_pub = RSA.importKey(f.read())
with open('data/Node_verifier_pub.pem', 'r') as f:
    Node_verifier_pub = RSA.importKey(f.read())

#Encryption and Decryption
def encrypt(key,data):
    # print("encrypting")
    cipher = Cipher_PKCS1_v1_5.new(key)

    # print(cipher.encrypt(data.encode()))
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
def verify(pub,message,signature,topic,display_key):
    # print("verify")
    h = SHA1.new()
    h.update(message.encode())
    try:
        pkcs1_15.new(pub).verify(h, signature)
        # publishResult(str(dtm.datetime.now()),"verify_time")
        prepareForPublish1(hashing_details(message),topic,display_key)
        return True
    except (ValueError, TypeError):
        return False


def verify_blockchain(pub,message,signature):
    # print("verify")
    h = SHA1.new()
    h.update(message.encode())
    try:
        pkcs1_15.new(pub).verify(h, signature)
        return True
    except (ValueError, TypeError):
        return False

def hashing_details(mess):
    # print(mess)
    result = hashlib.sha256(mess.encode()) 
    hash=(result.hexdigest())
    return hash

# *****************************************************************************************************************************************************
                                                # *********** Cryptography Related End ***********
# *****************************************************************************************************************************************************


# *****************************************************************************************************************************************************
                                            # *********** MQTT Related Start ***********
# *****************************************************************************************************************************************************
# function to publish
def publishResult(value,publish_topic,host):
    # print(HOST)
    # print(host)
    host=host
    pb.single(publish_topic, value, 0, False, host, PORT)

#publish
def prepareForPublish1(detail,topic,key,host):
    cipher_text = encrypt(key,detail)
    publishResult(cipher_text,topic,host)

# This function split the byte string of data and signature from data nodes.
def splitTheMessage(mess):
    mess1=mess.split(b'signature')
    mess =(decrypt(private_key,(mess1[0])))
    return mess,mess1[1] # first variable is message and second variable is the


topic01 = ["pharma_IoTD01/encrypted","IoTD02/encrypted","IoTD03/encrypted","NV_exit"]
topic02=  ["pharma_verifier_to_validator_for_VO","NV_exit"]

def on_message_print_1(client, userdata, message):
    if(message.topic=="pharma_IoTD01/encrypted"):
        mess,signature = splitTheMessage(message.payload)
        # print(message)
        if(print_result=="y"):
            print(mess)
            print("\n")
        if(verify_blockchain(Node01_pub,mess,signature)):
            on_chain_data,txn_data,block_no,block_hash = push_data(hashing_details(mess),print_result)
            sending_message = mess+","+hashing_details(mess)
            sending_hash = txn_data+","+str(block_no)+","+block_hash
            cipher_text1 = encrypt(Node_storage_pub,sending_message)
            cipher_text2 = encrypt(Node_storage_pub,sending_hash)
            cipher_text3 = encrypt(Node_storage_pub,on_chain_data)
            # print(sending_message)
            publishResult(cipher_text1+b'message'+cipher_text2+b'message'+cipher_text3,"pharma_Validator_Display_01/encrypted",host_cloud_ads_1) # the message is used here as split key point used in the receiver
            # sending data to DB
            data_to_DB(sending_message)
            
    elif(message.topic=="NV_exit"):
        print("Exit the Validator")
        client.disconnect()

def on_message_print_2(client, userdata, message):    
    if(message.topic=="pharma_verifier_to_validator_for_VO"):
        mess,signature = splitTheMessage(message.payload)
        if(verify_blockchain(Node_verifier_pub,mess,signature)):
            if(print_result=="y"):
                print(mess)
            print("received request for VO")
            on_chain_data,block_hash_validator,block_no_validator = verification_object(mess,print_result)
            sending_hash1 = on_chain_data+","+str(block_no_validator)+","+block_hash_validator
            cipher_text1 = encrypt(Node_verifier_pub,sending_hash1)
            signature = sign(private_key,sending_hash1)
            publishResult(cipher_text1+ b'signature'+signature,"pharma_validator_to_verifier_with_VO",host_verifier)

    elif(message.topic=="NV_exit"):
        print("Exit the Validator")
        client.disconnect()
def subscribe_thread_1(topic,host1,PORT):
    sub.callback(on_message_print_1, topic, hostname=host1, port=PORT)
def subscribe_thread_2(topic,host2,PORT):
    sub.callback(on_message_print_2, topic, hostname=host2, port=PORT)

subscribe1 = Thread(target=subscribe_thread_1,args=(topic01,host_local,PORT,)) # Lister from the data nodes
subscribe2 = Thread(target=subscribe_thread_2,args=(topic02,host_verifier,PORT,)) # Lister from the verifiers

subscribe1.start()
subscribe2.start()
subscribe1.join()

subscribe2.join()
# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************