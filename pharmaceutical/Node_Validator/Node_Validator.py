# This file contains the code for the validator node
# This node is responsible for validating the data sent by the data owner
# This node is also responsible for sending the data to the blockchain

import warnings
import paho.mqtt.subscribe as sub
import paho.mqtt.publish as pb
import paho.mqtt.client as mqtt
from threading import Thread
import pandas as pd
from inbound_oracle_validator import *
import json
from pymongo import MongoClient

warnings.filterwarnings("ignore")

# HOST = sys.argv[1]  # for accepting the ip dynamically
# Load the json file with ip addresses
with open("../mqtt_ip.json") as f:
    ip = json.load(f)
# print(config['ip_address'])
host_local = ip["local"]
host_validator = ip["validator_1"]
host_verifier = ip["host_veri_and_query_1"]
host_cloud_ads_1 = ip["cloud_ads_1"]
# ip =[host_local,host_cloud_ads_1,host_validator,host_verifier]
PORT = 1883

# at times it is may be required to print the result for verification or demonstration
# in such situations, the user can enter y to print the result
print_result = input("validator - print the result  y/n   ")

# *****************************************************************************************************************************************************
# *********** MongoDB Related Start ***********
# *****************************************************************************************************************************************************

# Mongodb connection
client = MongoClient("localhost", 27017)
DisplayDB = client["Validator_data"]  # mongo Database
DisplayData = DisplayDB["Onchain_data"]  # mongo table


# the data is stored in the mongo table in the following format
# it is assumed that the data is stored in some searchable format
#  the function accepts the data and inserts it to the respective table on MongoDB
def data_to_DB(message):
    mess_temp = message.split(",")
    mydict = {
        "uni_pro_id": mess_temp[0],
        "pro_name": mess_temp[1],
        "pro_mfg_date": mess_temp[2],
        "pro_exp_date": mess_temp[3],
        "plant": mess_temp[4],
        "prod_country": mess_temp[5],
        "weight": mess_temp[6],
        "logi_id": mess_temp[7],
        "deli_location": mess_temp[8],
        "hash": mess_temp[9],
    }

    # Insert the data to DB
    DisplayData.insert_one(mydict)


# *****************************************************************************************************************************************************
# *********** MongoDB Related End ***********
# *****************************************************************************************************************************************************


# *****************************************************************************************************************************************************
# *********** Cryptography Related Start ***********
# *****************************************************************************************************************************************************
# pycryptodome for cryptography
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
from Crypto.Signature import pkcs1_15
from Crypto.Hash import SHA1
import hashlib
from cryptography.fernet import Fernet

# defines as a null value
sym_Key = ""

# the validator receives and sends messages and hence it loads a public and private key
with open("data/Node_Validator_pvt.pem", "r") as f:
    private_key = RSA.importKey(f.read())
with open("data/Node_Validator_pub.pem", "r") as f:
    public_key = RSA.importKey(f.read())

# Load public keys of data nodes - these are used to verify the signature of the data nodes
with open("data/Node_01_pub.pem", "r") as f:
    Node01_pub = RSA.importKey(f.read())
with open("data/Node_02_pub.pem", "r") as f:
    Node02_pub = RSA.importKey(f.read())
with open("data/Node_03_pub.pem", "r") as f:
    Nodeo3_pub = RSA.importKey(f.read())

# loads the public key of the Cloud ADS.
with open("data/Node_CADS_pub.pem", "r") as f:
    Node_CADS_pub = RSA.importKey(f.read())
    # Node_storage_pub = RSA.importKey(f.read())

# loads the public key of the verifier node
with open("data/Node_verifier_pub.pem", "r") as f:
    Node_verifier_pub = RSA.importKey(f.read())


# Encryption and Decryption
def encrypt(key, data):
    # print("encrypting")
    cipher = Cipher_PKCS1_v1_5.new(key)
    # print(cipher.encrypt(data.encode()))
    return cipher.encrypt(data.encode())


def decrypt(key, data):
    decipher = Cipher_PKCS1_v1_5.new(key)
    return decipher.decrypt(data, None).decode()


# Signature and verification
def sign(pvt, message):
    digest = SHA1.new()
    digest.update(message.encode())
    signer = pkcs1_15.new(pvt)
    signature = signer.sign(digest)
    return signature


# def verify(pub, message, signature, topic, display_key):
#     # print("verify")
#     h = SHA1.new()
#     h.update(message.encode())
#     try:
#         pkcs1_15.new(pub).verify(h, signature)
#         # publishResult(str(dtm.datetime.now()),"verify_time")
#         prepareForPublish1(hashing_details(message), topic, display_key)
#         return True
#     except (ValueError, TypeError):
#         return False


def verify_blockchain(pub, message, signature):
    # print("verify")
    h = SHA1.new()
    h.update(message.encode())
    try:
        pkcs1_15.new(pub).verify(h, signature)
        return True
    except (ValueError, TypeError):
        return False


# function to create a hash of the data
# input is data itself
def hashing_details(mess):
    # print(mess)
    result = hashlib.sha256(mess.encode())
    hash = result.hexdigest()
    return hash


# *****************************************************************************************************************************************************
# *********** Cryptography Related End ***********
# *****************************************************************************************************************************************************


# the function is for sending the query results
# it has a few inputs
# 1. the file that stores the query result -infomration is sent as a file and not as a stream of data
# 2. the public key of the requester node - this is used to encrypt the symmetric key
# 3. the topic1 is used to entrypt the symmetric key and its signature at the requester node
# 4. the topic2 is used to send the encrypted file which can be opened using the symmetric key sent in the topic1
# 5. the destination IP address - this is the IP address of the requester node
# using the encryption of the file with symetric key ensure that only receiver can open it and it is created for each query
# def query_data_result(filename, pubKey, topic1, topic2, destinationIp):
#     # global time_data_send, time_file_encryption
#     f = open(filename)
#     # print("encrypt File start ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
#     # start=time.time()
#     file = f.read()
#     byteFile = bytes(file, "utf-8")
#     symKey = Fernet.generate_key()  # generate symmetric key
#     hex1 = symKey.hex()
#     # print(symKey)
#     f = Fernet(symKey)
#     fileToSend = f.encrypt(byteFile)
#     cipher_text = encrypt(pubKey, hex1)
#     signature = sign(private_key, hex1)
#     publishResult(cipher_text + b"signature" + signature, topic1, destinationIp)
#     publishResult(fileToSend, topic2, destinationIp)
#     # print("encrypt File end ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
#     # time_data_send =time.time()
#     # end=time.time()
#     # time_file_encryption = end-start
#     # print("time for file encryption is   ", time_file_encryption)
#     if print_result == "y":
#         print("sent data to query")


# *****************************************************************************************************************************************************
# *********** MQTT Related Start ***********
# *****************************************************************************************************************************************************
# function to publish
def publishResult(value, publish_topic, host):
    # print(HOST)
    # print(host)
    host = host
    pb.single(publish_topic, value, 0, False, host, PORT)


# there infomration require some preparetion before sending
#  it has a few inputs
# 1. detail -  the data to be sent
# 2. topic - the topic to which the data is sent
# 3. key - the key used to encrypt the data
# 4. host - the IP address of the receiver
def prepareForPublish1(detail, topic, key, host):
    cipher_text = encrypt(key, detail)
    publishResult(cipher_text, topic, host)


# This function split the byte string of data and signature from data nodes.
# this is to sent both information in one message. THe message has two parts
# 1. the data
# 2. the signature of the data
# they are separated by the word "signature"
def splitTheMessage(mess):
    mess1 = mess.split(b"signature")
    mess = decrypt(private_key, (mess1[0]))
    return mess, mess1[1]  # first variable is message and second variable is the


topic01 = ["pharma_node01/encrypted","IoTD02/encrypted","IoTD03/encrypted","NV_exit"]
# topic02=  ["pharma_verifier_to_validator_for_VO","pharma_veri_multi_txn_hash_sym_key","pharma_veri_multi_txn_hash_file","NV_exit"]


# there are various operations depending on from where the message is received
# this fucntion deals with informations from the data nodes
def on_message_print_1(client, userdata, message):
    # print("message received ", str(message.payload.decode("utf-8")))
    if message.topic == "pharma_node01/encrypted":
        mess, signature = splitTheMessage(message.payload)
        # print(message)
        if print_result == "y":
            print(mess)
            print("\n")
        if(verify_blockchain(Node01_pub,mess,signature)):
            on_chain_data,txn_data,block_no,block_hash = push_data(hashing_details(mess),print_result)
            sending_message = mess+","+hashing_details(mess)
            sending_hash = txn_data+","+str(block_no)+","+block_hash
            cipher_text1 = encrypt(Node_CADS_pub,sending_message)
            cipher_text2 = encrypt(Node_CADS_pub,sending_hash)
            cipher_text3 = encrypt(Node_CADS_pub,on_chain_data)
            # print(sending_message)
            publishResult(cipher_text1+b'message'+cipher_text2+b'message'+cipher_text3,"pharma_Validator_NodeCADS/encrypted",host_cloud_ads_1) # the message is used here as split key point used in the receiver
            # sending data to DB
            data_to_DB(sending_message)

    # this is used to exit the validator node and stops the mqtt substription
    elif message.topic == "NV_exit":
        if print_result == "y":
            print("Exit the Validator")
        client.disconnect()


# this fucntion deals with informations from the verifier node
# this is used to verify the information. The verifier sends the data and validator retrieve its proof from the blockchain
# def on_message_print_2(client, userdata, message):
#     global sym_Key
#     if message.topic == "pharma_verifier_to_validator_for_VO":
#         mess, signature = splitTheMessage(message.payload)
#         if verify_blockchain(Node_verifier_pub, mess, signature):
#             if print_result == "y":
#                 print(mess)
#                 print("received request for VO")
#             on_chain_data,block_hash_validator,block_no_validator = verification_object(mess,print_result) # this is the function to retrieve the proof from the blockchain
#             sending_hash1 = on_chain_data+","+str(block_no_validator)+","+block_hash_validator
#             cipher_text1 = encrypt(Node_verifier_pub,sending_hash1)
#             signature = sign(private_key,sending_hash1)
#             publishResult(cipher_text1+ b'signature'+signature,"pharma_validator_to_verifier_with_VO",host_verifier)

#     # Request for multiple verification objects
#     # there are situations where the verifier needs to verify multiple records. Fr the communication purposes they are sent as encrypted file
#     # the below conditions get the sysmetric key used to encrypt the file
#     elif message.topic == "pharma_veri_multi_txn_hash_sym_key":
#         mess, signature = splitTheMessage(message.payload)
#         print(mess)
#         if verify_blockchain(Node_verifier_pub, mess, signature):
#             # print(mess)
#             sym_Key = bytes.fromhex(mess)
#             print(sym_Key)

#     elif message.topic == "pharma_veri_multi_txn_hash_file":
#         # df_logi_dec_data = decFile_verifier(logi_veri_sym_key,message.payload)
#         f = Fernet(sym_Key)
#         mess = f.decrypt(message.payload)
#         mess = mess.decode()
#         # time_data_from_pharma = time.time()
#         # print("received data from Pharma at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])

#         dataFromCADS = open("data/vo_tx_hash.csv", "w+")
#         dataFromCADS.write(mess)
#         dataFromCADS.close()
#         df = pd.read_csv("data/vo_tx_hash.csv")
#         if print_result == "y":
#             print("received data for multiple_VO")
#         # print(df)
#         vo_blockchain = []
#         for x in range(0, len(df)):
#             if print_result == "y":
#                 print(df.iloc[x].item())
#                 print(x)
#             on_chain_data,block_hash_validator,block_no_validator = verification_object(df.iloc[x].item(),print_result)
#             my_dict = {"on_chain_data":on_chain_data,"block_no_validator":block_no_validator,"block_hash_validator":block_hash_validator}
#             vo_blockchain.append(my_dict)
#         df=pd.DataFrame()
#         df = df.append(vo_blockchain,ignore_index=True)
#         df.to_csv("data/vo_blockchain_to_logi_veri.csv",mode="w+",index=False)
#         query_data_result("data/vo_blockchain_to_logi_veri.csv",Node_verifier_pub,"p_vali_to_veri_multi_sym_key","p_vali_to_veri_multi_file",host_verifier)
#         if(print_result =="y"):
#             print(df)

#         vo_blockchain.clear()
#         df = pd.DataFrame()
#         # clearFiles()

#     elif message.topic == "NV_exit":
#         if print_result == "y":
#             print("Exit the Validator")
#         client.disconnect()

def subscribe_thread_1(topic, host1, PORT):
    # print("subscribing to topic", topic)
    sub.callback(on_message_print_1, topic, hostname=host1, port=PORT)


# def subscribe_thread_2(topic, host2, PORT):
#     sub.callback(on_message_print_2, topic, hostname=host2, port=PORT)

subscribe1 = Thread(target=subscribe_thread_1,args=(topic01,host_local,PORT,)) # Lister from the data nodes
# subscribe2 = Thread(target=subscribe_thread_2,args=(topic02,host_verifier,PORT,)) # Lister from the verifiers

subscribe1.start()
subscribe1.join()

# subscribe2.start()
# subscribe1.join()

# subscribe2.join()
# *****************************************************************************************************************************************************
# *********** MQTT Related End ***********
# *****************************************************************************************************************************************************
