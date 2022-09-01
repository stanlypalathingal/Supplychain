import warnings
warnings.filterwarnings("ignore")

import json
import csv
import pandas as pd
import sys
from threading import Thread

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
# logi_veri_sym_key = ""

# Load the Keys
with open('data/Node_verifier_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())
with open('data/Node_verifier_pub.pem', 'r') as f:
    public_key = RSA.importKey(f.read())
with open('data/Node_Validator_pub.pem', 'r') as f:
    public_key_Node_Validator = RSA.importKey(f.read())
with open('data/Cloud_ADS_pub.pem', 'r') as f:
    Cloud_ADS_pub = RSA.importKey(f.read())
with open('data/Node_verifier_pub.pem', 'r') as f:
    pub_remote_verifier = RSA.importKey(f.read())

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

def splitTheMessage(mess):
    mess1=mess.split(b'signature')
    # print(mess1)
    # print(mess1[0])
    mess =(decrypt(private_key,(mess1[0])))
    # print(mess)
    return mess,mess1[1] # first variable is message and second variable is the

def clearFiles(file):
	f = open(file, "w")
	f.truncate()
	f.close()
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
host_remote_query = ip["host_veri_and_query_2"]
# ip =[host_local,host_cloud_ads_1,host_validator,host_verifier]
PORT = 1883

print_result = sys.argv[1]
# function to publish
def publishResult(value,publish_topic,host):
    pb.single(publish_topic, value, 0, False, host, PORT)

# global txn_data,block_hash,block_no
def on_message_print_1(client, userdata, message):
    global sym_Key
    if(message.topic=="logi_storage_to_verifier_VO"):
        print("Received VO_s")
        # print(decrypt())
        mess,signature = splitTheMessage(message.payload)
        if(verify(Cloud_ADS_pub,mess,signature)):
            on_chain_data,txn_data,block_no,block_hash = mess.split(",")
            if(print_result=="y"):
                print("Data added in Chain   :",on_chain_data)
                print("Transaction hash  :",txn_data)
                print("block hash        :",block_hash)
                print("block Number :",block_no)
                print("\n")
            VO={"On_chain_data":on_chain_data,"Transaction_hash":txn_data,"block_hash":block_hash,"block_no":block_no}
            with open('data/VO_storage.json', 'w+') as fp:
                json.dump(VO, fp)
            cipher_text = encrypt(public_key_Node_Validator,txn_data)
            signature = sign(private_key,txn_data)

            publishResult(cipher_text+b'signature'+signature,"logi_verifier_to_validator_for_VO",host_validator)
    
    # multiple record verification dta from Logi CADS
    elif(message.topic =="logi_cads_multi_veri_sym_key"):
        mess,signature = splitTheMessage(message.payload)
        # print(mess)
        if(verify(Cloud_ADS_pub,mess,signature)):
            # print(mess)
            sym_Key= bytes.fromhex(mess)
            # if(print_result =="y"):
            #     print("received data key   :", sym_Key)
    elif(message.topic =="logi_cads_multi_veri_file"):
        # df_logi_dec_data = decFile_verifier(logi_veri_sym_key,message.payload)
        f=Fernet(sym_Key)
        mess= (f.decrypt(message.payload))
        mess=mess.decode()
        # time_data_from_pharma = time.time()
        # print("received data from Pharma at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
            
        dataFromCADS=open("data/vo_cads_logi.csv","w+")
        dataFromCADS.write(mess)
        dataFromCADS.close()
        df=pd.read_csv("data/vo_cads_logi.csv")
        # print("vo from cads")
        if(print_result =="y"):
            print(df.head(5))
        with open("data/vo_cads_logi.csv") as file:
            a=file.readlines()
        b=[]
        b=[[(x.split(",")[1])] for x in a]
        # print(b)
        with open("data/vo_txn_hash.csv","w") as f:
            write=csv.writer(f)
            write.writerows(b)
    
        query_data_result("data/vo_txn_hash.csv",public_key_Node_Validator,"logi_veri_multi_txn_hash_sym_key","logi_veri_multi_txn_hash_file",host_validator)
        
    # multiple record verification dta from Logi CADS for pharma
    elif(message.topic =="vo_cads_m_to_logiV_for_pharma_symKey"):
        mess,signature = splitTheMessage(message.payload)
        # print(mess)
        if(verify(Cloud_ADS_pub,mess,signature)):
            # print(mess)
            sym_Key= bytes.fromhex(mess)

    elif(message.topic =="vo_cads_m_to_logiV_for_pharma_file"):
        # df_logi_dec_data = decFile_verifier(logi_veri_sym_key,message.payload)
        f=Fernet(sym_Key)
        mess= (f.decrypt(message.payload))
        mess=mess.decode()
        # time_data_from_pharma = time.time()
        # print("received data from Pharma at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
            
        dataFromCADS=open("data/vo_cads_logi_to_pharma.csv","w+")
        dataFromCADS.write(mess)
        dataFromCADS.close()
        df=pd.read_csv("data/vo_cads_logi_to_pharma.csv")
        df.drop("Txn_hash",inplace = True,axis=1)
        print(df.head(5))
        # print("vo from cads")
        if(print_result =="y"):
            print(df.head(5))
        with open("data/vo_cads_logi_to_pharma.csv") as file:
            a=file.readlines()
        b=[]
        b=[[(x.split(",")[1])] for x in a]
        # print(b)
        with open("data/vo_txn_hash.csv","w") as f:
            write=csv.writer(f)
            write.writerows(b)
        df.to_csv("data/vo_cads_logi_to_pharma.csv",mode ="w",index=False)
        query_data_result("data/vo_txn_hash.csv",public_key_Node_Validator,"logi_veri_multi_txn_hash_p_sym_key","logi_veri_multi_txn_hash_p_file",host_validator)
        query_data_result("data/vo_cads_logi_to_pharma.csv",pub_remote_verifier,"logi_multi_voCADS_to_pharma_sym_key","logi_multi_voCADS_to_pharma_file",host_remote_query)

    elif(message.topic =="logi_storage_to_verifier_No_VO"):
        mess,signature = splitTheMessage(message.payload)
        if  verify(Cloud_ADS_pub,mess,signature) == True:
            print(mess)
        print("\n")
    elif(message.topic=="logi_NVer_exit"):
        client.disconnect()
        print("exit from logi_Verifier")

def on_message_print_2(client, userdata, message):     
    global sym_Key
    if(message.topic =="logi_validator_to_verifier_with_VO"):
        print("Received VO_b")
        mess,signature = splitTheMessage(message.payload)
        # print(mess)
        with open('data/VO_storage.json') as f:
            VO_storage=json.load(f)
        on_chain_data_storage =VO_storage["On_chain_data"]
        block_hash_storage =VO_storage["block_hash"]
        block_no_storage =VO_storage["block_no"]

        if(verify(public_key_Node_Validator,mess,signature)):
            on_chain_data,block_no_validator,block_hash_validator = mess.split(",")
            if(print_result=="y"):
                print("Data added in Chain   :",on_chain_data)
                print("block hash        :",block_hash_validator)
                print("block Number :", block_no_validator)
            if on_chain_data_storage==on_chain_data and block_hash_storage == block_hash_validator:
                print ("The details are correct in the blockchain.\nVerification complete")
        print("\n")

     # multiple record verification dta from Logi validator
    elif(message.topic =="vali_to_veri_multi_sym_key"):
        mess,signature = splitTheMessage(message.payload)
        # print(mess)
        if(verify(public_key_Node_Validator,mess,signature)):
            # print(mess)
            sym_Key= bytes.fromhex(mess)
            # if(print_result =="y"):
            #     print("received data key   :", sym_Key)
    elif(message.topic =="vali_to_veri_multi_file"):
        # df_logi_dec_data = decFile_verifier(logi_veri_sym_key,message.payload)
        f=Fernet(sym_Key)
        mess= (f.decrypt(message.payload))
        mess=mess.decode()
        # time_data_from_pharma = time.time()
        # print("received data from Pharma at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
            
        dataFromCADS=open("data/vo_block_logi.csv","w+")
        dataFromCADS.write(mess)
        dataFromCADS.close()
        df=pd.read_csv("data/vo_block_logi.csv",header = 0)
        # print("vo from logi blockchain")
        # if(print_result =="y"):
        #     print(df.head(5))

        df_vo_cads = pd.read_csv("data/vo_cads_logi.csv",header = 0)
        df_vo_cads.drop("Txn_hash",inplace = True,axis=1)
        for x in range (0,len(df)):
            if(df['on_chain_data'].iloc[x] ==df_vo_cads['on_chain_data'].iloc[x] and df['block_hash_validator'].iloc[x] ==df_vo_cads['block_hash'].iloc[x]):
                None
                # print("verified")
            else:
                print("not verified")
        print("vo from logi blockchain no :",len(df))
        print(df.head(3))
        print("vo from cads :", len(df_vo_cads))
        print(df_vo_cads.head(3))
        print("verification process is complete")


    # multiple record verification dta from Logi validator for pharma blockchain
    elif(message.topic =="vali_to_veri_multi_p_sym_key"):
        mess,signature = splitTheMessage(message.payload)
        # print(mess)
        if(verify(public_key_Node_Validator,mess,signature)):
            # print(mess)
            sym_Key= bytes.fromhex(mess)
            # if(print_result =="y"):
            #     print("received data key   :", sym_Key)
    elif(message.topic =="vali_to_veri_multi_p_file"):
        # df_logi_dec_data = decFile_verifier(logi_veri_sym_key,message.payload)
        f=Fernet(sym_Key)
        mess= (f.decrypt(message.payload))
        mess=mess.decode()
        # time_data_from_pharma = time.time()
        # print("received data from Pharma at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
            
        dataFromCADS=open("data/vo_block_logi.csv","w+")
        dataFromCADS.write(mess)
        dataFromCADS.close()
        print("vo blockchain received and sent")
        query_data_result("data/vo_block_logi.csv",pub_remote_verifier,"logi_multi_voBlock_to_pharma_sym_key","logi_multi_voBlock_to_pharma_file",host_remote_query)

    elif(message.topic=="logi_NVer_exit"):
        client.disconnect()
        print("exit from log_verifier")

# For verification from pharma
def on_message_print_3(client, userdata, message):    
    global sym_Key 
    if(message.topic =="pharma_to_logi_verifier_for_VO"):
        print("Received request for VO from Pharmaceutical")
        mess,signature = splitTheMessage(message.payload)
        if(verify(pub_remote_verifier,mess,signature)):
            print(mess)
            cipher_text = encrypt(Cloud_ADS_pub,mess)
            signature = sign(private_key,mess)
            publishResult(cipher_text+b'signature'+signature,"logi_NV_to_CADS_Data_for_pharma_veri",host_cloud_ads_1)
    
     # multiple record verification data from pharma verifier
    elif(message.topic =="pharma_multi_veri_to_logiV_symKey"):
        mess,signature = splitTheMessage(message.payload)
        # print(mess)
        if(verify(pub_remote_verifier,mess,signature)):
            # print(mess)
            sym_Key= bytes.fromhex(mess)
          
    elif(message.topic =="pharma_multi_veri_to_logiV_file"):
        # df_logi_dec_data = decFile_verifier(logi_veri_sym_key,message.payload)
        f=Fernet(sym_Key)
        mess= (f.decrypt(message.payload))
        mess=mess.decode()
        # time_data_from_pharma = time.time()
        # print("received data from Pharma at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
        print("received multiple data from pharma for verification")
        dataFromCADS=open("data/data_for_multi_veri_from_pharma.csv","w+")
        dataFromCADS.write(mess)
        dataFromCADS.close()
        
        query_data_result("data/data_for_multi_veri_from_pharma.csv",Cloud_ADS_pub,"pharma_multi_logiV_to_LogiCADS_sym_key","pharma_multi_logiV_to_LogiCADS_file",host_cloud_ads_1)

    
    
    
    elif(message.topic=="logi_NVer_exit"):
        client.disconnect()
        print("exit from log_verifier")

# Subscribe the data
topic01 = ["logi_storage_to_verifier_VO","logi_storage_to_verifier_No_VO","logi_cads_multi_veri_sym_key","logi_cads_multi_veri_file",
            "vo_cads_m_to_logiV_for_pharma_symKey","vo_cads_m_to_logiV_for_pharma_file","logi_NVer_exit"]
topic02 = ["logi_validator_to_verifier_with_VO","vali_to_veri_multi_sym_key","vali_to_veri_multi_file",
            "vali_to_veri_multi_p_sym_key","vali_to_veri_multi_p_file","logi_NVer_exit"]
topic03 = ["pharma_to_logi_verifier_for_VO","pharma_multi_veri_to_logiV_symKey","pharma_multi_veri_to_logiV_file","logi_NVer_exit"]

def subscribe_thread_1(topic,host1,PORT):
    sub.callback(on_message_print_1, topic, hostname=host1, port=PORT)
def subscribe_thread_2(topic,host2,PORT):
    sub.callback(on_message_print_2, topic, hostname=host2, port=PORT)
def subscribe_thread_3(topic,host3,PORT):
    sub.callback(on_message_print_3, topic, hostname=host3, port=PORT)

subscribe1 = Thread(target=subscribe_thread_1,args=(topic01,host_cloud_ads_1,PORT,)) # Listen from the Cloud ADS
subscribe2 = Thread(target=subscribe_thread_2,args=(topic02,host_validator,PORT,)) # Listen from the Full nodes (Validator)
subscribe3 = Thread(target=subscribe_thread_3,args=(topic03,host_remote_query,PORT,)) # Listen from the pharma Full nodes (Validator)

subscribe1.start()
subscribe2.start()
subscribe3.start()
subscribe1.join()
subscribe2.join()
subscribe3.join()
# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************
