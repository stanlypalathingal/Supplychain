# this is used to subscribe from other entities
# it will be execcuted and called by node_query.py file
# this subsscribes differnt topics

import warnings
warnings.filterwarnings("ignore")

from datetime import datetime
import pandas as pd
from threading import Thread
import json

import time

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
sym_Key = {}
# no_of_devices =3    # tells the number of devices to collect data from

# Load the Keys
with open('data/Node_Query_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())
with open('data/Node_Query_pub.pem', 'r') as f:
    public_key = RSA.importKey(f.read())

def load_public_key(file_path):
    with open(file_path, 'r') as f:
        return RSA.importKey(f.read())

Node_verifier_pub = {} # stores the public key of other entities

general_query_topics = ["verifier_to_query_symKey_","verifier_to_query_encFile_","vo_NQ_sym_key_","vo_NQ_hash_file_"]
query_topics =[]
with open("data/merged_1.json", "r") as f:
        metadata = json.load(f)

system = list(metadata.keys())
for i in range(len(system)):
    print("\nsubscribing to ",system[i])
    for j in range(len(general_query_topics)):
        # print(general_query_topics[j]+system[i])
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
# clearFiles("data/query_result_from_CADS.csv")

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

    # clearFiles("data/pharma_to_logi_temp_data.csv")
    # clearFiles("data/query_data.csv")
    # clearFiles("data/query_data_hash.csv")
    # clearFiles("data/query_result_from_CADS.csv")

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
                                            # *********** RabbitMQ Related Start ***********
# *****************************************************************************************************************************************************
import pika
with open('common_things.json') as f:
    broker=json.load(f)
host_global = broker["host_global"]
host_local = broker["host_local"]
port = 5672

def publishResult(message,queue,host):
    connection = pika.BlockingConnection(pika.ConnectionParameters(host))
    channel = connection.channel()
    channel.queue_declare(queue=queue)
    channel.basic_publish(exchange='', routing_key=queue, body=message)
    connection.close()


# for setting time
def on_message_print_1(channel, method,properties, message):
    global time_query_sent
    if(method.routing_key=="NQ_query_sent"):
        time_query_sent=float((message).decode("utf-8"))
        # print(time_query_sent)
            
    elif(method.routing_key=="NQ_exit"):
        print("exit the query")
        channel.stop_consuming()

def on_message_print_2(channel, method,properties, message):
    global sym_Key,df_logi_data, time_results_received,time_query_sent

    for i in range(len(system)):
        # print(system[i])
        if method.routing_key == "verifier_to_query_encFile_"+system[i]:
            time_from_CADS= time.time()
            file_decrypt(sym_Key[system[i]],message,"data/files/query_result_from_"+system[i]+".csv")
            # print("sym key received from   " +system[i], "is ",sym_Key[system[i]])
            df_logi_data=pd.read_csv("data/files/query_result_from_"+system[i]+".csv",header=0)
            if(len(df_logi_data)>0):
                # print("received encrypted file from verifier")
                # print(method.routing_key)
                # print("data received from   "+system[i])
                print(df_logi_data)
            clearFiles("data/files/query_result_from_"+system[i]+".csv")
            print("process ended at time =  ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
            time_results_received = time.time()
            print("total time taken "+system[i]+"  = ",time_results_received-time_query_sent)

        elif method.routing_key == "verifier_to_query_symKey_"+system[i]:
            # print("sym key received from   "+system[i])
            # print(method.routing_key)
            mess,signature = splitTheMessage(message)
            if(verify(Node_verifier_pub[system[i]],mess,signature)):
                # sym_Key= bytes.fromhex(mess)
                sym_Key[system[i]] = bytes.fromhex(mess)
                # print("sym key from ",system[i], sym_Key[system[i]])
        

        elif method.routing_key == "vo_NQ_hash_file_"+system[i]:
            time_from_CADS= time.time()
            file_decrypt(sym_Key[system[i]],message,"data/files/vo_query_result_from_"+system[i]+".csv")
            # print("sym key received from   " +system[i], "is ",sym_Key[system[i]])
            df_pharma_data=pd.read_csv("data/files/vo_query_result_from_"+system[i]+".csv",header=0)
            if(len(df_pharma_data)>0):
                # print("VO received from   "+system[i])
                # print(method.routing_key)
                print(df_pharma_data)
            clearFiles("data/files/vo_query_result_from_"+system[i]+".csv")
            print("process ended at time =  ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
            time_results_received = time.time()
            print("total time taken  "+system[i]+"  = ",time_results_received-time_query_sent)
                
                # print("\nreceived data from CADS at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
            # hash_verify()
        elif method.routing_key == "vo_NQ_sym_key_"+system[i]:
            # print("sym key received from   "+system[i])
            # print(method.routing_key)
            mess,signature = splitTheMessage(message)
            if(verify(Node_verifier_pub[system[i]],mess,signature)):
                # sym_Key= bytes.fromhex(mess)
                # print("sym key verified ", sym_Key)
                sym_Key[system[i]] = bytes.fromhex(mess)
                # print("sym key from ",system[i], sym_Key[system[i]])

        elif(method.routing_key =="NQ_exit"):
            print("exit the query")
            channel.stop_consuming()


def subscribe_thread_1(queue01,host1,port):
    connection = pika.BlockingConnection(pika.ConnectionParameters(host=host1, port=port))
    channel = connection.channel()
    # Ensure that the queue exists
    for queue_name in queue01:
        channel.queue_declare(queue=queue_name)
        channel.basic_consume(queue=queue_name,
                              on_message_callback=on_message_print_1,
                              auto_ack=True)

    # Start consuming messages from the queue
    channel.basic_consume(queue=queue_name,on_message_callback=on_message_print_1,auto_ack=True)
    channel.start_consuming()


def subscribe_thread_2(queue02,host2,port):
    connection = pika.BlockingConnection(pika.ConnectionParameters(host=host2, port=port))
    channel = connection.channel()
    # Ensure that the queue exists
    for queue_name in queue02:
        channel.queue_declare(queue=queue_name)
        channel.basic_consume(queue=queue_name,
                              on_message_callback=on_message_print_2,
                              auto_ack=True)

    # Start consuming messages from the queue
    channel.basic_consume(queue=queue_name,on_message_callback=on_message_print_2,auto_ack=True)
    channel.start_consuming()

queue01 = ["NQ_query_sent","NQ_exit"]
queue02 = query_topics

subscribe1 = Thread(target=subscribe_thread_1,args=(queue01,host_local,port)) # Listen from the query layer itself for getting time
subscribe2 = Thread(target=subscribe_thread_2,args=(queue02,host_global,port)) # Common for listening from the verifiers

subscribe1.start()
subscribe2.start()

subscribe1.join()
subscribe2.join()

# *****************************************************************************************************************************************************
                                            # *********** RabbitMQ Related End ***********
# *****************************************************************************************************************************************************