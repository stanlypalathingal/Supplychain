import warnings
warnings.filterwarnings("ignore")

from threading import Thread
import pandas as pd
import time
import sys
import json
from inbound_oracle_validator import *

# HOST = sys.argv[1]  # for accepting the ip dynamically
# Load the json file with walle addresses

# Load the json file with ip addresses
import pika
with open("../common_things.json") as f:
    broker = json.load(f)

host_local = broker["host_local"]
system = broker["system"]
print_result = broker["print_result"]
mongo_host = broker["local_mongo"]
port = 5672

# print_result =input("print the result  y/n   ")

# *****************************************************************************************************************************************************
                                            # *********** MongoDB Related Start ***********
# *****************************************************************************************************************************************************
from pymongo import MongoClient
# Mongodb connection
# client = MongoClient(HOST, 27017) # monog 
client = MongoClient(mongo_host, 27017, username='root', password='root')
DisplayDB = client["Validator_data_"+system]     #mongo Database
DisplayData = DisplayDB["Onchain_data_"+system] # mongo table

def data_to_DB(message):
    mess_temp=message.split(",")
    mydict = {
        "company_id": mess_temp[0],
        "uni_pro_id": mess_temp[1],
        "pro_name": mess_temp[2],
        "pro_mfg_date": mess_temp[3],
        "pro_exp_date": mess_temp[4],
        "pharmacy": mess_temp[5],
        "hash": mess_temp[6],
    }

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
from cryptography.fernet import Fernet

sym_Key=""

# Load its own Keys
with open('data/Node_Validator_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())

# Load public keys of iot devices and display node
with open('data/Node_01_pub.pem', 'r') as f:
    Node01_pub = RSA.importKey(f.read())

with open('data/Node_CADS_pub.pem', 'r') as f:
    Node_CADS_pub = RSA.importKey(f.read())
    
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
    hash=(result.digest())
    return hash

# *****************************************************************************************************************************************************
                                                # *********** Cryptography Related End ***********
# *****************************************************************************************************************************************************


# *****************************************************************************************************************************************************
                                            # *********** RabbitMQ Related Start ***********
# *****************************************************************************************************************************************************
# function to publish
def publishResult(message,queue,host):
    connection = pika.BlockingConnection(pika.ConnectionParameters(host))
    channel = connection.channel()
    channel.queue_declare(queue=queue)
    channel.basic_publish(exchange='', routing_key=queue, body=message)
    # print("Message sent:", message)
    connection.close()


# This function split the byte string of data and signature from data nodes.
def splitTheMessage(mess):
    mess1=mess.split(b'signature')
    mess =(decrypt(private_key,(mess1[0])))
    return mess,mess1[1] # first variable is message and second variable is the


def on_message_print_1(channel, method, properties, message):
    if(method.routing_key=="node01_to_validator_"+system):
        mess,signature = splitTheMessage(message)
        # print(message)
        if(print_result == "y"):
            print(mess)
            print("\n")
        if(verify_blockchain(Node01_pub,mess,signature)):
            on_chain_data,txn_data,block_no,block_hash = push_data(hashing_details(mess),print_result)
            sending_message = mess+","+hashing_details(mess).hex()
            sending_hash = txn_data+","+str(block_no)+","+block_hash
            cipher_text1 = encrypt(Node_CADS_pub,sending_message)
            cipher_text2 = encrypt(Node_CADS_pub,sending_hash)
            cipher_text3 = encrypt(Node_CADS_pub,on_chain_data)
            # print(sending_message)
            publishResult(cipher_text1+b'message'+cipher_text2+b'message'+cipher_text3,"validator_to_CADS_"+system, host_local) # the message is used here as split key point used in the receiver
            
            # sending data to DB
            data_to_DB(sending_message)
    elif(method.routing_key =="NV_exit"):
        if print_result == "y":
            print("Exit the Validator "+system)
        channel.stop_consuming()
        time.sleep(5)
        sys.exit()

queue01 = ["node01_to_validator_"+system,"NV_exit"]
def subscribe_thread_1(queue01,host,port):
    connection = pika.BlockingConnection(pika.ConnectionParameters(host=host, port=port))
    channel = connection.channel()

    # Ensure that the queue exists
    for queue_name in queue01:
        channel.queue_declare(queue=queue_name)
        channel.basic_consume(queue=queue_name,
                              on_message_callback=on_message_print_1,
                              auto_ack=True)

    channel.basic_consume(queue=queue_name,on_message_callback=on_message_print_1,auto_ack=True)
    channel.start_consuming()

subscribe1 = Thread(target=subscribe_thread_1,args=(queue01,host_local,port)) # Lister from the data nodes

subscribe1.start()
subscribe1.join()

# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************