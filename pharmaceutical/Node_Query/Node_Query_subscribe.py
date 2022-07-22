from inspect import signature
import paho.mqtt.publish as pb
import paho.mqtt.subscribe as sub
from threading import Thread
import json
with open('../mqtt_ip.json') as f:
    ip=json.load(f)
# print(config['ip_address'])
host_local=ip["local"]
host_validator=ip["validator_1"]
host_verifier = ip["host_veri_and_query_1"]
host_cloud_ads_1 = ip["cloud_ads_1"]
# ip =[host_local,host_cloud_ads_1,host_validator,host_verifier]
PORT = 1883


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
    mess=mess.split(",")
    result=mess[0]+","+mess[1]+","+mess[2]+","+mess[3]+","+mess[4]+","+mess[5]+","+mess[6]+","+mess[7]+","+mess[8]
    if(hashing_details(result) == mess[9]):     # mess[6] is the hash value from cloud_cds
        print(result)
        data_logistics = mess[0]+","+mess[7]
        cipher_text = encrypt(Cloud_ADS_pub,data_logistics)
        signature = sign(private_key,data_logistics)
        publishResult(cipher_text+b'signature'+signature,"pharma_query_to_logi_query_1",host_local)
        with open("query_result.txt",'w') as f:
            f.write(result)
    elif(hashing_details(result) != mess[9]):
        print("Hash not verified of ",result)

def hash_verify_logi(mess):
    mess=mess.split(",")
    result=mess[0]+","+mess[1]+","+mess[2]+","+mess[3]+","+mess[4]
    # print(mess[0]+","+mess[1]+","+mess[2]+","+mess[3]+","+mess[4])
    # print(mess[5])
    # print(hashing_details(result))
    if(hashing_details(result) == mess[5]):     # mess[6] is the hash value from cloud_cds
        print(result)
    elif(hashing_details(result) != mess[5]):
        print("Hash not verified of ",result)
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

def on_message_print_1(client, userdata, message):
    if(message.topic=="CADS_to_NQ_GeneralData01"):
        mess,signature = splitTheMessage(message.payload)
        if verify(Cloud_ADS_pub,mess,signature):
           hash_verify(mess)
    elif(message.topic=="CADS_to_NQ_Range_date01"):
        mess,signature = splitTheMessage(message.payload)
        if verify(Cloud_ADS_pub,mess,signature):
           hash_verify(mess)
    elif(message.topic=="CADS_to_NQ_Range_variable_01"):
        mess,signature = splitTheMessage(message.payload)
        if verify(Cloud_ADS_pub,mess,signature):
           hash_verify(mess)
    # elif(message.topic=="exit"):
    #     client.disconnect()

# for the data from the logistic data
def on_message_print_2(client, userdata, message):
    # print("123")
    if(message.topic=="logi_CADS_to_pharma_query_1"):
        mess,signature = splitTheMessage(message.payload)
        if verify(Cloud_ADS_pub,mess,signature):
           hash_verify_logi(mess)

topic01 = [ "CADS_to_NQ_GeneralData01","CADS_to_NQ_Range_date01","CADS_to_NQ_Range_variable_01"]
topic02 = ["logi_CADS_to_pharma_query_1"]
def subscribe_thread_1(topic,host1,PORT):
    sub.callback(on_message_print_1, topic, hostname=host1, port=PORT)

def subscribe_thread_2(topic,host2,PORT):
    # print(host2)
    sub.callback(on_message_print_2, topic, hostname=host2, port=PORT)

subscribe1 = Thread(target=subscribe_thread_1,args=(topic01,host_cloud_ads_1,PORT,)) # Listen from the Cloud ADS
subscribe2 = Thread(target=subscribe_thread_2,args=(topic02,host_local,PORT,)) # Listen from the logi_CADS

subscribe1.start()
# subscribe2.start()
subscribe1.join()

# subscribe2.join()
# Subscribe the data


# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************