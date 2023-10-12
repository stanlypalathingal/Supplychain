# this is used to send the data to the validator node
# this node is considered as the data owner who send data to validators to be stored in the blockchain
from ctypes import pointer
import pandas as pd
import time
import json
from csv import reader

import pika
import os
import sys

if os.path.exists('done'):
    sys.exit(0)

with open("../common_things.json") as f:
    broker = json.load(f)
host_local = broker["host_local"]
system = broker["system"]
print_result = broker["print_result"]

# read the csv file of the dataset.
# this will be used only to send informtion to the blocckahin.
# if information is already in the blockchain, then this is not not used in the process
# df = pd.read_csv("../pharmaceutical.csv", delimiter=",", header=0)
filepath = "../pharmaceutical.csv"
# *****************************************************************************************************************************************************
# *********** Cryptography Related Start ***********
# *****************************************************************************************************************************************************
# pycryptodome for cryptography
# all the processes used asymmetric cryptography
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
from Crypto.Hash import SHA1
from Crypto.Signature import pkcs1_15

# Load the Keys for the Node01 which is the data owner
with open("data/Node_01_pvt.pem", "r") as f:
    private_key = RSA.importKey(f.read())

# this is used to communicate with the validator node
# used only when the data is sent to the blockchain
with open("data/Node_Validator_pub.pem", "r") as f:
    Node_validator_pub = RSA.importKey(f.read())

# Load the Keys for the query node.
# this is ued to communciate with the query node
# with open("data/Node_Query_pub.pem", "r") as f:
#     Node_query_pub = RSA.importKey(f.read())


# encrypt and decrypt functions
def encrypt(key, data):
    cipher = Cipher_PKCS1_v1_5.new(key)
    return cipher.encrypt(data.encode())


def decrypt(key, data):
    decipher = Cipher_PKCS1_v1_5.new(key)
    return decipher.decrypt(data, None).decode()


def sign(pvt, message):
    digest = SHA1.new()
    digest.update(message.encode())
    signer = pkcs1_15.new(pvt)
    signature = signer.sign(digest)
    return signature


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


# there infomration require some preparetion before sending
# the data is encrypted and signed before sending
# it has few inputs
# fileName: the file which has the data
#   1. key: the key used to encrypt the data
#   2. topic: the topic to which the data is sent
#   3. delay: the delay between sending each data
#   4. drop: to avoid sending the column name when sending the data if 0 drop first coulmn
#   5. HOST: the ip address of the validator
def prepareForPublish1(fileName, key, topic, delay, drop, host):
    i = drop
    
    with open(fileName, "r") as lines:
        row_reader = reader(lines)
        # next(row_reader)
        for row in row_reader:
            # print(row)
            line = ",".join(row)
            if print_result == "y":
                print(line)
            cipher_text_1 = encrypt(key, line)
            signature = sign(private_key, line)

            # THis is doen so that the column row won't come here
            if i != 0:
                publishResult(cipher_text_1 + b"signature" + signature, topic, host)
                time.sleep(delay)
            i = 1


# def prepareForPublishMessage(data,topic):
#     cipher_text_1 = encrypt(Node_query_pub,data)
#     publishResult(cipher_text_1,topic,host_local)
#     print(topic)

# *****************************************************************************************************************************************************
# *********** RabbitMQ Related End ***********
# *****************************************************************************************************************************************************

# ask whether to send the data to the blockchain.
# if yes, then the data is sent to the blockchain
# if no, then the data is not sent to the blockchain and do nothing

# starting_point = 0

# df = df[int(starting_point):]
# df.to_csv("data/temp_harmaceutical.csv",mode = "w+",index=False)
# prepareForPublish1("data/temp_harmaceutical.csv",Node_validator_pub,"node01_to_validator_"+system,0.25,0,host_local) # the parameters are file,key,topic,delay, to avoid column name to be send, and ip
prepareForPublish1(filepath,Node_validator_pub,"node01_to_validator_"+system,0.10,0,host_local) # the parameters are file,key,topic,delay, to avoid column name to be send, and ip



# send_data = input("From Node 01 - Send data to blockchain - y/n ")
# if send_data == "y":
#     # this is for sending the data to the blockchain from a particular point or particular index
#     # this is used to send the data to the blockchain in batches like sending 1000 at first and then start from 1001
#     # starting_point = input("starting point  ")
#     starting_point = 0

#     df = df[int(starting_point):]
#     df.to_csv("data/temp_harmaceutical.csv",mode = "w+",index=False)
#     prepareForPublish1("data/temp_harmaceutical.csv",Node_validator_pub,"node01_to_validator_"+system,0.25,0,host_local) # the parameters are file,key,topic,delay, to avoid column name to be send, and ip

with open('done', 'w+') as f:
    pass