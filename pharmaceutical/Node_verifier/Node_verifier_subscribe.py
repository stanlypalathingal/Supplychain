import json
from datetime import datetime
import sys
from threading import Thread
import time

# benchinmarking data
time_query_sent = time_from_CADS_1 = time_from_block_1= time_from_CADS_2= time_from_block_2 = time.time()
benchmarking = []
# df_benchmark = pd.DataFrame()

# verificaiton global objects 
on_chain_data_pharma_CADS = on_chain_data_pharma_blockcahin = block_hash_pharma_CADS = block_hash__pharma_blockcahin = on_chain_data_logi_CADS = on_chain_data_logi_blockchain = block_hash_Logi_CADS = block_hash_logi_blockchain = ""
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

# global txn_data,block_hash,block_no
def on_message_print_1(client, userdata, message):
    global time_from_CADS_1
    if(message.topic=="pharma_storage_to_verifier_VO"):
        time_from_CADS_1=time.time()
        print("Received VO_CADS_1 Pharmaceutical")
        # print(decrypt())
        mess,signature = splitTheMessage(message.payload)
        if(verify(public_key_Node_Display,mess,signature)):
            on_chain_data_pharma_CADS,txn_data_pharma_CADS,block_no_pharma_CADS,block_hash_pharma_CADS = mess.split(",")
            if(print_result=="y"):
                print("Data added in Chain   :",on_chain_data_pharma_CADS)
                print("Transaction hash  :",txn_data_pharma_CADS)
                print("block hash        :",block_hash_pharma_CADS)
                print("block Number :",block_no_pharma_CADS)
                print("\n")
            VO={"On_chain_data":on_chain_data_pharma_CADS,"Transaction_hash":txn_data_pharma_CADS,"block_hash":block_hash_pharma_CADS,"block_no":block_no_pharma_CADS}
            with open('data/VO_storage.json', 'w+') as fp:
                json.dump(VO, fp)
            cipher_text = encrypt(public_key_Node_Validator,txn_data_pharma_CADS)
            signature = sign(private_key,txn_data_pharma_CADS)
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
    global time_from_block_1, on_chain_data_pharma_blockcahin,block_hash__pharma_blockcahin,on_chain_data_pharma_CADS,block_hash_pharma_CADS
    if(message.topic =="pharma_validator_to_verifier_with_VO"):
        time_from_block_1 = time.time()
        print("Received VO_blockchain_1 Pharmaceutical")
        mess,signature = splitTheMessage(message.payload)
        # print(mess)
        with open('data/VO_storage.json') as f:
            VO_storage=json.load(f)
        on_chain_data_pharma_CADS =VO_storage["On_chain_data"]
        block_hash_pharma_CADS =VO_storage["block_hash"]
        block_no_pharma_CADS =VO_storage["block_no"]

        if(verify(public_key_Node_Validator,mess,signature)):
            on_chain_data_pharma_blockcahin,block_no__pharma_blockcahin,block_hash__pharma_blockcahin = mess.split(",")
            if(print_result=="y"):
                print("Data added in Chain   :",on_chain_data_pharma_blockcahin)
                print("block hash        :",block_hash__pharma_blockcahin)
                print("block Number :", block_no__pharma_blockcahin)
            # if on_chain_data_pharma_CADS==on_chain_data_pharma_blockcahin and block_hash_pharma_CADS == block_hash__pharma_blockcahin:
            #     print ("The details are correct in the pharmaceutical blockchain.\n")
        print("\n")
    elif(message.topic=="NVer_exit"):
        print("Exit the Query")
        client.disconnect() 
        sys.exit()

# For the verification data from the logistics
def on_message_print_3(client, userdata, message):  
    global time_from_CADS_2, time_from_block_2,time_query_sent
    if(message.topic=="logi_CADS_to_pharma_verifier_VO"):
        time_from_CADS_2 = time.time()
        print("Received VO_CADS_1 from Logistics")
        # print(decrypt())
        mess,signature = splitTheMessage(message.payload)
        if(verify(public_logi_CADS,mess,signature)):
            on_chain_data,txn_data,block_no,block_hash = mess.split(",")
            if(print_result=="y"):
                print("Data added in Chain   :",on_chain_data)
                print("Transaction hash  :",txn_data)
                print("block hash        :",block_hash)
                print("block Number :",block_no)
                print("\n")
            VO_s_logi={"On_chain_data":on_chain_data,"Transaction_hash":txn_data,"block_hash":block_hash,"block_no":block_no}
            with open('data/VO_storage_logistics.json', 'w+') as fp:
                json.dump(VO_s_logi, fp)
            
            cipher_text = encrypt(public_logi_validator,txn_data)
            signature = sign(private_key,txn_data)
            # print(df.columns.tolist())
            # print(signature)
            publishResult(cipher_text+b'signature'+signature,"pharma_verifier_to_logi_validator_for_VO",host_local)

    elif(message.topic =="logi_validator_to_verifier_with_VO_for_pharma"):
        print("Received VO_blockchain_2_from Logistics")
        time_from_block_2 = time.time()
        mess,signature = splitTheMessage(message.payload)
        # print(mess)
        with open('data/VO_storage_logistics.json') as f:
            VO_storage=json.load(f)
        on_chain_data_logi_CADS =VO_storage["On_chain_data"]
        block_hash_Logi_CADS =VO_storage["block_hash"]
        block_no_storage =VO_storage["block_no"]

        if(verify(public_logi_validator,mess,signature)):
            on_chain_data_logi_blockchain,block_no__logi_blockchain,block_hash_logi_blockchain = mess.split(",")
            if(print_result=="y"):
                print("Data added in Chain   :",on_chain_data_logi_blockchain)
                print("block hash        :",block_hash_logi_blockchain)
                print("block Number :", block_no__logi_blockchain)
            if on_chain_data_pharma_CADS==on_chain_data_pharma_blockcahin and block_hash_pharma_CADS == block_hash__pharma_blockcahin and on_chain_data_logi_CADS==on_chain_data_logi_blockchain and block_hash_Logi_CADS == block_hash_logi_blockchain:
                # print ("\n\nThe details are correct in both pharmaceutical and logistic blockchains.\nVerification complete")
                # print("time for VO from CADS_1                           :",round(time_from_CADS_1 - time_query_sent,2))
                # print("time for VO from blockchain_1 Pharmaceutical      :",round(time_from_block_1 - time_from_CADS_1,2))
                # print("time for VO from CADS_2                           :",round(time_from_CADS_2 - time_query_sent,2))
                # print("time for VO from blockchain_2 Logistics           :",round(time_from_block_2 - time_from_CADS_2,2))
                print("total time required                               :",round(time_from_block_2 - time_query_sent,2))
        print("\n")

    elif(message.topic =="pharma_storage_to_verifier_No_VO"):
        mess,signature = splitTheMessage(message.payload)
        if  verify(public_key_Node_Display,mess,signature) == True:
            print(mess)
        print("\n")
    elif(message.topic=="NVer_query_sent"):
        time_query_sent=float((message.payload).decode("utf-8"))
    elif(message.topic=="NVer_exit"):
        print("Exit the Query")
        client.disconnect()
        sys.exit()

# Subscribe the data
topic01 = ["pharma_storage_to_verifier_VO","pharma_storage_to_verifier_No_VO","NVer_exit"]
topic02 = ["pharma_validator_to_verifier_with_VO","NVer_exit"]
topic03 = ["logi_CADS_to_pharma_verifier_VO","logi_validator_to_verifier_with_VO_for_pharma","NVer_query_sent","NVer_exit"]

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
