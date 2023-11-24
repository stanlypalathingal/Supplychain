import warnings
warnings.filterwarnings("ignore")

import json
from datetime import datetime
import sys
from threading import Thread
import time
import pandas as pd
# benchinmarking data
time_from_block_1 = time.time()
benchmarking = []
# df_benchmark = pd.DataFrame()
# print_result = sys.argv[1]
# print_result =input("verifier - print the result  y/n   ")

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

benchmarking = []
df_p_cads_data = pd.DataFrame()
df_p_block_data = pd.DataFrame()

import pika
with open('../common_things.json') as f:
    broker=json.load(f)
host_global = broker["host_global"]
host_local = broker["host_local"]
system = broker["system"]
print_result = broker["print_result"]
port = 5672

# Load the Keys
with open('data/Node_verifier_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())
with open('data/Node_verifier_pub.pem', 'r') as f:
    public_key = RSA.importKey(f.read())

with open('data/Node_miner_1_pub.pem', 'r') as f:
    public_key_Node_Miner = RSA.importKey(f.read())

# load the public key of the Node_query
with open('data/Node_Query_pub.pem', 'r') as f:
    Node_query_pub = RSA.importKey(f.read())

with open('data/Node_Display_pub.pem', 'r') as f:
    Cloud_ADS_pub = RSA.importKey(f.read())

    
#Encryption adn Decryption
def encrypt(key,data):
    cipher = Cipher_PKCS1_v1_5.new(key)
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
                                            # *********** RabbitMQ Related Start ***********
# *****************************************************************************************************************************************************

def publishResult(message,queue,host):
    connection = pika.BlockingConnection(pika.ConnectionParameters(host))
    channel = connection.channel()
    channel.queue_declare(queue=queue)
    channel.basic_publish(exchange='', routing_key=queue, body=message)
    # print("Message sent:", message)
    connection.close()

# global txn_data,block_hash,block_no
def on_message_print_1(channel, method,properties, message):
    global sym_Key, verification_status,df_p_cads_data
    global time_from_block_1,df_p_block_data

    if(method.routing_key == "CADS_to_verifier_symKey_"+system):
        mess,signature = splitTheMessage(message)
        # print(mess)
        if(verify(Cloud_ADS_pub,mess,signature)):
            # print(mess)
            sym_Key= bytes.fromhex(mess)
            # print(sym_Key)
    
    elif(method.routing_key=="CADS_to_verifier_encFile_"+system):
        fileToSend = message
        hex1=sym_Key.hex()
        # print(sym_Key)
        # print(fileToSend)
        cipher_text = encrypt(Node_query_pub,hex1)
        signature = sign(private_key,hex1)
        publishResult(cipher_text+b'signature'+signature,"verifier_to_query_symKey_"+system,host_global)
        publishResult(fileToSend,"verifier_to_query_encFile_"+system,host_global)

    
    elif(method.routing_key =="CADS_to_verifier__vo_symKey_"+system):
        mess,signature = splitTheMessage(message)
        # print(mess)
        if(verify(Cloud_ADS_pub,mess,signature)):
            # print(mess)
            sym_Key= bytes.fromhex(mess)
            # print(sym_Key)
    
    elif(method.routing_key =="CADS_to_verifier_vo_encFile_"+system):
        file_decrypt(sym_Key,message,"data/vo_cads_pharma.csv")
        df_p_cads_data = pd.read_csv("data/vo_cads_pharma.csv")
        df_hash = df_p_cads_data["Txn_hash"]
        # print(df_hash)

        df_hash.to_csv("data/vo_txn_hash.csv",mode="w+",header=False,index=False)
        query_data_result("data/vo_txn_hash.csv",public_key_Node_Miner,
                          "verifier_to_miner_multi_txn_hash_sym_key_"+system,
                          "verifier_to_miner_multi_txn_hash_file_"+system,host_local)

    elif(method.routing_key=="miner_to_verifier_sym_key_"+system):
        mess,signature = splitTheMessage(message)
        # print(mess)
        if(verify(public_key_Node_Miner,mess,signature)):
            # print(mess)
            sym_Key= bytes.fromhex(mess)

    elif(method.routing_key =="miner_to_verifier_enc_file_"+system):
        # df_logi_dec_data = decFile_verifier(logi_veri_sym_key,message)
        file_decrypt(sym_Key,message,"data/vo_block_pharma.csv")
        # f=Fernet(sym_Key)
        # # print("\npharma_block decryption started at ",datetime.now().strftime("%H:%M:%S.%f")[:-3]) 
        # mess= (f.decrypt(message))
        # mess=mess.decode()
        df_p_block_data=pd.read_csv("data/vo_block_pharma.csv")
        # print(df_p_block_data)

        time_from_block_1 = time.time()
        df=pd.merge(df_p_cads_data,df_p_block_data, on=['Txn_hash','on_chain_data'],how = 'inner')
        if print_result=="y":
            print(df)
        df.to_csv("data/vo_to_NQ.csv",mode="w+",header=True,index=False)
        query_data_result("data/vo_to_NQ.csv",Node_query_pub,"vo_NQ_sym_key_"+system,"vo_NQ_hash_file_"+system,host_global)

        df_p_cads_data = pd.DataFrame()
        df_p_block_data = pd.DataFrame()

    elif(method.routing_key =="NVer_exit"):
        if(print_result=="y"):
            print("Exit NVer_exit  "+system)
        channel.stop_consuming()
        sys.exit()


def on_message_print_2(channel, method,properties, message):
    global verification_status
    # print("received")
    if(method.routing_key=="NQ_host_verifier_"+system):
        # print(decrypt())
        mess1, verification_status = (message).split(b'verification')
        mess,signature = splitTheMessage(mess1)
        if(verify(Node_query_pub,mess,signature)):
            if(print_result=="y"):
                print("Received request for data from query node  ")
                # print(mess)
            cipher_text = encrypt(Cloud_ADS_pub,mess)
            signature = sign(private_key,mess)
            publishResult(cipher_text+b'signature'+signature+b'verification'+verification_status,
                          "verifier_to_CADS_"+system,host_local)


    elif(method.routing_key=="NQ_host_verifier_benchmarking_"+system):
        # print(decrypt())
        mess1, verification_status = (message).split(b'verification')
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
            publishResult(cipher_text+b'signature'+signature+b'verification'+verification_status,
                          "verifier_to_CADS_benchmarking_"+system,host_local)
    
    elif(method.routing_key=="NVer_exit"):
        if(print_result=="y"):
            print("Exit the NVer_exit  "+system)
        channel.stop_consuming()
        time.sleep(5)
        sys.exit()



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

# Subscribe the data
queue01 = ["CADS_to_verifier_symKey_"+system,"CADS_to_verifier_encFile_"+system,"CADS_to_verifier__vo_symKey_"+system,"CADS_to_verifier_vo_encFile_"+system,
           "miner_to_verifier_sym_key_"+system,"miner_to_verifier_enc_file_"+system ,"NVer_exit"]
queue02 = ["NQ_host_verifier_"+system,"NQ_host_verifier_benchmarking_"+system,"NVer_exit"]

subscribe1 = Thread(target=subscribe_thread_1,args=(queue01,host_local,port)) # Listen from the Cloud ADS and miner
subscribe2 = Thread(target=subscribe_thread_2,args=(queue02,host_global,port)) # Listen query nodes

subscribe1.start()
subscribe2.start()

subscribe1.join()
subscribe2.join()

# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************
