import warnings
warnings.filterwarnings("ignore")

import json
from datetime import datetime
import sys
from threading import Thread
import time
import csv
import pandas as pd
# benchinmarking data
time_query_sent = time_from_CADS_1 = time_from_block_1= time_from_CADS_2= time_from_block_2 = time.time()
benchmarking = []
# df_benchmark = pd.DataFrame()
# print_result = sys.argv[1]
print_result =input("verifier - print the result  y/n   ")

# verificaiton global objects 
on_chain_data_pharma_CADS = on_chain_data_pharma_blockcahin = block_hash_pharma_CADS = block_hash__pharma_blockcahin = on_chain_data_logi_CADS = on_chain_data_logi_blockchain = block_hash_Logi_CADS = block_hash_logi_blockchain = benchmarking_Nver = ""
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

sym_Key=""
verification_status=""
sym_Key_logi_cads=""
sym_Key_logi_block=""

benchmarking_Nver= ""
benchmarking = []
df_p_cads_data = pd.DataFrame()
df_p_block_data = pd.DataFrame()


# Load the Keys
with open('data/Node_verifier_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())
with open('data/Node_verifier_pub.pem', 'r') as f:
    public_key = RSA.importKey(f.read())

with open('data/Node_miner_1_pub.pem', 'r') as f:
    public_key_Node_Miner = RSA.importKey(f.read())
    # public_key_Node_Validator = RSA.importKey(f.read())

# load the public key of the Node_query
with open('data/Node_Query_pub.pem', 'r') as f:
    Node_query_pub = RSA.importKey(f.read())

with open('data/Node_Display_pub.pem', 'r') as f:
    Cloud_ADS_pub = RSA.importKey(f.read())

with open('data/Node_Display_pub.pem', 'r') as f:
    public_logi_CADS = RSA.importKey(f.read())
with open('data/Node_Validator_pub.pem', 'r') as f:
    public_logi_validator = RSA.importKey(f.read())
with open('data/Node_verifier_pub.pem', 'r') as f:
    logi_verifier_pub = RSA.importKey(f.read())
    
#Encryption adn Decryption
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

def verify(pub,message,signature):
    # print("verify")
    h = SHA1.new()
    h.update(message.encode())
    try:
        pkcs1_15.new(pub).verify(h, signature)
        return True
    except (ValueError, TypeError):
        return False


def splitTheMessage(mess):
    mess1=mess.split(b'signature')
    # print(mess1)
    # print(mess1[0])
    mess =(decrypt(private_key,(mess1[0])))
    # print(mess)
    return mess,mess1[1] # first variable is message and second variable is the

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

def file_decrypt(sym_key,message,filename):
    f=Fernet(sym_key)
    mess= (f.decrypt(message))
    mess=mess.decode()
        # print("\npharma_cads decryption ended at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
        # time_data_from_pharma = time.time()
        # print("received data from Pharma at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
    
    dataFromCADS=open(filename,"w+")
    dataFromCADS.write(mess)
    dataFromCADS.close()

# *****************************************************************************************************************************************************
                                                # *********** Cryptography Related End ***********
# *****************************************************************************************************************************************************


# *****************************************************************************************************************************************************
                                            # *********** MQTT Related Start ***********
# *****************************************************************************************************************************************************
# import paho.mqtt.client as mqtt
import paho.mqtt.publish as pb
import paho.mqtt.subscribe as sub
# Load the json file with walle addresses
import json
with open('../mqtt_ip.json') as f:
    ip=json.load(f)
# print(config['ip_address'])
host_local=ip["local"]
host_validator=ip["validator_1"]
host_verifier = ip["host_veri_and_query_1"]
host_cloud_ads_1 = ip["cloud_ads_1"]
host_query = ip["host_query_layer"]

# ip =[host_local,host_cloud_ads_1,host_validator,host_verifier]
PORT = 1883

# function to publish
def publishResult(value,publish_topic,host):
    pb.single(publish_topic, value, 0, False, host, PORT)

# global txn_data,block_hash,block_no
def on_message_print_1(client, userdata, message):
    global time_from_CADS_1,sym_Key, verification_status,df_p_cads_data

    if(message.topic =="CADS_to_verifier_symKey"):
        mess,signature = splitTheMessage(message.payload)
        # print(mess)
        if(verify(Cloud_ADS_pub,mess,signature)):
            # print(mess)
            sym_Key= bytes.fromhex(mess)
            # print(sym_Key)
    
    elif(message.topic=="CADS_to_verifier_encFile"):
        fileToSend = message.payload
        hex1=sym_Key.hex()
        # print(sym_Key)
        # print(fileToSend)
        cipher_text = encrypt(Node_query_pub,hex1)
        signature = sign(private_key,hex1)
        publishResult(cipher_text+b'signature'+signature,"verifier_to_query_symKey_system1",host_query)
        publishResult(fileToSend,"verifier_to_query_encFile_system1",host_query)
        # if(verification_status=="yes"):
        #     print("requested verification")
        # else:
        #     cipher_text = encrypt(Node_query_pub,hex1)
        #     signature = sign(private_key,hex1)
        #     publishResult(cipher_text+b'signature'+signature,"verifier_to_query_symKey",host_query)
        #     publishResult(fileToSend,"verifier_to_query_encFile",host_query)

    
    elif(message.topic =="CADS_to_verifier__vo_symKey"):
        mess,signature = splitTheMessage(message.payload)
        # print(mess)
        if(verify(Cloud_ADS_pub,mess,signature)):
            # print(mess)
            sym_Key= bytes.fromhex(mess)
            # print(sym_Key)
    
    elif(message.topic=="CADS_to_verifier_vo_encFile"):
        file_decrypt(sym_Key,message.payload,"data/vo_cads_pharma.csv")
        df_p_cads_data = pd.read_csv("data/vo_cads_pharma.csv")
        df_hash = df_p_cads_data["Txn_hash"]
        # print(df_hash)

        time_from_CADS_1=time.time()
        # dataFromCADS=open("data/vo_cads_pharma.csv","w+")
        # dataFromCADS.write(mess)
        # dataFromCADS.close()
        # df_hash=pd.read_csv("data/vo_cads_pharma.csv")   
        df_hash.to_csv("data/vo_txn_hash.csv",mode="w+",header=False,index=False)
        query_data_result("data/vo_txn_hash.csv",public_key_Node_Miner,"pharma_veri_multi_txn_hash_sym_key","pharma_veri_multi_txn_hash_file",host_validator)

    
    # elif(message.topic=="pharma_storage_to_verifier_VO"):
    #     time_from_CADS_1=time.time()
    #     if(print_result=="y"):
    #         print("Received VO_CADS_1 Pharmaceutical")
    #     # print(decrypt())
    #     mess,signature = splitTheMessage(message.payload)
    #     if(verify(Cloud_ADS_pub,mess,signature)):
    #         on_chain_data_pharma_CADS,txn_data_pharma_CADS,block_no_pharma_CADS,block_hash_pharma_CADS = mess.split(",")
    #         if(print_result=="y"):
    #             print("Data added in Chain   :",on_chain_data_pharma_CADS)
    #             print("Transaction hash  :",txn_data_pharma_CADS)
    #             print("block hash        :",block_hash_pharma_CADS)
    #             print("block Number :",block_no_pharma_CADS)
    #             print("\n")
    #         VO={"On_chain_data":on_chain_data_pharma_CADS,"Transaction_hash":txn_data_pharma_CADS,"block_hash":block_hash_pharma_CADS,"block_no":block_no_pharma_CADS}
    #         with open('data/VO_storage.json', 'w+') as fp:
    #             json.dump(VO, fp)
    #         cipher_text = encrypt(public_key_Node_Miner,txn_data_pharma_CADS)
    #         signature = sign(private_key,txn_data_pharma_CADS)
    #         # print(df.columns.tolist())
    #         # print(signature)
    #         publishResult(cipher_text+b'signature'+signature,"pharma_verifier_to_validator_for_VO",host_validator)
    
    # # multiple record verification data from pharma CADS
    # elif(message.topic =="pharma_cads_multi_veri_sym_key"):
    #     mess,signature = splitTheMessage(message.payload)
    #     # print(mess)
    #     if(verify(Cloud_ADS_pub,mess,signature)):
    #         # print(mess)
    #         sym_Key= bytes.fromhex(mess)

    # elif(message.topic =="pharma_cads_multi_veri_file"):
    #     # df_logi_dec_data = decFile_verifier(logi_veri_sym_key,message.payload)
    #     file_decrypt(sym_Key,message.payload,"data/vo_cads_pharma.csv")
    #     # f=Fernet(sym_Key)
    #     # # print("\npharma_cads decryption started at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
    #     # mess= (f.decrypt(message.payload))
    #     # mess=mess.decode()
    #     # print("\npharma_cads decryption ended at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
    #     # time_data_from_pharma = time.time()
    #     # print("received data from Pharma at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
    #     time_from_CADS_1=time.time()
    #     # dataFromCADS=open("data/vo_cads_pharma.csv","w+")
    #     # dataFromCADS.write(mess)
    #     # dataFromCADS.close()
    #     df=pd.read_csv("data/vo_cads_pharma.csv")
    #     # print("vo from cads")
    #     if(print_result =="y"):
    #         print(df.head(5))
    #     with open("data/vo_cads_pharma.csv") as file:
    #         a=file.readlines()
    #     b=[[(x.split(",")[1])] for x in a]
    #     # print(b)
    #     with open("data/vo_txn_hash.csv","w") as f:
    #         write=csv.writer(f)
    #         write.writerows(b)
    
    #     query_data_result("data/vo_txn_hash.csv",public_key_Node_Miner,"pharma_veri_multi_txn_hash_sym_key","pharma_veri_multi_txn_hash_file",host_validator)
    
    elif(message.topic =="pharma_storage_to_verifier_No_VO"):
        mess,signature = splitTheMessage(message.payload)
        if  verify(Cloud_ADS_pub,mess,signature) == True:
            if(print_result=="y"):
                print(mess)
        print("\n")

    elif(message.topic=="NVer_exit"):
        if(print_result=="y"):
            print("Exit the Query")
        client.disconnect()
        sys.exit()

def on_message_print_2(client, userdata, message):
    global time_from_block_1, on_chain_data_pharma_blockcahin,block_hash__pharma_blockcahin,on_chain_data_pharma_CADS,block_hash_pharma_CADS,sym_Key,df_p_block_data,df_p_cads_data
    # if(message.topic =="pharma_validator_to_verifier_with_VO"):
    #     time_from_block_1 = time.time()
    #     if(print_result=="y"):
    #         print("Received VO_blockchain_1 Pharmaceutical")
    #     mess,signature = splitTheMessage(message.payload)
    #     # print(mess)
    #     with open('data/VO_storage.json') as f:
    #         VO_storage=json.load(f)
    #     on_chain_data_pharma_CADS =VO_storage["On_chain_data"]
    #     block_hash_pharma_CADS =VO_storage["block_hash"]
    #     block_no_pharma_CADS =VO_storage["block_no"]

    #     if(verify(public_key_Node_Miner,mess,signature)):
    #         on_chain_data_pharma_blockcahin,block_no__pharma_blockcahin,block_hash__pharma_blockcahin = mess.split(",")
    #         if(print_result=="y"):
    #             print("Data added in Chain   :",on_chain_data_pharma_blockcahin)
    #             print("block hash        :",block_hash__pharma_blockcahin)
    #             print("block Number :", block_no__pharma_blockcahin)
    #         # if on_chain_data_pharma_CADS==on_chain_data_pharma_blockcahin and block_hash_pharma_CADS == block_hash__pharma_blockcahin:
    #         #     print ("The details are correct in the pharmaceutical blockchain.\n")
    #     print("\n")
    
     # multiple record verification data from pharma validator
    if(message.topic =="p_vali_to_veri_multi_sym_key"):
        mess,signature = splitTheMessage(message.payload)
        # print(mess)
        if(verify(public_key_Node_Miner,mess,signature)):
            # print(mess)
            sym_Key= bytes.fromhex(mess)

    elif(message.topic =="p_vali_to_veri_multi_file"):
        # df_logi_dec_data = decFile_verifier(logi_veri_sym_key,message.payload)
        file_decrypt(sym_Key,message.payload,"data/vo_block_pharma.csv")
        # f=Fernet(sym_Key)
        # # print("\npharma_block decryption started at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
        # mess= (f.decrypt(message.payload))
        # mess=mess.decode()
        df_p_block_data=pd.read_csv("data/vo_block_pharma.csv")
        # print(df_p_block_data)

        time_from_block_1 = time.time()
        df=pd.merge(df_p_cads_data,df_p_block_data, on=['Txn_hash','on_chain_data'],how = 'inner')
        if print_result=="y":
            print(df)
        df.to_csv("data/vo_to_NQ.csv",mode="w+",header=True,index=False)
        query_data_result("data/vo_to_NQ.csv",Node_query_pub,"vo_NQ_sym_key_system1","vo_NQ_hash_file_system1",host_query)


        df_p_cads_data = pd.DataFrame()
        df_p_block_data = pd.DataFrame()
        # print("\npharma_block decryption ended at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
        # time_data_from_pharma = time.time()
        # print("received data from Pharma at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
            
        # dataFromCADS=open("data/vo_block_pharma.csv","w+")
        # dataFromCADS.write(mess)
        # dataFromCADS.close()


    elif(message.topic=="NVer_exit"):
        if(print_result=="y"):
            print("Exit the Query")
        client.disconnect() 
        sys.exit()

# For the verification data from the logistics
# def on_message_print_3(client, userdata, message):  
#     global time_from_CADS_1,time_from_CADS_2, time_from_block_2,time_query_sent,sym_Key,sym_Key_logi_cads,sym_Key_logi_block,benchmarking_Nver
#     if(message.topic=="logi_CADS_to_pharma_verifier_VO"):
#         time_from_CADS_2 = time.time()
#         if(print_result=="y"):
#             print("Received VO_CADS_1 from Logistics")
#         # print(decrypt())
#         mess,signature = splitTheMessage(message.payload)
#         if(verify(public_logi_CADS,mess,signature)):
#             on_chain_data,txn_data,block_no,block_hash = mess.split(",")
#             if(print_result=="y"):
#                 print("Data added in Chain   :",on_chain_data)
#                 print("Transaction hash  :",txn_data)
#                 print("block hash        :",block_hash)
#                 print("block Number :",block_no)
#                 print("\n")
#             VO_s_logi={"On_chain_data":on_chain_data,"Transaction_hash":txn_data,"block_hash":block_hash,"block_no":block_no}
#             with open('data/VO_storage_logistics.json', 'w+') as fp:
#                 json.dump(VO_s_logi, fp)
            
#             cipher_text = encrypt(public_logi_validator,txn_data)
#             signature = sign(private_key,txn_data)
#             # print(df.columns.tolist())
#             # print(signature)
#             publishResult(cipher_text+b'signature'+signature,"pharma_verifier_to_logi_validator_for_VO",host_local)

#     elif(message.topic =="logi_validator_to_verifier_with_VO_for_pharma"):
#         if(print_result=="y"):
#             print("Received VO_blockchain_2_from Logistics")
#         time_from_block_2 = time.time()
#         mess,signature = splitTheMessage(message.payload)
#         # print(mess)
#         with open('data/VO_storage_logistics.json') as f:
#             VO_storage=json.load(f)
#         on_chain_data_logi_CADS =VO_storage["On_chain_data"]
#         block_hash_Logi_CADS =VO_storage["block_hash"]
#         block_no_storage =VO_storage["block_no"]

#         if(verify(public_logi_validator,mess,signature)):
#             on_chain_data_logi_blockchain,block_no__logi_blockchain,block_hash_logi_blockchain = mess.split(",")
#             if(print_result=="y"):
#                 print("Data added in Chain   :",on_chain_data_logi_blockchain)
#                 print("block hash        :",block_hash_logi_blockchain)
#                 print("block Number :", block_no__logi_blockchain)
#             if on_chain_data_pharma_CADS==on_chain_data_pharma_blockcahin and block_hash_pharma_CADS == block_hash__pharma_blockcahin and on_chain_data_logi_CADS==on_chain_data_logi_blockchain and block_hash_Logi_CADS == block_hash_logi_blockchain:
#                 # print ("\n\nThe details are correct in both pharmaceutical and logistic blockchains.\nVerification complete")
#                 # print("time for VO from CADS_1                           :",round(time_from_CADS_1 - time_query_sent,2))
#                 # print("time for VO from blockchain_1 Pharmaceutical      :",round(time_from_block_1 - time_from_CADS_1,2))
#                 # print("time for VO from CADS_2                           :",round(time_from_CADS_2 - time_query_sent,2))
#                 # print("time for VO from blockchain_2 Logistics           :",round(time_from_block_2 - time_from_CADS_2,2))
#                 print("total time required                               :",round(time_from_block_2 - time_query_sent,2))
#         print("\n")

#     # multiple record verification vo_cads_logi
#     elif(message.topic =="logi_multi_voCADS_to_pharma_sym_key"):
#         mess,signature = splitTheMessage(message.payload)
#         # print(mess)
#         if(verify(logi_verifier_pub,mess,signature)):
#             # print(mess)
#             sym_Key_logi_cads= bytes.fromhex(mess)

#     elif(message.topic =="logi_multi_voCADS_to_pharma_file"):
#         if(print_result=="y"):
#             print("received logi vo cads")
#         file_decrypt(sym_Key_logi_cads,message.payload,"data/vo_cads_logi.csv")
#         # df_logi_dec_data = decFile_verifier(logi_veri_sym_key,message.payload)
#         # f=Fernet(sym_Key_logi_cads)
#         # # print("\nlogi cads decryption started at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
#         # mess= (f.decrypt(message.payload))
#         # mess=mess.decode()
#         time_from_CADS_2 = time.time()
#         # # print("\nlogi cads decryption ended at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 

#         # # time_data_from_pharma = time.time()
#         # # print("received data from Pharma at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
            
#         # dataFromCADS=open("data/vo_cads_logi.csv","w+")
#         # dataFromCADS.write(mess)
#         # dataFromCADS.close()

#      # multiple record verification vo_blockchain_logi
#     elif(message.topic =="logi_multi_voBlock_to_pharma_sym_key"):
#         mess,signature = splitTheMessage(message.payload)
#         # print(mess)
#         if(verify(logi_verifier_pub,mess,signature)):
#             # print(mess)
#             sym_Key_logi_block= bytes.fromhex(mess)

#     elif(message.topic =="logi_multi_voBlock_to_pharma_file"):
#         if(print_result=="y"):
#             print("received logi vo blockchain")
#         file_decrypt(sym_Key_logi_block,message.payload,"data/vo_blockchain_logi.csv")
#         # df_logi_dec_data = decFile_verifier(logi_veri_sym_key,message.payload)
#         # f=Fernet(sym_Key_logi_block)
#         # # print("\nlogi block decryption started at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
#         # mess= (f.decrypt(message.payload))
#         # mess=mess.decode()
#         time_from_block_2 = time.time()
#         # # print("\nlogi block decryption started at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
#         # # time_data_from_pharma = time.time()
#         # # print("received data from Pharma at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
#         # dataFromCADS=open("data/vo_blockchain_logi.csv","w+")
#         # dataFromCADS.write(mess)
#         # dataFromCADS.close()


#         # multiple verificaiton part
#         df_vo_cads_pharma = pd.read_csv("data/vo_cads_pharma.csv",header =0) 
#         df_vo_block_pharma = pd.read_csv("data/vo_block_pharma.csv",header =0) 
#         df_vo_cads_logi = pd.read_csv("data/vo_cads_logi.csv",header =0)
#         df_vo_block_logi = pd.read_csv("data/vo_blockchain_logi.csv",header =0)
#         print("\nVerification process df_vo_cads_pharma for ", len(df_vo_cads_pharma))
#         print("\nVerification process df_vo_block_pharma for ", len(df_vo_block_pharma))
#         print("\nVerification process df_vo_cads_logi for ", len(df_vo_cads_logi))
#         print("\nVerification process df_vo_block_logi for ", len(df_vo_block_logi))

#         # records = len(df_vo_block_pharma)
#         records=0
#         print("\nVerification process started for" )
#         try:
#             for x in range (0,len(df_vo_block_logi)):
#                 if(df_vo_cads_pharma['on_chain_data'].iloc[x] ==df_vo_block_pharma['on_chain_data'].iloc[x] and df_vo_cads_logi['block_hash'].iloc[x] ==df_vo_block_logi['block_hash_validator'].iloc[x]): 
#                     None
#                     # print("verified")
#                     records = records +1
#                 # else:
#                 #     print("not verified")
#                 #     records = records -1 
#         except:
#             print("not verified")
#             records = records -1 
#         print("\nVerification process is complete for  ", records)
#         process_complete= time.time() 
#         # print(len(df_vo_cads_pharma))
#         # print(len(df_vo_block_pharma))
#         # print(len(df_vo_cads_logi))
#         # print(len(df_vo_block_logi))
#         benchmarking_Nver = benchmarking_Nver.split(",")
#         start_process, file_pre, enc_file1,enc_file2 = float(benchmarking_Nver[0]), float(benchmarking_Nver[1]), float(benchmarking_Nver[2]), float(benchmarking_Nver[3])  

#         # print ("\n\nThe details are correct in both pharmaceutical and logistic blockchains.\nVerification complete")
#         # print("time file preparation time                        :",round(file_pre - start_process,2))
#         # print("encrypt first file                                :",round(enc_file1 - file_pre,2))
#         # print("encrypt second file                               :",round(enc_file2 - enc_file1,2))
#         print("time for pharma verification                      :",round(time_from_block_1 - start_process,2))
#         print("time for logi verification                        :",round(time_from_block_2 - start_process,2))
#         # print("time for VO from CADS_2                           :",round(time_from_CADS_2 - enc_file2,2))
#         # print("time for VO from blockchain_2 Logistics           :",round(time_from_block_2 - time_from_CADS_2,2))
#         print("total time required                               :",round(process_complete - start_process,2))
#         print("\nprocess completed ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 

#         df_benchmark = pd.DataFrame()
#         benchmarking=[]
#         bench_dict = {"total_data": len(df_vo_cads_logi),'time_pharma_verification':round(time_from_block_1 - start_process,2),'time_logi_verification':round(time_from_block_2 - start_process,2),'total_time': round(process_complete-start_process,2)}
#         # print("total time  = ", round(process_complete - start_process,2))
#         benchmarking.append(bench_dict)
#         df_benchmark = df_benchmark.append(benchmarking,ignore_index = False)
#         df_benchmark.to_csv("../benchmarking_verification.csv",mode="a+",header=False,index=False)

#     elif(message.topic =="pharma_storage_to_verifier_No_VO"):
#         mess,signature = splitTheMessage(message.payload)
#         if  verify(Cloud_ADS_pub,mess,signature) == True:
#             if(print_result=="y"):
#                 print(mess)
#         print("\n")
#     elif(message.topic=="NVer_query_sent"):
#         time_query_sent=float((message.payload).decode("utf-8"))
#     elif(message.topic=="NVer_query_sent_multi"):
#         benchmarking_Nver=((message.payload).decode("utf-8"))
#         # print(benchmarking_Nver)
#     elif(message.topic=="NVer_exit"):
#         if(print_result=="y"):
#             print("Exit the Query")
#         client.disconnect()
#         sys.exit()


def on_message_print_4(client, userdata, message):
    global verification_status
    # print("received")
    if(message.topic=="NQ_host_verifier_system1"):
        # print(decrypt())
        mess1, verification_status = (message.payload).split(b'verification')
        mess,signature = splitTheMessage(mess1)
        if(verify(Node_query_pub,mess,signature)):
            if(print_result=="y"):
                print("Received request for data from query node  ")
                # print(mess)
            cipher_text = encrypt(Cloud_ADS_pub,mess)
            signature = sign(private_key,mess)
                # print(df.columns.tolist())
                # print(signature)
            publishResult(cipher_text+b'signature'+signature+b'verification'+verification_status,"verifier_1_to_CADS_1",host_cloud_ads_1)


    elif(message.topic=="NQ_host_verifier_benchmarking_system1"):
        # print(decrypt())
        mess1, verification_status = (message.payload).split(b'verification')
        # print(verification_status)
        mess,signature = splitTheMessage(mess1)
        if(verify(Node_query_pub,mess,signature)):
            if(print_result=="y"):
                print("Received request for data from query node for benchmarking of ", mess, " records")
                # print(mess)
            cipher_text = encrypt(Cloud_ADS_pub,mess)
            signature = sign(private_key,mess)
            # print(df.columns.tolist())
            # print(signature)
            publishResult(cipher_text+b'signature'+signature+b'verification'+verification_status,"verifier_1_to_CADS_1_benchmarking",host_cloud_ads_1)


            # on_chain_data_pharma_CADS,txn_data_pharma_CADS,block_no_pharma_CADS,block_hash_pharma_CADS = mess.split(",")
            # if(print_result=="y"):
            #     print("Data added in Chain   :",on_chain_data_pharma_CADS)
            #     print("Transaction hash  :",txn_data_pharma_CADS)
            #     print("block hash        :",block_hash_pharma_CADS)
            #     print("block Number :",block_no_pharma_CADS)
            #     print("\n")
            # VO={"On_chain_data":on_chain_data_pharma_CADS,"Transaction_hash":txn_data_pharma_CADS,"block_hash":block_hash_pharma_CADS,"block_no":block_no_pharma_CADS}
            # with open('data/VO_storage.json', 'w+') as fp:
            #     json.dump(VO, fp)
            # cipher_text = encrypt(public_key_Node_Miner,txn_data_pharma_CADS)
            # signature = sign(private_key,txn_data_pharma_CADS)
            # # print(df.columns.tolist())
            # # print(signature)
            # publishResult(cipher_text+b'signature'+signature,"pharma_verifier_to_validator_for_VO",host_validator)
    
    
    elif(message.topic=="NVer_exit"):
        if(print_result=="y"):
            print("Exit the Query")
        client.disconnect()
        sys.exit()

# Subscribe the data
topic01 = [
            # "pharma_storage_to_verifier_VO","pharma_storage_to_verifier_No_VO","pharma_cads_multi_veri_sym_key","pharma_cads_multi_veri_file",
            "pharma_storage_to_verifier_No_VO",
           "CADS_to_verifier_symKey","CADS_to_verifier_encFile","CADS_to_verifier__vo_symKey","CADS_to_verifier_vo_encFile","NVer_exit"]
topic02 = [
            # "pharma_validator_to_verifier_with_VO",
           "p_vali_to_veri_multi_sym_key","p_vali_to_veri_multi_file","NVer_exit"]
# topic03 = ["logi_CADS_to_pharma_verifier_VO","logi_validator_to_verifier_with_VO_for_pharma","NVer_query_sent","NVer_query_sent_multi",
#             "logi_multi_voCADS_to_pharma_sym_key","logi_multi_voCADS_to_pharma_file",
#             "logi_multi_voBlock_to_pharma_sym_key","logi_multi_voBlock_to_pharma_file","NVer_exit"]
topic04 = ["NQ_host_verifier_system1","NQ_host_verifier_benchmarking_system1","NVer_exit"]

def subscribe_thread_1(topic,host1,PORT):
    sub.callback(on_message_print_1, topic, hostname=host1, port=PORT)
def subscribe_thread_2(topic,host2,PORT):
    sub.callback(on_message_print_2, topic, hostname=host2, port=PORT)
# def subscribe_thread_3(topic,host3,PORT):
#     sub.callback(on_message_print_3, topic, hostname=host3, port=PORT)
def subscribe_thread_4(topic,host4,PORT):
    sub.callback(on_message_print_4, topic, hostname=host4, port=PORT)

subscribe1 = Thread(target=subscribe_thread_1,args=(topic01,host_cloud_ads_1,PORT,)) # Listen from the Cloud ADS
subscribe2 = Thread(target=subscribe_thread_2,args=(topic02,host_validator,PORT,)) # Listen from the Full nodes (Validator)
# subscribe3 = Thread(target=subscribe_thread_3,args=(topic03,host_local,PORT,)) # Listen for the logistic_verification (Validator)
subscribe4 = Thread(target=subscribe_thread_4,args=(topic04,host_query,PORT,)) 

subscribe1.start()
subscribe2.start()
# subscribe3.start()
subscribe4.start()

subscribe1.join()
subscribe2.join()
# subscribe3.join()
subscribe4.join()
# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************
