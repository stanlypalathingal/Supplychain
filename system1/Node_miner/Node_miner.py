# This file contains the code for the validator node
# This node is responsible for validating the data sent by the data owner
# This node is also responsible for sending the data to the blockchain

import warnings
from threading import Thread
import pandas as pd
from inbound_oracle_miner import *
import json
import time
import sys
# from pymongo import MongoClient

warnings.filterwarnings("ignore")

# Load the json file with ip addresses
import pika
with open("../common_things.json") as f:
    broker = json.load(f)

host_local = broker["host_local"]
host_global = broker["host_global"]
system = broker["system"]
print_result = broker["print_result"]
port = 5672

# at times it is may be required to print the result for verification or demonstration
# in such situations, the user can enter y to print the result
# print_result = input("print the result  y/n   ")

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
with open("data/Node_miner_1_pvt.pem", "r") as f:
    private_key = RSA.importKey(f.read())
with open("data/Node_miner_1_pub.pem", "r") as f:
    public_key = RSA.importKey(f.read())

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
    try:
        decipher = Cipher_PKCS1_v1_5.new(key)
        return decipher.decrypt(data, None).decode()
    except:
        return None


# Signature and verification
def sign(pvt, message):
    digest = SHA1.new()
    digest.update(message.encode())
    signer = pkcs1_15.new(pvt)
    signature = signer.sign(digest)
    return signature


def verify(pub, message, signature, topic, display_key):
    # print("verify")
    h = SHA1.new()
    h.update(message.encode())
    try:
        pkcs1_15.new(pub).verify(h, signature)
        # publishResult(str(dtm.datetime.now()),"verify_time")
        prepareForPublish1(hashing_details(message), topic, display_key)
        return True
    except (ValueError, TypeError):
        return False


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
def query_data_result(filename, pubKey, topic1, topic2, destinationIp):
    # global time_data_send, time_file_encryption
    f = open(filename)
    # print("encrypt File start ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
    # start=time.time()
    file = f.read()
    byteFile = bytes(file, "utf-8")
    symKey = Fernet.generate_key()  # generate symmetric key
    hex1 = symKey.hex()
    # print(symKey)
    f = Fernet(symKey)
    fileToSend = f.encrypt(byteFile)
    cipher_text = encrypt(pubKey, hex1)
    signature = sign(private_key, hex1)
    publishResult(cipher_text + b"signature" + signature, topic1, destinationIp)
    publishResult(fileToSend, topic2, destinationIp)
    # print("encrypt File end ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
    # time_data_send =time.time()
    # end=time.time()
    # time_file_encryption = end-start
    # print("time for file encryption is   ", time_file_encryption)
    if print_result == "y":
        print("Miner - sent data to query")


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


# topic01=  ["pharma_veri_multi_txn_hash_sym_key","pharma_veri_multi_txn_hash_file","NV_exit"]


# this fucntion deals with informations from the verifier node
# this is used to verify the information. The verifier sends the data and validator retrieve its proof from the blockchain
def get_vo(channel, method, properties, message):
    global sym_Key
    if method.routing_key== "verifier_to_miner_multi_txn_hash_sym_key_"+system:
        mess, signature = splitTheMessage(message)
        # print(mess)
        if verify_blockchain(Node_verifier_pub, mess, signature):
            # print(mess)
            sym_Key = bytes.fromhex(mess)
            # print(sym_Key)

    elif method.routing_key == "verifier_to_miner_multi_txn_hash_file_"+system:
        # df_logi_dec_data = decFile_verifier(logi_veri_sym_key,message)
        f = Fernet(sym_Key)
        mess = f.decrypt(message)
        mess = mess.decode()
        # time_data_from_pharma = time.time()
        # print("received data from Pharma at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])

        dataFromCADS = open("data/vo_tx_hash.csv", "w+")
        dataFromCADS.write(mess)
        dataFromCADS.close()
        df = pd.read_csv("data/vo_tx_hash.csv", header=None)
        if print_result == "y":
            print("received data for multiple_VO")
            print(df)
        # print(df)
        vo_blockchain = []
        start_time = time.time()
        for x in range(0, len(df)):
            if print_result == "y":
                print(df.iloc[x].item())
                # print(x)
            on_chain_data,tx_hash = verification_object(df.iloc[x].item(),print_result)
            # my_dict = {"on_chain_data":on_chain_data,"block_no_validator":block_no_validator,"block_hash_validator":block_hash_validator}
            my_dict = {"on_chain_data":on_chain_data,"Txn_hash":tx_hash}
            vo_blockchain.append(my_dict)
        
        end_time = time.time()
        publishResult(str(end_time-start_time),"blockchain_time_" + system, host_global)
        df=pd.DataFrame(vo_blockchain)
        df.to_csv("data/vo_blockchain_to_logi_veri.csv",mode="w+",index=False)
        query_data_result("data/vo_blockchain_to_logi_veri.csv",Node_verifier_pub,
                          "miner_to_verifier_sym_key_"+system,
                          "miner_to_verifier_enc_file_"+system,host_local)
        if(print_result =="y"):
            print(df)

        vo_blockchain.clear()
        df = pd.DataFrame()
        # clearFiles()

    elif method.routing_key == "NV_exit":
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

queue01=  ["verifier_to_miner_multi_txn_hash_sym_key_"+system,"verifier_to_miner_multi_txn_hash_file_"+system ,"NV_exit"]
subscribe1 = Thread(target=subscribe_thread_1,args=(queue01,host_local,port)) # Lister from the verifiers

subscribe1.start()
subscribe1.join()

# *****************************************************************************************************************************************************
# *********** MQTT Related End ***********
# *****************************************************************************************************************************************************
