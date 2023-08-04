import warnings
warnings.filterwarnings("ignore")

import paho.mqtt.subscribe as sub
import paho.mqtt.publish as pb
import paho.mqtt.client as mqtt
from threading import Thread
import pandas as pd
# import csv

from inbound_oracle_miner import *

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
host_remote_query = ip["host_veri_and_query_2"]

# ip =[host_local,host_cloud_ads_1,host_validator,host_verifier]
PORT = 1883

print_result =input("print the result  y/n   ")

# # *****************************************************************************************************************************************************
#                                             # *********** MongoDB Related Start ***********
# # *****************************************************************************************************************************************************
# from pymongo import MongoClient
# # Mongodb connection
# # client = MongoClient(HOST, 27017) # monog 
# client = MongoClient('localhost', 27017)
# DisplayDB = client["Validator02"]     #mongo Database
# DisplayData = DisplayDB["Onchain_data2"] # mongo table

# def data_to_DB(message):
#     mess_temp=message.split(",")
#     mydict={'logi_id':mess_temp[0],'uni_pro_id':mess_temp[1],'date_rec':mess_temp[2],'date_deli':mess_temp[3], 'deli_location':mess_temp[4],'hash':mess_temp[5]}

#     # Insert the data to DB
#     DisplayData.insert_one(mydict)

# # *****************************************************************************************************************************************************
#                                                 # *********** MongoDB Related End ***********
# # *****************************************************************************************************************************************************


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
with open('data/Logi_Node_miner_1_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())
with open('data/Logi_Node_miner_1_pub.pem', 'r') as f:
    public_key = RSA.importKey(f.read())

# # Load public keys of iot devices and display node
# with open('data/Node_01_pub.pem', 'r') as f:
#     Node01_pub = RSA.importKey(f.read())
# with open('data/Node_02_pub.pem', 'r') as f:
#     Node02_pub = RSA.importKey(f.read())
# with open('data/Node_03_pub.pem', 'r') as f:
#     Nodeo3_pub = RSA.importKey(f.read())

# with open('data/Node_storage_pub.pem', 'r') as f:
#     Node_storage_pub = RSA.importKey(f.read())

with open('data/Node_verifier_pub.pem', 'r') as f:
    Node_verifier_pub = RSA.importKey(f.read())
with open('data/Node_verifier_pub.pem', 'r') as f:
    pub_remote_node_verifier = RSA.importKey(f.read())
    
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
    hash=(result.hexdigest())
    return hash

def query_data_result(filename,pubKey,topic1,topic2,destinationIp):
    # global time_data_send, time_file_encryption
    f=open(filename)
    # print("encrypt File start ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
    # start=time.time()
    file=f.read()
    byteFile= bytes(file,"utf-8")
    symKey=Fernet.generate_key() # generate symmetric key
    hex1=symKey.hex()
    # print(symKey)
    f=Fernet(symKey)
    fileToSend = f.encrypt(byteFile)
    cipher_text = encrypt(pubKey,hex1)
    signature = sign(private_key,hex1)
    publishResult(cipher_text+b'signature'+signature,topic1,destinationIp)
    publishResult(fileToSend,topic2,destinationIp)
    # print("encrypt File end ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
    # time_data_send =time.time()
    # end=time.time()
    # time_file_encryption = end-start
    # print("time for file encryption is   ", time_file_encryption)
    if(print_result=="y"):
        print("sent data to query")

# def clearFiles(file):
# 	f = open(file, "w")
# 	f.truncate()
# 	f.close()
def file_decrypt(sym_key,message,filename):
    f=Fernet(sym_key)
    # print("decrypting file")
    # print(f)
    mess= (f.decrypt(message))
    mess=mess.decode()
    
    dataFromCADS=open(filename,"w+")
    dataFromCADS.write(mess)
    dataFromCADS.close()
# *****************************************************************************************************************************************************
                                                # *********** Cryptography Related End ***********
# *****************************************************************************************************************************************************


# *****************************************************************************************************************************************************
                                            # *********** MQTT Related Start ***********
# *****************************************************************************************************************************************************
# function to publish
def publishResult(value,publish_topic,host):
    host=host
    pb.single(publish_topic, value, 0, False, host, PORT)

# This function split the byte string of data and signature from data nodes.
def splitTheMessage(mess):
    mess1=mess.split(b'signature')
    mess =(decrypt(private_key,(mess1[0])))
    return mess,mess1[1] # first variable is message and second variable is the


# topic01 = ["logi_dataNode_to_validator","logi_NV_exit"]
topic02=  [
        #     "logi_verifier_to_validator_for_VO",
           "logi_veri_multi_txn_hash_sym_key",
           "logi_veri_multi_txn_hash_file",
            # "logi_veri_multi_txn_hash_p_sym_key",
            # "logi_veri_multi_txn_hash_p_file",
            "logi_NV_exit"]
# topic03=  ["pharma_verifier_to_logi_validator_for_VO","logi_NV_exit"]

# def on_message_print_1(client, userdata, message):
#     if(message.topic=="logi_dataNode_to_validator"):
#         mess,signature = splitTheMessage(message.payload)
#         # print(message)
#         if(print_result == "y"):
#             print(mess)
#         if(verify_blockchain(Node01_pub,mess,signature)):
#             on_chain_data,txn_data,block_no,block_hash = push_data(hashing_details(mess),print_result)
#             sending_message = mess+","+hashing_details(mess)
#             sending_hash = txn_data+","+str(block_no)+","+block_hash
#             cipher_text1 = encrypt(Node_storage_pub,sending_message)
#             cipher_text2 = encrypt(Node_storage_pub,sending_hash)
#             cipher_text3 = encrypt(Node_storage_pub,on_chain_data)
#             # print(sending_message)
#             publishResult(cipher_text1+b'message'+cipher_text2+b'message'+cipher_text3,"logi_validator_to_cloudADS",host_cloud_ads_1) # the message is used here as split key point used in the receiver
            
#             # sending data to DB
#             data_to_DB(sending_message)
#             print("\n")
#     elif(message.topic=="logi_NV_exit"):
#         client.disconnect()
#         print("exit from logi_Validator")

def on_message_print_2(client, userdata, message):    
    global sym_Key
    # print(message.topic)
    # if(message.topic=="logi_verifier_to_validator_for_VO"):
    #     # print("received request for VO")
    #     # print(message.payload)
    #     mess,signature = splitTheMessage(message.payload)
    #     # print(mess)
    #     if(verify_blockchain(Node_verifier_pub,mess,signature)):
    #         # print(mess)
    #         if(print_result == "y"):
    #             print(mess)
    #             print("received request for VO")
    #         on_chain_data,block_hash_validator,block_no_validator = verification_object(mess,print_result)
    #         sending_hash1 = on_chain_data+","+str(block_no_validator)+","+block_hash_validator
    #         cipher_text1 = encrypt(Node_verifier_pub,sending_hash1)
    #         signature = sign(private_key,sending_hash1)
    #         publishResult(cipher_text1+ b'signature'+signature,"logi_validator_to_verifier_with_VO",host_verifier)
    #     print("\n")


    # Request for multiple verification objects
    if(message.topic =="logi_veri_multi_txn_hash_sym_key"):
        mess,signature = splitTheMessage(message.payload)
        # print(mess)
        if(verify_blockchain(Node_verifier_pub,mess,signature)):
            # print(mess)
            sym_Key= bytes.fromhex(mess)

    elif(message.topic =="logi_veri_multi_txn_hash_file"):
        # df_logi_dec_data = decFile_verifier(logi_veri_sym_key,message.payload)
        time.sleep(1)
        # print(sym_Key)
        file_decrypt(sym_Key,message.payload,"data/vo_tx_hash.csv")
        
        df=pd.read_csv("data/vo_tx_hash.csv",header=None)
        # print("received data for multiple_VO")
        print(df)
        vo_blockchain= []
        for x in range(0,len(df)):
            if(print_result =="y"):
                print(df.iloc[x].item())
                # print(x)
            
            on_chain_data,block_hash_validator,block_no_validator,tx_hash = verification_object(df.iloc[x].item(),print_result)
            my_dict = {"on_chain_data":on_chain_data,"Txn_hash":tx_hash}
            vo_blockchain.append(my_dict)
        df=pd.DataFrame()
        df = df.append(vo_blockchain,ignore_index=True)
        df.to_csv("data/vo_blockchain_to_logi_veri.csv",mode="w+",index=False)
        query_data_result("data/vo_blockchain_to_logi_veri.csv",Node_verifier_pub,"vali_to_veri_multi_sym_key","vali_to_veri_multi_file",host_verifier)
        if(print_result =="y"):
            print(df)

        vo_blockchain.clear()
        df=pd.DataFrame()
        # clearFiles()

    # # Request for multiple verification objects for pharma request
    # elif(message.topic =="logi_veri_multi_txn_hash_p_sym_key"):
    #     mess,signature = splitTheMessage(message.payload)
    #     # print(mess)
    #     if(verify_blockchain(Node_verifier_pub,mess,signature)):
    #         # print(mess)
    #         sym_Key= bytes.fromhex(mess)

    # elif(message.topic =="logi_veri_multi_txn_hash_p_file"):
    #     # df_logi_dec_data = decFile_verifier(logi_veri_sym_key,message.payload)
    #     file_decrypt(sym_Key,message.payload,"data/vo_tx_hash.csv")
        
    #     df=pd.read_csv("data/vo_tx_hash.csv",header = 0)
    #     # print("received data for multiple_VO")
    #     # print(df)
    #     vo_blockchain= []
    #     for x in range(0,len(df)):
    #         if(print_result =="y"):
    #             print(df.iloc[x].item())
    #             # print(x)
            
    #         try:
    #             on_chain_data,block_hash_validator,block_no_validator = verification_object(df.iloc[x].item(),print_result)
    #             my_dict = {"on_chain_data":on_chain_data,"block_no_validator":block_no_validator,"block_hash_validator":block_hash_validator}
    #             vo_blockchain.append(my_dict)
    #         except:
    #             print(df.iloc[x].item(), "  is not present in the blockchain")
    #     df=pd.DataFrame()
    #     df = df.append(vo_blockchain,ignore_index=True)
    #     df.to_csv("data/vo_blockchain_to_logi_veri.csv",mode="w+",index=False)
    #     query_data_result("data/vo_blockchain_to_logi_veri.csv",Node_verifier_pub,"vali_to_veri_multi_p_sym_key","vali_to_veri_multi_p_file",host_verifier)
    #     if(print_result =="y"):
    #         print(df)

    #     vo_blockchain.clear()
    #     df=pd.DataFrame()
    #     # clearFiles()

    elif(message.topic=="logi_NV_exit"):
        client.disconnect()
        print("exit from logi_Validator")
    
# For the verificaiton in the pharma
# def on_message_print_3(client, userdata, message):    
#     if(message.topic=="pharma_verifier_to_logi_validator_for_VO"):
#         mess,signature = splitTheMessage(message.payload)
#         # if(print_result == "y"):
#         #     print(mess)
#         if(verify_blockchain(Node_verifier_pub,mess,signature)):
#             if(print_result == "y"):
#                 print(mess)
#                 print("received request for VO")
#             on_chain_data,block_hash_validator,block_no_validator = verification_object(mess,print_result)
#             sending_hash1 = on_chain_data+","+str(block_no_validator)+","+block_hash_validator
#             cipher_text1 = encrypt(pub_remote_node_verifier,sending_hash1)
#             signature = sign(private_key,sending_hash1)
#             publishResult(cipher_text1+ b'signature'+signature,"logi_validator_to_verifier_with_VO_for_pharma",host_remote_query)
#         print("\n")
#     elif(message.topic=="logi_NV_exit"):
#         client.disconnect()
#         print("exit from logi_Validator")

# def subscribe_thread_1(topic,host1,PORT):
#     sub.callback(on_message_print_1, topic, hostname=host1, port=PORT)
def subscribe_thread_2(topic,host2,PORT):
    sub.callback(on_message_print_2, topic, hostname=host2, port=PORT)
# def subscribe_thread_3(topic,host3,PORT):
#     sub.callback(on_message_print_3, topic, hostname=host3, port=PORT)

# subscribe1 = Thread(target=subscribe_thread_1,args=(topic01,host_local,PORT,)) # Lister from the data nodes
subscribe2 = Thread(target=subscribe_thread_2,args=(topic02,host_verifier,PORT,)) # Lister from the verifier
# subscribe3 = Thread(target=subscribe_thread_3,args=(topic03,host_remote_query,PORT,)) # Lister from the CADS_for pharma verification

# subscribe1.start()
subscribe2.start()
# subscribe3.start()

# subscribe1.join()
subscribe2.join()
# subscribe2.join()
# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************