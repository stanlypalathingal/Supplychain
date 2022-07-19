# import pandas as pd
# import sys
# import time
print_result =input("print the result  yes/no   ")

# *****************************************************************************************************************************************************
                                            # *********** MongoDB Related Start ***********
# *****************************************************************************************************************************************************
from lib2to3.pgen2.pgen import generate_grammar
from pymongo import MongoClient
# Mongodb connection
# client = MongoClient(HOST, 27017) # monog 
client = MongoClient('localhost', 27017)
DisplayDB = client["Supply_chain"]     #mongo Database
DisplayData = DisplayDB["supplychain_data"] # mongo table

def data_to_DB(message):
    mess,hashes,on_chain_data = splitTheMessage(message.payload)
    mess_temp=mess.split(",")
    hash_temp=hashes.split(",")
    # result = hashlib.sha256(mess.encode()) 
    # hash=(result.hexdigest())
    # print(mess+","+hash)
    mydict={'Sensor':mess_temp[0],'Type':mess_temp[1],'Units':mess_temp[2],'time':mess_temp[3], 'Value':mess_temp[4],'Flag':mess_temp[5],'hash':mess_temp[6],
            'on_chain_data':on_chain_data,'Txn_hash':hash_temp[0],'block_no':hash_temp[1],'block_hash':hash_temp[2]}

    # mydict = {'Order Date':mess_temp[0],'Origin Port':mess_temp[1],'Carrier':mess_temp[2], 'Service Level':mess_temp[3], 'Plant Code':mess_temp[4], 
    #             'Destination Port':mess_temp[5], 'Unit quantity':mess_temp[6], 'Weight':mess_temp[7],'hash':mess_temp[8],
    #             'on_chain_data':on_chain_data,'Txn_hash':hash_temp[0],'block_no':hash_temp[1],'block_hash':hash_temp[2]}
    print(mess+","+on_chain_data+","+hashes)
    # Insert the data to DB
    DisplayData.insert_one(mydict)

# *****************************************************************************************************************************************************
                                                # *********** MongoDB Related End ***********
# *****************************************************************************************************************************************************

# *****************************************************************************************************************************************************
                                            # *********** Cryptography Related Start ***********
# *****************************************************************************************************************************************************
# #pycryptodome for cryptography
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
from Crypto.Hash import SHA1
from Crypto.Signature import pkcs1_15
import hashlib

# Load the keys
with open('data/Node_storage_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())
with open('data/Node_verifier_pub.pem', 'r') as f:
    Node_verifier_pub = RSA.importKey(f.read())
with open('data/Node_Query_pub.pem', 'r') as f:
    Node_query_pub = RSA.importKey(f.read())
# with open('data/IoTD01_pub.pem', 'r') as f:
#     pub_key01 = RSA.importKey(f.read())
# with open('data/IoTD02_pub.pem', 'r') as f:
#     pub_key02 = RSA.importKey(f.read())
# with open('data/IoTD03_pub.pem', 'r') as f:
#     pub_key03 = RSA.importKey(f.read())

#Encryption adn Decryption
def encrypt(key,data):
    cipher = Cipher_PKCS1_v1_5.new(key)
    return cipher.encrypt(data.encode())
def decrypt(key,data):
    decipher = Cipher_PKCS1_v1_5.new(key)
    return decipher.decrypt(data, None).decode()

# Hash function
def hashing_details(mess):
    # print(mess)
    result = hashlib.sha256(mess.encode()) 
    hash=(result.hexdigest())
    return hash

# Signature 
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
        # publishResult(str(dtm.datetime.now()),"verify_time")
        # prepareForPublish(hashing_details(message),topic,display_key)
        return True
    except (ValueError, TypeError):
        return False


# This function split the byte string of data and signature from data nodes.
def splitTheMessage(mess):
    mess1=mess.split(b'message')
    mess_1 =(decrypt(private_key,(mess1[0])))
    mess_2 =(decrypt(private_key,(mess1[1])))
    mess_3 =(decrypt(private_key,(mess1[2])))
    return mess_1,mess_2,mess_3 # first variable is message and second variable is the

def splitTheMessage1(mess):
    print(mess)
    mess1=mess.split(b'signature')
    # print(mess1)
    # print(mess1[0])
    mess =(decrypt(private_key,(mess1[0])))
    # print(mess)
    return mess,mess1[1] # first variable is message and second variable is the

# *****************************************************************************************************************************************************
                                                # *********** Cryptography Related End ***********
# *****************************************************************************************************************************************************


## *****************************************************************************************************************************************************
                                            # *********** MQTT Related Start ***********
# *****************************************************************************************************************************************************
import paho.mqtt.subscribe as sub
import paho.mqtt.publish as pb
# HOST = sys.argv[1]
HOST='127.0.0.1'
PORT = 1883

# f = open("data/data.csv", "w+")
# f.truncate()
# f.close()
# print("client created")
    
topic01 = "Validator_Display_01/encrypted"
topic02 = "Validator_Display_02/encrypted"
topic03 = "Validator_Display_03/encrypted"
topic04 = "verifier_to_display_for VO"

# function to publish
def publishResult(value,publish_topic):
    pb.single(publish_topic, value, 0, False, HOST, PORT)

def on_message_print(client, userdata, message):
    # print(message)
    if(message.topic == "Validator_Display_01/encrypted"):
        data_to_DB(message)
    elif(message.topic =="Validator_Display_01/encrypted"):
        data_to_DB(message)
    elif(message.topic =="Validator_Display_01/encrypted"):
        data_to_DB(message)
    elif(message.topic =="verifier_to_storage_for_VO"):
        received_message = decrypt(private_key,message.payload)
        print("received data to be verified   :", received_message)
        hash_value = hashing_details(received_message)
        if(print_result=="yes"):
            print(hash_value)
        mongo_query_prepare= {"hash": hash_value}

        # Pymongo cursor does not get stored. THis is to check the presentc of value in the DB
        # even assigned, it will point back to the original variable.
        if (len(list(DisplayData.find(mongo_query_prepare)))) ==0:
            cipher_text = encrypt(Node_verifier_pub,"This value or data not present / available ")
            signature = sign(private_key,"This value or data not present / available ")
            print("Value Not present in the DB")
            publishResult(cipher_text+b'signature'+signature,"storage_to_verifier_No_VO")
        mongo_query_execute=DisplayData.find(mongo_query_prepare)
        for x in mongo_query_execute:
            # print(x)
            if(print_result == "yes"):
                print("On-chain Data     :", x["on_chain_data"])
                print("Transaction hash  :", x["Txn_hash"])  # return the same result as that of the result variable
                print("block hash        :", x["block_hash"])
                print("block Number :",x["block_no"])
                print("\n")
            # sending_hash = x["Txn_hash"]+","+x["block_no"]+","+x["block_hash"]
            sending_hash = x["on_chain_data"]+","+ x["Txn_hash"]+","+x["block_no"]+","+x["block_hash"]
            cipher_text = encrypt(Node_verifier_pub,sending_hash)
            signature = sign(private_key,sending_hash)
            publishResult(cipher_text+b'signature'+signature,"storage_to_verifier_VO")
    elif(message.topic=="NQ_to_CADS_GeneralData01"):
        print("Received Query request for "+decrypt(private_key,(message.payload)))
        mongo_query_prepare_general={"Sensor":"PER_AIRMON_MESH1911150"}
        for x in DisplayData.find(mongo_query_prepare_general):
            general_result = x["Sensor"]+","+x["Type"]+","+x["Units"]+","+x["time"]+","+x["Value"]+","+x["Flag"]+","+x["hash"]
            # print(general_result)
            cipher_text = encrypt(Node_query_pub,general_result)
            signature = sign(private_key,general_result)
            publishResult(cipher_text+b'signature'+signature,"CADS_to_NQ_GeneralData01")
        # prepareForPublish1("Node01","EDC_V_N01_G_Data01",Node01_pub)
        # print("data sent to EDC query at ", datetime.now().strftime("%H:%M:%S.%f")[:-3])
    elif(message.topic=="NQ_to_CADS_Date_range_01"):
        # print("Received Query request for "+decrypt(private_key,(message.payload)))
        mess,signature = splitTheMessage1(message.payload)
        if(verify(Node_query_pub,mess,signature)):
            print(mess)
        # mongo_query_prepare_general={"Sensor":"PER_AIRMON_MESH1911150"}
        # for x in DisplayData.find(mongo_query_prepare_general):
        #     general_result = x["Sensor"]+","+x["Type"]+","+x["Units"]+","+x["time"]+","+x["Value"]+","+x["Flag"]+","+x["hash"]
        #     # print(general_result)
        #     cipher_text = encrypt(Node_query_pub,general_result)
        #     signature = sign(private_key,general_result)
        #     publishResult(cipher_text+b'signature'+signature,"CADS_to_NQ_GeneralData01")
sub.callback(on_message_print, ["Validator_Display_01/encrypted","Validator_Display_02/encrypted","Validator_Display_02/encrypted",
                                "NQ_to_CADS_GeneralData01",
                                "NQ_to_CADS_Date_range_01",
                                "verifier_to_storage_for_VO"], hostname=HOST, port=PORT)

# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************

