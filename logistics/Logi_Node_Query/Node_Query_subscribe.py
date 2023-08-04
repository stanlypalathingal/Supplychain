import warnings
warnings.filterwarnings("ignore")

import paho.mqtt.publish as pb
import paho.mqtt.subscribe as sub
from threading import Thread
import queue
import time
import json
import pandas as pd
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

# Queues
logi_CADS_to_NQ_GeneralData01_queue = queue.Queue()
process_status =True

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
logi_query_sym_key=""

no_of_devices =3    # tells the number of devices to collect data from

# Load the Keys
with open('data/Node_Query_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())
with open('data/Node_Query_pub.pem', 'r') as f:
    public_key = RSA.importKey(f.read())
with open('data/Node_Validator_pub.pem', 'r') as f:
    Node_validator_pub = RSA.importKey(f.read())
with open('data/Node_01_pub.pem', 'r') as f:
    Node_01_pub = RSA.importKey(f.read())
with open('data/Node_02_pub.pem', 'r') as f:
    Node_02_pub = RSA.importKey(f.read())
with open('data/Node_03_pub.pem', 'r') as f:
    Node_03_pub = RSA.importKey(f.read())
with open('data/Cloud_ADS_pub.pem', 'r') as f:
    Cloud_ADS_pub = RSA.importKey(f.read())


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

def verify(pub,message,signature):
    # print("verify")
    h = SHA1.new()
    h.update(message.encode())
    try:
        pkcs1_15.new(pub).verify(h, signature)
        return True
    except (ValueError, TypeError):
        return False

def hashing_details(mess):
    result = hashlib.sha256(mess.encode()) 
    hash=(result.hexdigest())
    return hash
# *****************************************************************************************************************************************************
                                            # *********** Cryptography Related End ***********
# *****************************************************************************************************************************************************

def splitTheMessage(mess):
    # print(mess)
    mess1=mess.split(b'signature')
    mess =(decrypt(private_key,(mess1[0])))
    return mess,mess1[1] # first variable is message and second variable is the signature

# this function does the simple verification. Checks the data and the hash received are correct or not
def hash_verify1(mess):
    mess=mess.split(",")
    result=mess[0]+","+mess[1]+","+mess[2]+","+mess[3]+","+mess[4]

    if(hashing_details(result) == mess[5]):     # mess[6] is the hash value from cloud_cds
        print(result)
    elif(hashing_details(result) != mess[5]):
        print("Hash not verified of ",result)
def hash_verify():
    global df_logi_data

    df_hash=df_logi_data[['hash']]
    df_logi_data.drop("hash",axis=1,inplace=True)
    df_logi_data.to_csv("data/query_data.csv",mode="w+",index=False)
    df_hash.to_csv("data/query_data_hash.csv",mode="w",index=False)
    with open("data/query_data.csv") as file:
        content_data=file.readlines()
    with open("data/query_data_hash.csv") as file:
        content_hash=file.readlines()

    # verifying hte hashes 
    for x in range(1,len(df_logi_data)+1):
        if((hashing_details(content_data[x].rstrip("\n")))==content_hash[x].rstrip("\n")):
            None
        else:
            print("incorrect hash for the data")
            print(content_data[x])
    df_logi_data= pd.read_csv("data/query_data.csv",header=0)
    if(len(df_logi_data)!=1):
        print(df_logi_data)
    else:
        print("\nData requested is not present in company database\n")
    time_after_join= time.time()

   
    df_logi_data=pd.DataFrame()

    # clearFiles("data/pharma_to_logi_temp_data.csv")
    clearFiles("data/query_data.csv")
    clearFiles("data/query_data_hash.csv")
    # clearFiles("data/query_result_from_CADS.csv")
def clearFiles(file):
	f = open(file, "w+")
	f.truncate()
	f.close()
# *****************************************************************************************************************************************************
                                            # *********** MQTT Related Start ***********
# *****************************************************************************************************************************************************
# function to publish
# def publishResult(value,publish_topic,host):
#     pb.single(publish_topic, value, 0, False, host, PORT)

def on_message_print_1(client, userdata, message):
    global query_veri_sym_key,sym_Key

    if(message.topic in ["logi_CADS_to_NQ_GeneralData01", "logi_CADS_to_NQ_Range_date01", "logi_CADS_to_NQ_Range_variable_01", "CADS_to_NV_encFile","CADS_to_NQ_symKey"]):
        logi_CADS_to_NQ_GeneralData01_queue.put((message.payload, message.topic))


    elif(message.topic=="sym_key_CADS"):
        mess,signature = splitTheMessage(message.payload)
        if verify(Cloud_ADS_pub,mess,signature):
           print(mess)
           query_veri_sym_key= bytes.fromhex(mess)
           print("received data to be verified   :", query_veri_sym_key)
    elif(message.topic=="encFile_from_CADS"):
        mess,signature = splitTheMessage(message.payload)
        if verify(Cloud_ADS_pub,mess,signature):
           hash_verify1(mess)
    elif(message.topic=="logi_NQ_exit"):
        client.disconnect()
        print("exit from logi_Query")
def on_message_print_2(client, userdata, message):
    if(message.topic=="pharma_query_to_logi_query_1"):
        mess,signature = splitTheMessage(message.payload)
        # print(mess)
        if verify(Cloud_ADS_pub,mess,signature):
            print(mess)
        #    hash_verify(mess)
    elif(message.topic=="logi_NQ_exit"):
        client.disconnect()
        print("exit from logi_Query")

def process_thread_1():
    global process_status, df_logi_data,df_logi_data,time_from_CADS,sym_Key
    while process_status:
        message = logi_CADS_to_NQ_GeneralData01_queue.get(block=True)
        topic = message[1]
        payload = message[0]
        # print(topic)
        if topic == "CADS_to_NV_encFile":
            time_from_CADS= time.time()
            f=Fernet(sym_Key)
            mess= (f.decrypt(payload))
            mess=mess.decode()
            dataFromCADS=open("data/query_result_from_CADS.csv","a+")
            dataFromCADS.write(mess)
            dataFromCADS.close()
            df_logi_data=pd.read_csv("data/query_result_from_CADS.csv",header=0)
            if(len(df_logi_data)<1):
                print(df_logi_data)
            clearFiles("data/query_result_from_CADS.csv")
            
            # print("\nreceived data from CADS at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
            hash_verify()
        elif topic == "CADS_to_NQ_symKey":
            mess,signature = splitTheMessage(payload)
            if(verify(Cloud_ADS_pub,mess,signature)):
                sym_Key= bytes.fromhex(mess)
        elif topic == "logi_to_pharma_NQ_symKey":
            # print("received key from logi")
            mess,signature = splitTheMessage(payload)
            if(verify(Cloud_ADS_pub,mess,signature)):
                sym_Key= bytes.fromhex(mess)
        # else:
            # verify_query_data(payload)    

topic01 = [ "logi_CADS_to_NQ_GeneralData01","logi_CADS_to_NQ_Range_date01","logi_CADS_to_NQ_Range_variable_01","CADS_to_NV_encFile","CADS_to_NQ_symKey",
            "sym_key_CADS","encFile_from_CADS", "logi_NQ_exit"]
topic02 = ["pharma_query_to_logi_query_1","logi_NQ_exit"]

def subscribe_thread_1(topic,host1,PORT):
    sub.callback(on_message_print_1, topic, hostname=host1, port=PORT)
def subscribe_thread_2(topic,host2,PORT):
    sub.callback(on_message_print_2, topic, hostname=host2, port=PORT)

subscribe1 = Thread(target=subscribe_thread_1,args=(topic01,host_cloud_ads_1,PORT,)) # Listen from the Cloud ADS
subscribe2 = Thread(target=subscribe_thread_2,args=(topic02,host_remote_query,PORT,)) # Listen from pharma query

# process1 = Thread(target=process_thread_1)


subscribe1.start()
subscribe2.start()
# process1.start()

subscribe1.join()
subscribe2.join()
# process1.join()
# Subscribe the data


# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************