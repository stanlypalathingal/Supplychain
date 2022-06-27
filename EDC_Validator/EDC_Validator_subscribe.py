import time
import sys
from datetime import datetime
import paho.mqtt.client as mqtt
import paho.mqtt.subscribe as sub
import paho.mqtt.publish as pb
import datetime as dtm

from inbound_oracle import *

# HOST = sys.argv[1]  # for accepting the ip dynamically
HOST='127.0.0.1'
PORT = 1883

#pycryptodome for cryptography
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
from Crypto.Signature import pkcs1_15
from Crypto.Hash import SHA1

import hashlib

# Load its own Keys
with open('data/EDC_Validator_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())
with open('data/EDC_Validator_pub.pem', 'r') as f:
    public_key = RSA.importKey(f.read())

# Load public keys of iot devices and display node
with open('data/IoTD01_pub.pem', 'r') as f:
    pub_key_node01 = RSA.importKey(f.read())
with open('data/IoTD02_pub.pem', 'r') as f:
    pub_key_node02 = RSA.importKey(f.read())
with open('data/IoTD03_pub.pem', 'r') as f:
    pub_key_node03 = RSA.importKey(f.read())
with open('data/EDC_Display_pub.pem', 'r') as f:
    public_key_EDC_Display = RSA.importKey(f.read())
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

# function to publish
def publishResult(value,publish_topic):
    pb.single(publish_topic, value, 0, False, HOST, PORT)

#publish
def prepareForPublish1(detail,topic,key):
    cipher_text = encrypt(key,detail)
    publishResult(cipher_text,topic)

def hashing_details(mess):
    # print(mess)
    result = hashlib.sha256(mess.encode()) 
    hash=(result.hexdigest())
    return hash

# This function split the byte string of data and signature from data nodes.
def splitTheMessage(mess):
    mess1=mess.split(b'signature')
    mess =(decrypt(private_key,(mess1[0])))
    return mess,mess1[1] # first variable is message and second variable is the

def on_message_print(client, userdata, message):
    # print(message.topic)
    # mess =(decrypt(private_key,(message.payload)))
    # print(message.topic)
    if(message.topic=="IoTD01/encrypted"):
        mess,signature = splitTheMessage(message.payload)
        # print(message)
        print(mess)
        # verify_blockchain(pub_key_node01,mess,signature,public_key_EDC_Display,"Validator_Display_01/encrypted")
        if(verify_blockchain(pub_key_node01,mess,signature)):
            on_chain_data,txn_data,block_no,block_hash = push_data(hashing_details(mess))
            sending_message = mess+","+hashing_details(mess)
            sending_hash = txn_data+","+str(block_no)+","+block_hash
            cipher_text1 = encrypt(public_key_EDC_Display,sending_message)
            cipher_text2 = encrypt(public_key_EDC_Display,sending_hash)
            cipher_text3 = encrypt(public_key_EDC_Display,on_chain_data)
            # print(sending_message)
            publishResult(cipher_text1+b'message'+cipher_text2+b'message'+cipher_text3,"Validator_Display_01/encrypted")
            print("\n")
       # print(hashing_details(mess))
        # if(message.topic=="signature_node01"):
        #     print(hashing_details(mess))
        #     signature = message.payload
        #     verify(pub_key_node01,mess,signature,"Validator_Display_01/encrypted",public_key_EDC_Display)
        # # prepareForPublish1(hashing_details(mess),"Validator_Display_01/encrypted",public_key_EDC_Display)
    elif(message.topic=="signature_node01"):
        # print(hashing_details(mess))
        print(mess)
        # print("in signature")
        signature = message.payload
        # print(signature)
        verify(pub_key_node01,mess,signature,"Validator_Display_01/encrypted",public_key_EDC_Display)
    elif(message.topic=="IoTD02/encrypted"):
        # print(hashing_details(mess))
        prepareForPublish1(hashing_details(mess),"Validator_Display_02/encrypted",public_key_EDC_Display)
    elif(message.topic=="IoTD03/encrypted"):
        # print(hashing_details(mess))
        prepareForPublish1(hashing_details(mess),"Validator_Display_03/encrypted",public_key_EDC_Display)
    elif(message.topic=="EDC_Q_to_V_GeneralData01"):
        print("Received Query request for Data from  "+decrypt(private_key,(message.payload)))
        prepareForPublish1("Node01","EDC_V_N01_G_Data01",pub_key_node01)
        print("data sent to EDC query at ", datetime.now().strftime("%H:%M:%S.%f")[:-3])
    elif(message.topic=="general_data02"):
        print(decrypt(private_key,(message.payload)))
    elif(message.topic=="general_data03"):
        print(decrypt(private_key,(message.payload)))
    
    # To get the unique columns
    elif(message.topic=="EDC_Q_Column_Data01_01"):
        print("Received Query request for Data from  "+decrypt(private_key,(message.payload)))
        prepareForPublish1("Node01","EDC_V_N01_Co_Data01_01",pub_key_node01)
        print("data sent to EDC query at ", datetime.now().strftime("%H:%M:%S.%f")[:-3])
    elif(message.topic=="Column_Data02_01"):
        print(decrypt(private_key,(message.payload)))
    elif(message.topic=="Column_Data03_01"):
        print(decrypt(private_key,(message.payload)))

    # To get the values of specific columns 
    elif(message.topic=="EDC_Q_Column_Data01_02"):
        mess=decrypt(private_key,(message.payload))
        print("Received Query request for Data from  "+decrypt(private_key,(message.payload)))
        prepareForPublish1(mess,"EDC_V_N01_Co_Data01_02",pub_key_node01)
        print("data sent to EDC query at ", datetime.now().strftime("%H:%M:%S.%f")[:-3])
    elif(message.topic=="Column_Data02_02"):
        print(decrypt(private_key,(message.payload)))
    elif(message.topic=="Column_Data03_02"):
        print(decrypt(private_key,(message.payload)))
    elif(message.topic=="exit"):
        client.disconnect()

    # To get the range of columns 
    elif(message.topic=="EDC_Q_Column_Range01_01"):
        # mess=decrypt(private_key,(message.payload))
        print("Received Query request for Data from  "+decrypt(private_key,(message.payload)))
        prepareForPublish1(mess,"EDC_V_N01_Co_Range01_01",pub_key_node01)
        print("data sent to EDC query at ", datetime.now().strftime("%H:%M:%S.%f")[:-3])
    elif(message.topic=="Column_Data02_02"):
        print(decrypt(private_key,(message.payload)))
    elif(message.topic=="Column_Data03_02"):
        print(decrypt(private_key,(message.payload)))
    elif(message.topic=="exit"):
        client.disconnect()
    
    elif(message.topic=="verifier_to_validator_for_VO"):
        mess,signature = splitTheMessage(message.payload)
        if(verify_blockchain(Node_verifier_pub,mess,signature)):
            # print(mess)
            print("received request for VO")
            on_chain_data,block_hash_validator,block_no_validator = verification_object(mess)
            sending_hash1 = on_chain_data+","+str(block_no_validator)+","+block_hash_validator
            cipher_text1 = encrypt(Node_verifier_pub,sending_hash1)
            signature = sign(private_key,sending_hash1)
            publishResult(cipher_text1+ b'signature'+signature,"validator_to_verifier_with_VO")

sub.callback(on_message_print, ["IoTD01/encrypted","IoTD02/encrypted","IoTD03/encrypted",
                                "EDC_Q_to_V_GeneralData01","EDC_Q_to_V_GeneralData02","EDC_Q_to_V_GeneralData03",
                                "EDC_Q_Column_Data01_01","Column_Data02_01","Column_Data03_01",
                                "EDC_Q_Column_Data01_02","Column_Data02_02","Column_Data03_02",
                                "signature_node01","verifier_to_validator_for_VO",
                                "exit"], hostname=HOST, port=PORT)