# this is used to subscribe from other entities
# it will be execcuted and called by node_query.py file
# this subsscribes differnt topics

import warnings
warnings.filterwarnings("ignore")

from datetime import datetime
import csv
import pandas as pd
import paho.mqtt.publish as pb
import paho.mqtt.subscribe as sub
from threading import Thread
import json

import time
with open('mqtt_ip.json') as f:
    ip=json.load(f)
# print(config['ip_address'])
host_local=ip["local"]
host_validator=ip["validator_1"]
host_verifier_1 = ip["host_veri_and_query_1"]
host_verifier_2 = ip["host_verifier_2"]
host_cloud_ads_1 = ip["cloud_ads_1"]
# ip =[host_local,host_cloud_ads_1,host_validator,host_verifier]
PORT = 1883

df_pharma_data = pd.DataFrame()
df_logi_data = pd.DataFrame()
df_query_data = pd.DataFrame()
list_pharma_data=[]
list_logi_data = []

# benchinmarking data
time_query_sent = time_results_received = time_from_CADS = time_logi_data = time_pharma_to_logi = time.time()
benchmarking = []
# df_benchmark = pd.DataFrame()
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
# no_of_devices =3    # tells the number of devices to collect data from

# Load the Keys
with open('data/Node_Query_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())
with open('data/Node_Query_pub.pem', 'r') as f:
    public_key = RSA.importKey(f.read())
# with open('data/Node_Validator_pub.pem', 'r') as f:
#     Node_validator_pub = RSA.importKey(f.read())
# with open('data/Node_01_pub.pem', 'r') as f:
#     Node_01_pub = RSA.importKey(f.read())
# with open('data/Node_02_pub.pem', 'r') as f:
#     Node_02_pub = RSA.importKey(f.read())
# with open('data/Node_03_pub.pem', 'r') as f:
#     Node_03_pub = RSA.importKey(f.read())


# with open('data/Cloud_ADS_pub.pem', 'r') as f:
#     Cloud_ADS_pub = RSA.importKey(f.read())

# # load the public key of the verifiers
# with open('data/Node_verifier_pub.pem', 'r') as f:
#     Node_verifier_pub = RSA.importKey(f.read())



def load_public_key(file_path):
    with open(file_path, 'r') as f:
        return RSA.importKey(f.read())

Node_verifier_pub = {}
# # Load the public key for system1
# Node_verifier_pub['system1'] = load_public_key('data/Node_verifier_pub.pem')

# # Load the public key for system2
# Node_verifier_pub['system2'] = load_public_key('data/Node_verifier_2_pub.pem')


general_query_topics = ["verifier_to_query_symKey_","verifier_to_query_encFile_","vo_NQ_sym_key_","vo_NQ_hash_file_"]
query_topics =[]
with open("merged_1.json", "r") as f:
        metadata = json.load(f)

system = list(metadata.keys())
for i in range(len(system)):
    # print(systems[i])
    for j in range(len(general_query_topics)):
        print(general_query_topics[j]+system[i])
        Node_verifier_pub[system[i]] = load_public_key('data/Node_verifier_pub_'+system[i]+'.pem')
        query_topics.append(general_query_topics[j]+system[i])
query_topics.append("NQ_exit")

    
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

def file_decrypt(sym_key,message,filename):
    # print(sym_Key)
    f=Fernet(sym_key)
    # print(message)
    mess= (f.decrypt(message))
    mess=mess.decode()
    
    dataFromCADS=open(filename,"w+")
    dataFromCADS.write(mess)
    dataFromCADS.close()
# *****************************************************************************************************************************************************
                                            # *********** Cryptography Related End ***********
# *****************************************************************************************************************************************************
def clearFiles(file):
	f = open(file, "w+")
	f.truncate()
	f.close()
clearFiles("data/query_result_from_CADS.csv")

# Encrypting files
# there may be isntances when information from another node required for verification. 
# this asks for that information from other entities
# def query_data_result(filename):
#     global time_pharma_to_logi
#     f=open(filename)
#     file=f.read()
#     byteFile= bytes(file,"utf-8")
#     symKey=Fernet.generate_key() # generate symmetric key
#     hex1=symKey.hex()
#     # print(symKey)
#     f=Fernet(symKey)
#     fileToSend = f.encrypt(byteFile)
#     cipher_text = encrypt(Node_verifier_pub,hex1)
#     signature = sign(private_key,hex1)
#     publishResult(cipher_text+b'signature'+signature,"pharma_NQ_to_logi_CADS_symKey",host_local)
#     # print("send key")
#     publishResult(fileToSend,"pharma_NQ_to_logi_CADS_encFile",host_local)
#     time_pharma_to_logi= time.time()
    # print("sent file to query")

def splitTheMessage(mess):
    mess1=mess.split(b'signature')
    mess =(decrypt(private_key,(mess1[0])))
    return mess,mess1[1] # first variable is message and second variable is the signature

# this function does the simple verification. 
# Checks the data and the hash received are correct or not
# this is used for the information from pharma
# it compares the data with the hash received
def hash_verify():
    global list_pharma_data,df_pharma_data

    df_hash=df_pharma_data[['hash']]
    df_pharma_data.drop("hash",axis=1,inplace=True)
    df_pharma_data.to_csv("data/query_data.csv",mode="w+",index=False)
    df_hash.to_csv("data/query_data_hash.csv",mode="w",index=False)
    with open("data/query_data.csv") as file:
        content_data=file.readlines()
    with open("data/query_data_hash.csv") as file:
        content_hash=file.readlines()

    # verifying hte hashes 
    for x in range(1,len(df_pharma_data)+1):
        if((hashing_details(content_data[x].rstrip("\n")))==content_hash[x].rstrip("\n")):
            None
        else:
            print("incorrect hash for the data")
            print(content_data[x])

    # Sending files to Logi_CADS
    logi_data = df_pharma_data[["uni_pro_id","logi_id"]]
    logi_data.to_csv("data/pharma_to_logi_temp_data.csv",mode="w+",index=False)

    # query_data_result("data/pharma_to_logi_temp_data.csv")

    # print("send data to logi at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])  
    logi_data=pd.DataFrame()

    clearFiles("data/pharma_to_logi_temp_data.csv")
    clearFiles("data/query_data.csv")
    clearFiles("data/query_data_hash.csv")
    clearFiles("data/query_result_from_CADS.csv")

# this function does the simple verification. 
# Checks the data and the hash received are correct or not
# it compares the data with the hash received
# this is used for the information from logi
def hash_verify_logi():
    global df_pharma_data,df_logi_data
    df_benchmark = pd.DataFrame()
    benchmarking=[]
    df_hash=df_logi_data[['hash']]
    df_logi_data.drop("hash",axis=1,inplace=True)
    df_logi_data.to_csv("data/logi_query_data_from_logi_CADS.csv",mode="w+",index=False)
    df_hash.to_csv("data/logi_query_data_from_logi_CADS_hash.csv",mode="w",index=False)

    with open("data/logi_query_data_from_logi_CADS.csv") as file:
        content_data=file.readlines()
    with open("data/logi_query_data_from_logi_CADS_hash.csv") as file:
        content_hash=file.readlines()
    for x in range(1,len(df_logi_data)+1):
        if((hashing_details(content_data[x].rstrip("\n")))==content_hash[x].rstrip("\n")):
            None
        else:
            print("incorrect hash for the data")
            print(content_data[x])

    
    
    # print("Joined data at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])   
    
    # print(time_from_CADS-time_query_sent)
    # print(time_logi_data-time_pharma_to_logi)
    # print(time_after_join-time_logi_data)
    # print(time_logi_data-time_query_sent)


    
    df_logi_data=pd.DataFrame()
    df_pharma_data=pd.DataFrame()
    clearFiles("data/logi_query_data_from_logi_CADS.csv")
    clearFiles("data/logi_query_data_from_logi_CADS_hash.csv.csv")
    clearFiles("data/query_data_hash.csv")

def merge_data():
    df=pd.merge(df_pharma_data,df_logi_data, on='uni_pro_id',how = 'inner')
    # print(len(df))
    if(len(df)>0):
        print(df.drop_duplicates())
    else:
        print("\nData requested is not present in company database\n")
    time_after_join= time.time()
    bench_dict = {"total_data": len(df),"time_query_CADS":round(time_from_CADS-time_query_sent,3),"time_to_logi_&_back":round(time_logi_data-time_pharma_to_logi,2),
                    'time_to_join':round(time_after_join-time_logi_data,2),'total_time': round(time_logi_data-time_query_sent,2)}
    print("total time  = ", time_logi_data-time_query_sent)
    benchmarking.append(bench_dict)
    df_benchmark = df_benchmark.append(benchmarking,ignore_index = False)
    df_benchmark.to_csv("../benchmarking.csv",mode="a+",header=False,index=False)
    
    # clear files and data frames
    
    df=pd.DataFrame()







# *****************************************************************************************************************************************************
                                            # *********** MQTT Related Start ***********
# *****************************************************************************************************************************************************
# function to publish
def publishResult(value,publish_topic,host):
    pb.single(publish_topic, value, 0, False, host, PORT)

# Queues
# phrama_CADS_to_NQ_GeneralData01_queue = queue.Queue()
# process_status =True

# def on_message_print_1(client, userdata, message):
#     global list_pharma_data,df_pharma_data, sym_Key, time_results_received,time_query_sent
#     # if(message.topic in ["pharma_CADS_to_NQ_GeneralData01", "pharma_CADS_to_NQ_Range_date01", "verifier_to_query_symKey", "verifier_to_query_encFile"]):
#     #     topic = message[1]
#     #     payload = message[0]
#     system = "system1"
#     if message.topic == "verifier_to_query_encFile_"+system:
#         time_from_CADS= time.time()
#         file_decrypt(sym_Key,message.payload,"data/query_result_from_veri.csv")
#         df_pharma_data=pd.read_csv("data/query_result_from_veri.csv",header=0)
#         if(len(df_pharma_data)>0):
#             # print("received encrypted file from verifier")
#             print(df_pharma_data)
#         clearFiles("data/query_result_from_CADS.csv")
        
#         print("process ended at time =  ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
#         time_results_received = time.time()
#         print("total time taken 1 = ",time_results_received-time_query_sent)
            
#             # print("\nreceived data from CADS at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
#         hash_verify()
#     elif message.topic == "verifier_to_query_symKey_"+system:
#         # print("received sym key from CADS")
#         mess,signature = splitTheMessage(message.payload)
#         if(verify(Node_verifier_pub,mess,signature)):
#             sym_Key= bytes.fromhex(mess)
#             # print("sym key verified ", sym_Key)
    
#     elif message.topic == "vo_NQ_hash_file_"+system:
#         time_from_CADS= time.time()
#         file_decrypt(sym_Key,message.payload,"data/query_result_from_veri.csv")
#         df_pharma_data=pd.read_csv("data/query_result_from_veri.csv",header=0)
#         if(len(df_pharma_data)>0):
#             # print("received encrypted file from verifier")
#             print(df_pharma_data)
#         clearFiles("data/query_result_from_CADS.csv")
#         # print("process ended at time =  ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
#         time_results_received = time.time()
#         print("total time taken 2 = ",time_results_received-time_query_sent)
            
#             # print("\nreceived data from CADS at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
#         # hash_verify()
#     elif message.topic == "vo_NQ_sym_key_"+system:
#         # print("received sym key from CADS")
#         mess,signature = splitTheMessage(message.payload)
#         if(verify(Node_verifier_pub,mess,signature)):
#             sym_Key= bytes.fromhex(mess)
#             # print("sym key verified ", sym_Key)



#         # phrama_CADS_to_NQ_GeneralData01_queue.put((message.payload, message.topic))



#     elif(message.topic=="NQ_exit"):
#         print("exit the query")
#         client.disconnect()

# for setting time
def on_message_print_2(client, userdata, message):
    global time_query_sent
    # if(message.topic=="logi_to_pharma_NQ_symKey"):
    #     phrama_CADS_to_NQ_GeneralData01_queue.put((message.payload, message.topic))
    # elif(message.topic=="logi_to_pharma_NQ_encFile"):
    #     phrama_CADS_to_NQ_GeneralData01_queue.put((message.payload, message.topic))
    if(message.topic=="NQ_query_sent"):
        time_query_sent=float((message.payload).decode("utf-8"))
        # print(time_query_sent)
            
    elif(message.topic=="NQ_exit"):
        print("exit the query")
        # process_status=False
        # print(process_status)
        client.disconnect()
        # process_thread_1()

# def on_message_print_3(client, userdata, message):
#     global sym_Key,df_logi_data, time_results_received,time_query_sent
#     # if(message.topic in ["pharma_CADS_to_NQ_GeneralData01", "pharma_CADS_to_NQ_Range_date01", "verifier_to_query_symKey", "verifier_to_query_encFile"]):
#     #     topic = message[1]
#     #     payload = message[0]

#     system = "system2"
#     if message.topic == "verifier_to_query_encFile_"+system:
#         time_from_CADS= time.time()
#         file_decrypt(sym_Key,message.payload,"data/query_result_from_veri_2.csv")
#         df_logi_data=pd.read_csv("data/query_result_from_veri_2.csv",header=0)
#         if(len(df_logi_data)>0):
#             # print("received encrypted file from verifier")
#             print("printing logistic data")
#             print(df_logi_data)
#         clearFiles("data/query_result_from_veri_2.csv")
#         time_results_received = time.time()
#         print("total time taken 3 = ",time_results_received-time_query_sent)
            
#             # print("\nreceived data from CADS at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
#         # hash_verify_logi()

#     elif message.topic == "verifier_to_query_symKey_"+system:
#         # print("received sym key from verifier 2")
#         mess,signature = splitTheMessage(message.payload)
#         if(verify(Node_verifier_pub,mess,signature)):
#             sym_Key= bytes.fromhex(mess)
#             # print("sym key verified ", sym_Key)
    

#     elif message.topic == "vo_NQ_hash_file_"+system:
#         time_from_CADS= time.time()
#         file_decrypt(sym_Key,message.payload,"data/query_result_from_veri.csv")
#         df_pharma_data=pd.read_csv("data/query_result_from_veri.csv",header=0)
#         if(len(df_pharma_data)>0):
#             # print("received encrypted file from verifier")
#             print(df_pharma_data)
#         clearFiles("data/query_result_from_CADS.csv")
#         # print("process ended at time =  ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
#         time_results_received = time.time()
#         print("total time taken 4 = ",time_results_received-time_query_sent)
            
#             # print("\nreceived data from CADS at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
#         # hash_verify()
#     elif message.topic == "vo_NQ_sym_key_"+system:
#         # print("received sym key from CADS")
#         mess,signature = splitTheMessage(message.payload)
#         if(verify(Node_verifier_pub,mess,signature)):
#             sym_Key= bytes.fromhex(mess)
#             # print("sym key verified ", sym_Key)

#     elif(message.topic=="NQ_exit"):
#         print("exit the query")
#         # process_status=False
#         # print(process_status)
#         client.disconnect()

# general_query_topics = ["verifier_to_query_symKey_","verifier_to_query_encFile_","vo_NQ_sym_key_","vo_NQ_hash_file_"]
# query_topics =[]
# with open("merged_1.json", "r") as f:
#         metadata = json.load(f)

# systems = list(metadata.keys())
# for i in range(len(systems)):
#     # print(systems[i])
#     for j in range(len(general_query_topics)):
#         print(general_query_topics[j]+systems[i])
#         query_topics.append(general_query_topics[j]+systems[i])

# print(query_topics)

def on_message_print_4(client, userdata, message):
    global sym_Key,df_logi_data, time_results_received,time_query_sent

    # system = ['system1', 'system2']
    for i in range(len(system)):
        # print(system[i])
        if message.topic == "verifier_to_query_encFile_"+system[i]:
            time_from_CADS= time.time()
            file_decrypt(sym_Key,message.payload,"data/files/query_result_from_"+system[i]+".csv")
            df_logi_data=pd.read_csv("data/files/query_result_from_"+system[i]+".csv",header=0)
            if(len(df_logi_data)>0):
                # print("received encrypted file from verifier")
                print("printing logistic data")
                print(df_logi_data)
            clearFiles("data/files/query_result_from_"+system[i]+".csv")
            time_results_received = time.time()
            print("total time taken "+system[i]+"  = ",time_results_received-time_query_sent)

        elif message.topic == "verifier_to_query_symKey_"+system[i]:
            # print("received sym key from verifier 2")
            mess,signature = splitTheMessage(message.payload)
            if(verify(Node_verifier_pub[system[i]],mess,signature)):
                sym_Key= bytes.fromhex(mess)
                # print("sym key verified ", sym_Key)
        

        elif message.topic == "vo_NQ_hash_file_"+system[i]:
            time_from_CADS= time.time()
            file_decrypt(sym_Key,message.payload,"data/files/query_result_from_"+system[i]+".csv")
            df_pharma_data=pd.read_csv("data/files/query_result_from_"+system[i]+".csv",header=0)
            if(len(df_pharma_data)>0):
                # print("received encrypted file from verifier")
                print(df_pharma_data)
            clearFiles("data/files/query_result_from_"+system[i]+".csv")
            # print("process ended at time =  ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
            time_results_received = time.time()
            print("total time taken  "+system[i]+"  = ",time_results_received-time_query_sent)
                
                # print("\nreceived data from CADS at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
            # hash_verify()
        elif message.topic == "vo_NQ_sym_key_"+system[i]:
            # print("received sym key from CADS")
            mess,signature = splitTheMessage(message.payload)
            if(verify(Node_verifier_pub[system[i]],mess,signature)):
                sym_Key= bytes.fromhex(mess)
                # print("sym key verified ", sym_Key)

        elif(message.topic=="NQ_exit"):
            print("exit the query")
            client.disconnect()
common_topic = ["verifier_to_query_symKey_","verifier_to_query_encFile_","vo_NQ_sym_key_","vo_NQ_hash_file_"]

topic01 = [ 
            # "pharma_CADS_to_NQ_GeneralData01","pharma_CADS_to_NQ_Range_date01","pharma_CADS_to_NQ_Range_variable_01","pharma_CADS_to_NQ/done",
           "verifier_to_query_symKey_system1","verifier_to_query_encFile_system1","vo_NQ_sym_key_system1","vo_NQ_hash_file_system1","NQ_exit"]
topic02 = [
            # "logi_CADS_to_pharma_query_1","logi_CADS_to_pharma_query/done",
        #    "logi_to_pharma_NQ_symKey","logi_to_pharma_NQ_encFile",
           "NQ_query_sent","NQ_exit"]

# topic03 = ["verifier_to_query_symKey_system2","verifier_to_query_encFile_system2","vo_NQ_sym_key_system2","vo_NQ_hash_file_system2","NQ_exit"]

topic04 = query_topics

# query_topics = ["verifier_to_query_symKey_system2","verifier_to_query_encFile_system2","vo_NQ_sym_key_system2","vo_NQ_hash_file_system2"]

# def subscribe_thread_1(topic,host1,PORT):
#     sub.callback(on_message_print_1, topic01, hostname=host1, port=PORT)

def subscribe_thread_2(topic,host2,PORT):
    # print(host2)
    sub.callback(on_message_print_2, topic02, hostname=host2, port=PORT)

# def subscribe_thread_3(topic,host3,PORT):
#     sub.callback(on_message_print_3, topic03, hostname=host3, port=PORT)

def subscribe_thread_4(topic,host3,PORT):
    sub.callback(on_message_print_4, topic04, hostname=host3, port=PORT)

# def process_thread_1():
#     global process_status, df_pharma_data,df_logi_data,time_from_CADS,time_logi_data,sym_Key
#     while process_status:
#         message = phrama_CADS_to_NQ_GeneralData01_queue.get(block=True)
#         topic = message[1]
#         payload = message[0]

#         if topic == "verifier_to_query_encFile":
#             time_from_CADS= time.time()
#             f=Fernet(sym_Key)
#             mess= (f.decrypt(payload))
#             mess=mess.decode()
#             dataFromCADS=open("data/query_result_from_CADS.csv","a+")
#             dataFromCADS.write(mess)
#             dataFromCADS.close()
#             df_pharma_data=pd.read_csv("data/query_result_from_CADS.csv",header=0)
#             if(len(df_pharma_data)>0):
#                 print("received encrypted file from CADS")
#                 print(df_pharma_data)
#             clearFiles("data/query_result_from_CADS.csv")
            
#             # print("\nreceived data from CADS at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
#             hash_verify()
#         elif topic == "verifier_to_query_symKey":
#             # print("received sym key from CADS")
#             mess,signature = splitTheMessage(payload)
#             if(verify(Cloud_ADS_pub,mess,signature)):
#                 sym_Key= bytes.fromhex(mess)
#                 # print("sym key verified")
#         elif topic == "logi_to_pharma_NQ_encFile":
#             f=Fernet(sym_Key)
#             mess= (f.decrypt(payload))
#             mess=mess.decode()
#             # print(mess)
#             # print(type(mess))
#             # dataFromCADS=open("data/logi_result_from_logi_CADS.csv","a+")
#             # dataFromCADS.write(mess)
#             # dataFromCADS.close()

#             # Create a DataFrame from the string data
#             # trial_df = pd.read_csv(StringIO(mess))
#             df_logi_data = pd.read_csv(StringIO(mess))

#             if len(df_logi_data)> 0:
#                 print("received encrypted file from logi_CADS")
#                 print(df_logi_data)
#                 # df_logi_data = trial_df
#                 # df_logi_data=pd.read_csv("data/logi_result_from_logi_CADS.csv",header=0)
#                 # print(df_query_data)
#                 # clearFiles("data/logi_result_from_logi_CADS.csv")
#                 time_logi_data = time.time()

#                 # print("\nreceived data from logi_CADS at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
#                 hash_verify_logi()
#             else:
#                 print("no content received while searching with the foreign key")

#             # with open("data/logi_result_from_logi_CADS.csv", "r") as file:
#             #     if file.tell() == 0:
#             #         print("no content received while searching with the foreign key")
#             #     else:
#             #         # Print the file contents
                    
#             #         df_logi_data=pd.read_csv("data/logi_result_from_logi_CADS.csv",header=0)
#             #         print(df_query_data)
#             #         clearFiles("data/logi_result_from_logi_CADS.csv")
#             #         time_logi_data = time.time()

#             #         # print("\nreceived data from logi_CADS at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
#             #         hash_verify_logi()
#         elif topic == "logi_to_pharma_NQ_symKey":
#             # print("received key from logi")
#             mess,signature = splitTheMessage(payload)
#             if(verify(Cloud_ADS_pub,mess,signature)):
#                 sym_Key= bytes.fromhex(mess)
#         # else:
#             # verify_query_data(payload)    

# subscribe1 = Thread(target=subscribe_thread_1,args=(topic01,host_verifier_1,PORT,)) # Listen from the verifier 1
subscribe2 = Thread(target=subscribe_thread_2,args=(topic02,host_local,PORT,)) # Listen from the query layer itself for getting time
# subscribe3 = Thread(target=subscribe_thread_3,args=(topic03,host_verifier_2,PORT,)) # Listen from the verifier 2
subscribe4 = Thread(target=subscribe_thread_4,args=(topic04,host_verifier_2,PORT,)) # Common for listening from the verifiers
# process1 = Thread(target=process_thread_1)

# subscribe1.start()
subscribe2.start()
# subscribe3.start()
subscribe4.start()

# process1.start()
# subscribe1.join()
subscribe2.join()
# subscribe3.join()
subscribe4.start()
# process1.join()
# Subscribe the data


# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************