import json
from datetime import datetime
import sys
from threading import Thread
# *****************************************************************************************************************************************************
                                            # *********** Cryptography Related Start ***********
# *****************************************************************************************************************************************************
#pycryptodome for cryptography
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
import hashlib
from Crypto.Hash import SHA1
from Crypto.Signature import pkcs1_15

# Load the Keys
with open('data/Node_verifier_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())
with open('data/Node_verifier_pub.pem', 'r') as f:
    public_key = RSA.importKey(f.read())
with open('data/Node_Validator_pub.pem', 'r') as f:
    public_key_Node_Validator = RSA.importKey(f.read())
with open('data/Node_Display_pub.pem', 'r') as f:
    public_key_Node_Display = RSA.importKey(f.read())
with open('data/Node_Display_pub.pem', 'r') as f:
    public_logi_CADS = RSA.importKey(f.read())
with open('data/Node_Validator_pub.pem', 'r') as f:
    public_logi_validator = RSA.importKey(f.read())
#Encryption adn Decryption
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


def splitTheMessage(mess):
    mess1=mess.split(b'signature')
    # print(mess1)
    # print(mess1[0])
    mess =(decrypt(private_key,(mess1[0])))
    # print(mess)
    return mess,mess1[1] # first variable is message and second variable is the

# *****************************************************************************************************************************************************
                                                # *********** Cryptography Related End ***********
# *****************************************************************************************************************************************************


# *****************************************************************************************************************************************************
                                            # *********** MQTT Related Start ***********
# *****************************************************************************************************************************************************
# import paho.mqtt.client as mqtt
import paho.mqtt.publish as pb
import paho.mqtt.subscribe as sub
# Load the json file with walle addresses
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

print_result = sys.argv[1]
# function to publish
def publishResult(value,publish_topic,host):
    pb.single(publish_topic, value, 0, False, host, PORT)

#publish and Subscribe
# def prepareForPublish1(detail,topic,key,host):
#     cipher_text = encrypt(key,detail)
#     # print(detail)
#     # print(topic)
#     publishResult(cipher_text,topic,host)

# global txn_data,block_hash,block_no
def on_message_print_1(client, userdata, message):
    if(message.topic=="pharma_storage_to_verifier_VO"):
        print("Received VO_s")
        # print(decrypt())
        mess,signature = splitTheMessage(message.payload)
        if(verify(public_key_Node_Display,mess,signature)):
            on_chain_data,txn_data,block_no,block_hash = mess.split(",")
            if(print_result=="yes"):
                print("Data added in Chain   :",on_chain_data)
                print("Transaction hash  :",txn_data)
                print("block hash        :",block_hash)
                print("block Number :",block_no)
                print("\n")
            VO={"On_chain_data":on_chain_data,"Transaction_hash":txn_data,"block_hash":block_hash,"block_no":block_no}
            with open('VO_storage.json', 'w+') as fp:
                json.dump(VO, fp)
            cipher_text = encrypt(public_key_Node_Validator,txn_data)
            signature = sign(private_key,txn_data)
            # print(df.columns.tolist())
            # print(signature)
            publishResult(cipher_text+b'signature'+signature,"pharma_verifier_to_validator_for_VO",host_validator)
    elif(message.topic =="pharma_storage_to_verifier_No_VO"):
        mess,signature = splitTheMessage(message.payload)
        if  verify(public_key_Node_Display,mess,signature) == True:
            print(mess)
        print("\n")
    elif(message.topic=="NVer_exit"):
        print("Exit the Query")
        client.disconnect()
        sys.exit()

def on_message_print_2(client, userdata, message):     
    if(message.topic =="pharma_validator_to_verifier_with_VO"):
        print("Received VO_b")
        mess,signature = splitTheMessage(message.payload)
        # print(mess)
        with open('VO_storage.json') as f:
            VO_storage=json.load(f)
        on_chain_data_storage =VO_storage["On_chain_data"]
        block_hash_storage =VO_storage["block_hash"]
        block_no_storage =VO_storage["block_no"]

        if(verify(public_key_Node_Validator,mess,signature)):
            on_chain_data,block_no_validator,block_hash_validator = mess.split(",")
            if(print_result=="yes"):
                print("Data added in Chain   :",on_chain_data)
                print("block hash        :",block_hash_validator)
                print("block Number :", block_no_validator)
            if on_chain_data_storage==on_chain_data and block_hash_storage == block_hash_validator:
                print ("The details are correct in the blockchain.\nVerification complete")
        print("\n")
    elif(message.topic=="NVer_exit"):
        print("Exit the Query")
        client.disconnect() 
        sys.exit()

# For the verification data from the logistics
def on_message_print_3(client, userdata, message):     
    if(message.topic=="logi_CADS_to_pharma_verifier_VO"):
        print("Received VO_s from Logistics")
        # print(decrypt())
        mess,signature = splitTheMessage(message.payload)
        if(verify(public_logi_CADS,mess,signature)):
            on_chain_data,txn_data,block_no,block_hash = mess.split(",")
            if(print_result=="yes"):
                print("Data added in Chain   :",on_chain_data)
                print("Transaction hash  :",txn_data)
                print("block hash        :",block_hash)
                print("block Number :",block_no)
                print("\n")
            VO_s_logi={"On_chain_data":on_chain_data,"Transaction_hash":txn_data,"block_hash":block_hash,"block_no":block_no}
            with open('VO_storage_logistics.json', 'w+') as fp:
                json.dump(VO_s_logi, fp)
            
         # cipher_text = encrypt(public_logi_validator,txn_data)
            # signature = sign(private_key,txn_data)

            # print(df.columns.tolist())
            # print(signature)
            # publishResult(cipher_text+b'signature'+signature,"pharma_verifier_to__logi_validator_for_VO",host_local)
    
    elif(message.topic =="logi_validator_to_verifier_with_VO_for_pharma"):
        print("Received VO_b_from the logistics")
        print("Send data to be verified at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
        mess,signature = splitTheMessage(message.payload)
        # print(mess)
        with open('VO_storage_logistics.json') as f:
            VO_storage=json.load(f)
        on_chain_data_storage =VO_storage["On_chain_data"]
        block_hash_storage =VO_storage["block_hash"]
        block_no_storage =VO_storage["block_no"]

        if(verify(public_logi_validator,mess,signature)):
            on_chain_data,block_no_validator,block_hash_validator = mess.split(",")
            if(print_result=="yes"):
                print("Data added in Chain   :",on_chain_data)
                print("block hash        :",block_hash_validator)
                print("block Number :", block_no_validator)
            if on_chain_data_storage==on_chain_data and block_hash_storage == block_hash_validator:
                print ("The details are correct in the blockchain.\nVerification complete")
        print("\n")

    elif(message.topic =="pharma_storage_to_verifier_No_VO"):
        mess,signature = splitTheMessage(message.payload)
        if  verify(public_key_Node_Display,mess,signature) == True:
            print(mess)
        print("\n")
    elif(message.topic=="NVer_exit"):
        print("Exit the Query")
        client.disconnect()
        sys.exit()

# Subscribe the data
topic01 = ["pharma_storage_to_verifier_VO","pharma_storage_to_verifier_No_VO","NVer_exit"]
topic02 = ["pharma_validator_to_verifier_with_VO","NVer_exit"]
topic03 = ["logi_CADS_to_pharma_verifier_VO","logi_validator_to_verifier_with_VO_for_pharma","NVer_exit"]

def subscribe_thread_1(topic,host1,PORT):
    sub.callback(on_message_print_1, topic, hostname=host1, port=PORT)
def subscribe_thread_2(topic,host2,PORT):
    sub.callback(on_message_print_2, topic, hostname=host2, port=PORT)
def subscribe_thread_3(topic,host3,PORT):
    sub.callback(on_message_print_3, topic, hostname=host3, port=PORT)

subscribe1 = Thread(target=subscribe_thread_1,args=(topic01,host_cloud_ads_1,PORT,)) # Listen from the Cloud ADS
subscribe2 = Thread(target=subscribe_thread_2,args=(topic02,host_validator,PORT,)) # Listen from the Full nodes (Validator)
subscribe3 = Thread(target=subscribe_thread_3,args=(topic03,host_local,PORT,)) # Listen for the logistic_verification (Validator)

subscribe1.start()
subscribe2.start()
subscribe3.start()

subscribe1.join()
subscribe2.join()
subscribe3.join()
# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************
