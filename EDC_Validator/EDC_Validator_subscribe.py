import time
import sys
from datetime import datetime
import paho.mqtt.client as mqtt
import paho.mqtt.subscribe as sub
import paho.mqtt.publish as pb
import datetime as dtm

from oracle import store_results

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


def verify_blockchain(pub,message,signature,topic,display_key):
    # print("verify")
    h = SHA1.new()
    h.update(message.encode())
    try:
        pkcs1_15.new(pub).verify(h, signature)
        # publishResult(str(dtm.datetime.now()),"verify_time")
        prepareForPublish1(message+","+hashing_details(message),topic,display_key)
        store_results(hashing_details(message))
        print("\n")
        return True
    except (ValueError, TypeError):
        return False

# function to publish
def publishResult(value,publish_topic):
    pb.single(publish_topic, value, 0, False, HOST, PORT)


#publish
def prepareForPublish1(detail,topic,key):
    # print(detail)
    cipher_text = encrypt(key,detail)
    publishResult(cipher_text,topic)

def hashing_details(mess):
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
        verify_blockchain(pub_key_node01,mess,signature,"Validator_Display_01/encrypted",public_key_EDC_Display)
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

# topic_terminate="exit"
# topic01 = "IoTD01/encrypted"
# topic02 = "IoTD02/encrypted"
# topic03 = "IoTD03/encrypted"

# topic04 = "general_data01"
# topic05 = "general_data02"
# topic06 = "general_data03"

# topic07 = "Column_Data01_01"
# topic08 = "Column_Data02_01"
# topic09 = "Column_Data03_01"

# topic10 = "Column_Data01_02"
# topic11 = "Column_Data02_02"
# topic12 = "Column_Data03_02"

# with open('data/IoTD01_pub.pem', 'r') as f:
#     pub_key01 = RSA.importKey(f.read())
# with open('data/IoTD02_pub.pem', 'r') as f:
#     pub_key02 = RSA.importKey(f.read())
# with open('data/IoTD03_pub.pem', 'r') as f:
#     pub_key03 = RSA.importKey(f.read())

# sub.callback(on_message_print, [topic01,topic02,topic03,topic04,topic05,topic06,topic07,topic08,topic09,
#                                 topic10,topic11,topic12,topic_terminate], hostname=HOST, port=PORT)

sub.callback(on_message_print, ["IoTD01/encrypted","IoTD02/encrypted","IoTD03/encrypted",
                                "EDC_Q_to_V_GeneralData01","EDC_Q_to_V_GeneralData02","EDC_Q_to_V_GeneralData03",
                                "EDC_Q_Column_Data01_01","Column_Data02_01","Column_Data03_01",
                                "EDC_Q_Column_Data01_02","Column_Data02_02","Column_Data03_02",
                                "signature_node01","exit"], hostname=HOST, port=PORT)