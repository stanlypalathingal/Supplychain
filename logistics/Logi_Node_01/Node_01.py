# import requests as r
import pandas as pd
import time
import json
from csv import reader
import paho.mqtt.publish as pb

# HOST = sys.argv[1]  # for accepting the ip dynamically
# Load the json file with walle addresses
with open('../mqtt_ip.json') as f:
    ip=json.load(f)
# print(config['ip_address'])

host_local=ip["local"]
PORT = 1883

print_result =input("print the result  y/n   ")

df = pd.read_csv("data/logistics.csv",delimiter=",", header=0)
# df['pro_mfg_date'] = pd.to_datetime(df['pro_mfg_date'])
# df['pro_exp_date'] = pd.to_datetime(df['pro_exp_date'])
# df = pd.read_csv("data/test1.csv",delimiter=",", header=0)
# print(df.columns)
# a=list(input("Enter the date fileds, Use comma if there more than 1  ").split(','))
# for x in range(0,len(a)):
#     df[a[0]] = pd.to_datetime(df[a[0]],infer_datetime_format=True)


# *****************************************************************************************************************************************************
                                            # *********** Cryptography Related Start ***********
# *****************************************************************************************************************************************************
#pycryptodome for cryptography
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
from Crypto.Hash import SHA1
from Crypto.Signature import pkcs1_15
# from Crypto.Cipher import PKCS1_OAEP
# Load the Keys
with open('data/Node_01_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())

with open('data/Node_Query_pub.pem', 'r') as f:
    Node_query_pub = RSA.importKey(f.read())

with open('data/Node_Validator_pub.pem', 'r') as f:
    Node_validator_pub = RSA.importKey(f.read())

def encrypt(key,data):
    cipher = Cipher_PKCS1_v1_5.new(key)
    return cipher.encrypt(data.encode())

def decrypt(key,data):
    decipher = Cipher_PKCS1_v1_5.new(key)
    return decipher.decrypt(data, None).decode()

def sign(pvt,message):
    digest = SHA1.new()
    digest.update(message.encode())
    signer = pkcs1_15.new(pvt)
    signature = signer.sign(digest)
    return signature

# *****************************************************************************************************************************************************
                                                # *********** Cryptography Related End ***********
# *****************************************************************************************************************************************************

# *****************************************************************************************************************************************************
                                            # *********** MQTT Related Start ***********
# *****************************************************************************************************************************************************
# function to publish
def publishResult(value,publish_topic,HOST):
    # print(value)
    pb.single(publish_topic, value, 0, False, HOST, PORT)

def prepareForPublish1(fileName,key,topic,delay,drop,HOST):
    i=drop  # purpose of drop is to avoid sending the column name when sending the data if 0 drop first coulmn
    with open(fileName,'r') as lines:
        row_reader = reader(lines)
        for row in row_reader:
            line = ','.join(row)
            if print_result == "y":
                print(line)
            cipher_text_1 = encrypt(key,line)
            signature = sign(private_key,line)
            
            # THis is doen so that the column row won't come here
            if(i!=0):
                publishResult(cipher_text_1+b'signature'+signature,topic,HOST)
                time.sleep(delay)
            i=1

def prepareForPublishMessage(data,topic):
    cipher_text_1 = encrypt(Node_query_pub,data)
    publishResult(cipher_text_1,topic,host_local)
    print(topic)


# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************

send_data = input("Send data to blockchain - y/n ")
if(send_data == "y"):
    # prepareForPublish1("data/iotd.csv",Node_validator_pub,"IoTD01/encrypted")
    prepareForPublish1("data/logistics.csv",Node_validator_pub,"logi_dataNode_to_validator",0.5,0,host_local)  # the parameters are file,keytopic,delay,toavoid colum name and ip