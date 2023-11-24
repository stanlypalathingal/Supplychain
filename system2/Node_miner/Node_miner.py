import warnings
warnings.filterwarnings("ignore")

from threading import Thread
import pandas as pd
import json
from inbound_oracle_miner import *
import time
import sys

# Load the json file with ip addresses
import pika
with open("../common_things.json") as f:
    broker = json.load(f)

host_local = broker["host_local"]
host_global = broker["host_global"]
system = broker["system"]
print_result = broker["print_result"]
port = 5672

# print_result =input("print the result  y/n   ")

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

with open('data/Node_verifier_pub.pem', 'r') as f:
    Node_verifier_pub = RSA.importKey(f.read())
    
#Encryption and Decryption
def encrypt(key,data):
    # print("encrypting")
    cipher = Cipher_PKCS1_v1_5.new(key)

    # print(cipher.encrypt(data.encode()))
    return cipher.encrypt(data.encode())
def decrypt(key,data):
    try:
        decipher = Cipher_PKCS1_v1_5.new(key)
        return decipher.decrypt(data, None).decode()
    except:
        return None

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
                                            # *********** RabbitMQ Related Start ***********
# *****************************************************************************************************************************************************
# function to publish
def publishResult(message,queue,host):
    connection = pika.BlockingConnection(pika.ConnectionParameters(host))
    channel = connection.channel()
    channel.queue_declare(queue=queue)
    channel.basic_publish(exchange='', routing_key=queue, body=message)
    # print("Message sent:", message)
    connection.close()

# This function split the byte string of data and signature from data nodes.
def splitTheMessage(mess):
    mess1=mess.split(b'signature')
    mess =(decrypt(private_key,(mess1[0])))
    return mess,mess1[1] # first variable is message and second variable is the


def get_vo(channel, method, properties, message):  
    global sym_Key
    
    if method.routing_key== "verifier_to_miner_multi_txn_hash_sym_key_"+system:
        mess,signature = splitTheMessage(message)
        # print(mess)
        if(verify_blockchain(Node_verifier_pub,mess,signature)):
            # print(mess)
            sym_Key= bytes.fromhex(mess)

    elif method.routing_key == "verifier_to_miner_multi_txn_hash_file_"+system:
       
        file_decrypt(sym_Key,message,"data/vo_tx_hash.csv")
        
        df=pd.read_csv("data/vo_tx_hash.csv",header=None)
        # print("received data for multiple_VO")
        print(df)
        vo_blockchain= []
        start_time = time.time()
        for x in range(0,len(df)):
            if(print_result =="y"):
                print(df.iloc[x].item())
                # print(x)
            
            on_chain_data,tx_hash = verification_object(df.iloc[x].item(),print_result)
            my_dict = {"on_chain_data":on_chain_data,"Txn_hash":tx_hash}
            vo_blockchain.append(my_dict)

        end_time = time.time()
        publishResult(str(end_time-start_time), "blockchain_time_"+system,host_global)
        df=pd.DataFrame(vo_blockchain)
        df.to_csv("data/vo_blockchain_to_logi_veri.csv",mode="w+",index=False)
        query_data_result("data/vo_blockchain_to_logi_veri.csv",Node_verifier_pub,
                          "miner_to_verifier_sym_key_"+system,
                          "miner_to_verifier_enc_file_"+system,host_local)
        if(print_result =="y"):
            print(df)

        vo_blockchain.clear()
        df=pd.DataFrame()
        # clearFiles()

   
    elif( method.routing_key =="logi_NV_exit"):
        print("Exit the Miner  "+system)
        channel.stop_consuming()
        time.sleep(5)
        sys.exit()
 
def subscribe_thread_1(queue01, host, port):
    connection = pika.BlockingConnection(pika.ConnectionParameters(host=host, port=port))
    channel = connection.channel()
    for queue_name in queue01:
        channel.queue_declare(queue=queue_name)
        channel.basic_consume(queue=queue_name,
                              on_message_callback=get_vo,
                              auto_ack=True)

    # Start consuming messages from the queue
    channel.basic_consume(queue=queue_name,on_message_callback=get_vo,auto_ack=True)
    channel.start_consuming()

queue01=  ["verifier_to_miner_multi_txn_hash_sym_key_"+system,"verifier_to_miner_multi_txn_hash_file_"+system ,"logi_NV_exit"]
subscribe1 = Thread(target=subscribe_thread_1,args=(queue01,host_local,port)) # Lister from the verifiers

subscribe1.start()
subscribe1.join()
# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************
