import warnings
warnings.filterwarnings("ignore")

from datetime import datetime
import time
import pandas as pd
import paho.mqtt.publish as pb
import paho.mqtt.subscribe as sub
from threading import Thread
import json
import queue
import sys
with open('../mqtt_ip.json') as f:
    ip=json.load(f)
# print(config['ip_address'])
host_local=ip["local"]
host_validator=ip["validator_1"]
host_verifier = ip["host_veri_and_query_1"]
host_cloud_ads_1 = ip["cloud_ads_1"]
# ip =[host_local,host_cloud_ads_1,host_validator,host_verifier]
PORT = 1883

df_pharma_data = pd.DataFrame()
df_logi_data = pd.DataFrame()
list_pharma_data=[]
list_logi_data = []
# *****************************************************************************************************************************************************
                                            # *********** Cryptography Related Start ***********
# *****************************************************************************************************************************************************
#pycryptodome for cryptography
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
from Crypto.Signature import pkcs1_15
from Crypto.Hash import SHA1
import hashlib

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
def hash_verify(mess):
    global list_pharma_data,df_pharma_data
    mess=mess.split(",")
    # print(mess)
    if(mess[0]=="done"):
        # print("done the process")
        cipher_text1 = encrypt(Cloud_ADS_pub,"done,")
        signature1 = sign(private_key,"done,")
        publishResult(cipher_text1+b'signature'+signature1,"pharma_query_to_logi_query_1",host_local)
        df_pharma_data=df_pharma_data.append(list_pharma_data,ignore_index=True)
        list_pharma_data.clear()
        print("received data from CADS at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])  

    elif(mess[0]!="done"):
        result_1=mess[0]+","+mess[1]+","+mess[2]+","+mess[3]+","+mess[4]+","+mess[5]+","+mess[6]+","+mess[7]+","+mess[8]
        if(hashing_details(result_1) == mess[9]):     # mess[6] is the hash value from cloud_cds
            # print(result_1)
            pharma_dict ={'uni_pro_id':mess[0],'pro_name':mess[1],'pro_mfg_date':mess[2],'pro_exp_date':mess[3], 'plant':mess[4],'prod_country':mess[5],'weight':mess[6],'logi_id':mess[7],'deli_location':mess[8]}
            data_logistics = mess[0]+","+mess[7]
            cipher_text = encrypt(Cloud_ADS_pub,data_logistics)
            signature = sign(private_key,data_logistics)
            publishResult(cipher_text+b'signature'+signature,"pharma_query_to_logi_query_1",host_local)
            list_pharma_data.append(pharma_dict)
            # with open("query_result.txt",'w') as f:
            #     f.write(result)
    elif(hashing_details(result_1) != mess[9]):
        print("Hash not verified of ",result_1)

def hash_verify_logi(mess):
    global df_pharma_data,df_logi_data,list_logi_data,process_status
    mess=mess.split(",")
    if(mess[0]!="done"):
        result=mess[0]+","+mess[1]+","+mess[2]+","+mess[3]+","+mess[4]
        # print(mess[0]+","+mess[1]+","+mess[2]+","+mess[3]+","+mess[4])
        # print(mess[5])
        # print(hashing_details(result))
        if(hashing_details(result) == mess[5]):     # mess[6] is the hash value from cloud_cds
            # print(result)
            logi_dict={'logi_id':mess[0],'uni_pro_id':mess[1],'date_rec':mess[2],'date_deli':mess[3], 'deli_location':mess[4]}
            list_logi_data.append(logi_dict)
    elif(mess[0]=="done"):
        df_logi_data=df_logi_data.append(list_logi_data,ignore_index=True)
        print("received data from logistics at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])    
        list_logi_data.clear()
        # print(df_pharma_data)
        # print(df_logi_data)
        df=pd.merge(df_pharma_data,df_logi_data, on='uni_pro_id',how = 'inner')
        print(df)
        print("Joined data at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])   
        df_logi_data=pd.DataFrame()
        df_pharma_data=pd.DataFrame()

    elif(hashing_details(result) != mess[5]):
        print("Hash not verified of ",result)

def verify_query_data(message):
    mess,signature = splitTheMessage(message)
    if verify(Cloud_ADS_pub,mess,signature):
        hash_verify(mess)
# *****************************************************************************************************************************************************
                                            # *********** MQTT Related Start ***********
# *****************************************************************************************************************************************************
# function to publish
def publishResult(value,publish_topic,host):
    pb.single(publish_topic, value, 0, False, host, PORT)


# #publish and Subscribe
# def prepareForPublish1(detail,topic,key):
#     cipher_text = encrypt(key,detail)
#     publishResult(cipher_text,topic)

# global q_result

# Queues
phrama_CADS_to_NQ_GeneralData01_queue = queue.Queue()
process_status =True

def on_message_print_1(client, userdata, message):
    global list_pharma_data,df_pharma_data
    if(message.topic=="pharma_CADS_to_NQ_GeneralData01"):
        # verify_query_data(message.payload)
        phrama_CADS_to_NQ_GeneralData01_queue.put((message.payload, message.topic))
        # mess,signature = splitTheMessage(message.payload)
        # if verify(Cloud_ADS_pub,mess,signature):
        #    hash_verify(mess)
    elif(message.topic=="pharma_CADS_to_NQ_Range_date01"):
        verify_query_data(message.payload)
        # phrama_CADS_to_NQ_GeneralData01_queue.put((message.payload, message.topic))
        # mess,signature = splitTheMessage(message.payload)
        # if verify(Cloud_ADS_pub,mess,signature):
        #    hash_verify(mess)
    elif(message.topic=="pharma_CADS_to_NQ_Range_variable_01"):
        verify_query_data(message.payload)
        # mess,signature = splitTheMessage(message.payload)
        # if verify(Cloud_ADS_pub,mess,signature):
        #    hash_verify(mess)
    # elif(message.topic=="pharma_CADS_to_NQ/done"):
    #     if((message.payload).decode("utf-8")=="done"):
    #         # print(list_pharma_data)
    #         df_pharma_data=df_pharma_data.append(list_pharma_data,ignore_index=True)
    #         list_pharma_data.clear()
    #         print("received data from CADS at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])  
    #         publishResult("done","pharma_to_logi_done_1",host_local)
    #         # print(df_pharma_data)
    elif(message.topic=="NQ_exit"):
        print("exit the query")
        client.disconnect()

# for the data from the logistic data
def on_message_print_2(client, userdata, message):
    global df_pharma_data,df_logi_data,list_logi_data,process_status
    if(message.topic=="logi_CADS_to_pharma_query_1"):
        mess,signature = splitTheMessage(message.payload)
        if verify(Cloud_ADS_pub,mess,signature):
           hash_verify_logi(mess)
    # elif(message.topic=="logi_CADS_to_pharma_query/done"):
    #     if((message.payload).decode("utf-8")=="done"):
    #         # print(list_pharma_data)
    #         df_logi_data=df_logi_data.append(list_logi_data,ignore_index=True)
    #         print("received data from logistics at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])    
    #         list_logi_data.clear()
    #     # print(df_pharma_data)
    #     # print(df_logi_data)
    #     df=pd.merge(df_pharma_data,df_logi_data, on='uni_pro_id',how = 'inner')
    #     print(df)
    #     print("Joined data at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])   
    #     df_logi_data=pd.DataFrame()
    #     df_pharma_data=pd.DataFrame()
            
    elif(message.topic=="NQ_exit"):
        print("exit the query")
        process_status=False
        print(process_status)
        client.disconnect()
        sys.exit()

topic01 = [ "pharma_CADS_to_NQ_GeneralData01","pharma_CADS_to_NQ_Range_date01","pharma_CADS_to_NQ_Range_variable_01","pharma_CADS_to_NQ/done","NQ_exit"]
topic02 = ["logi_CADS_to_pharma_query_1","logi_CADS_to_pharma_query/done","NQ_exit"]

def subscribe_thread_1(topic,host1,PORT):
    sub.callback(on_message_print_1, topic, hostname=host1, port=PORT)

def subscribe_thread_2(topic,host2,PORT):
    # print(host2)
    sub.callback(on_message_print_2, topic, hostname=host2, port=PORT)

def process_thread_1():
    global process_status
    while process_status:
        message = phrama_CADS_to_NQ_GeneralData01_queue.get(block=True)
        topic = message[1]
        payload = message[0]
        verify_query_data(payload)

        # if topic == "pharma_CADS_to_NQ/done":
        #     if((message).decode("utf-8")=="done"):
        #         # print(list_pharma_data)
        #         df_pharma_data=df_pharma_data.append(list_pharma_data,ignore_index=True)
        #         list_pharma_data.clear()
        #         print("received data from CADS at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])  
        #         # publishResult("done","pharma_to_logi_done_1",host_local)
        # else:
        #     verify_query_data(payload)
        # # if topic == "":

        


subscribe1 = Thread(target=subscribe_thread_1,args=(topic01,host_cloud_ads_1,PORT,)) # Listen from the Cloud ADS
subscribe2 = Thread(target=subscribe_thread_2,args=(topic02,host_local,PORT,)) # Listen from the logi_CADS

process1 = Thread(target=process_thread_1)

subscribe1.start()
subscribe2.start()
process1.start()
subscribe1.join()

subscribe2.join()
process1.join()
# Subscribe the data


# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************