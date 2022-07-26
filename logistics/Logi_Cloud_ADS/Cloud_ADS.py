from threading import *
import json
with open('../mqtt_ip.json') as f:
    ip=json.load(f)
# print(config['ip_address'])
host_local=ip["local"]
host_validator=ip["validator_1"]
host_veri_and_query= ip["host_veri_and_query_1"]
host_cloud_ads_1 = ip["cloud_ads_1"]
host_remote_query = ip["host_veri_and_query_2"]
# ip =[host_local,host_cloud_ads_1,host_validator,host_verifier]
PORT = 1883

print_result =input("print the result  yes/no   ")

# *****************************************************************************************************************************************************
                                            # *********** MongoDB Related Start ***********
# *****************************************************************************************************************************************************
from pymongo import MongoClient
# Mongodb connection
# client = MongoClient(HOST, 27017) # monog 
client = MongoClient('localhost', 27017)
DisplayDB = client["Logistics"]     #mongo Database
DisplayData = DisplayDB["Logistics_data"] # mongo table

def data_to_DB(message):
    mess,hashes,on_chain_data = splitTheMessage(message.payload)
    mess_temp=mess.split(",")
    hash_temp=hashes.split(",")
    mydict={'logi_id':mess_temp[0],'uni_pro_id':mess_temp[1],'date_rec':mess_temp[2],'date_deli':mess_temp[3], 'deli_location':mess_temp[4],'hash':mess_temp[5],
            'on_chain_data':on_chain_data,'Txn_hash':hash_temp[0],'block_no':hash_temp[1],'block_hash':hash_temp[2]}

    print(mess+","+on_chain_data+","+hashes)
    # Insert the data to DB
    DisplayData.insert_one(mydict)

# *****************************************************************************************************************************************************
                                                # *********** MongoDB Related End ***********
# *****************************************************************************************************************************************************

# *****************************************************************************************************************************************************
                                            # *********** Cryptography Related Start ***********
# *****************************************************************************************************************************************************
# #pycryptodome for cryptography
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
from Crypto.Hash import SHA1
from Crypto.Signature import pkcs1_15
import hashlib

# Load the keys
with open('data/Node_storage_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())
with open('data/logi_CADS_pub.pem', 'r') as f:
    public_key = RSA.importKey(f.read())
with open('data/Node_verifier_pub.pem', 'r') as f:
    Node_verifier_pub = RSA.importKey(f.read())
with open('data/Node_Query_pub.pem', 'r') as f:
    Node_query_pub = RSA.importKey(f.read())
with open('data/Node_verifier_pub.pem', 'r') as f:
    pub_remote_node_verifier = RSA.importKey(f.read())
with open('data/Node_Validator_pub.pem', 'r') as f:
    public_key_Node_Validator = RSA.importKey(f.read())

#Encryption adn Decryption
def encrypt(key,data):
    cipher = Cipher_PKCS1_v1_5.new(key)
    return cipher.encrypt(data.encode())
def decrypt(key,data):
    decipher = Cipher_PKCS1_v1_5.new(key)
    return decipher.decrypt(data, None).decode()

# Hash function
def hashing_details(mess):
    # print(mess)
    result = hashlib.sha256(mess.encode()) 
    hash=(result.hexdigest())
    return hash

# Signature 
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


# This function split the byte string of data and signature from data nodes.
def splitTheMessage(mess):
    mess1=mess.split(b'message')
    mess_1 =(decrypt(private_key,(mess1[0])))
    mess_2 =(decrypt(private_key,(mess1[1])))
    mess_3 =(decrypt(private_key,(mess1[2])))
    return mess_1,mess_2,mess_3 # first variable is message and second variable is the

def splitTheMessage1(mess):
    mess1=mess.split(b'signature')
    mess =(decrypt(private_key,(mess1[0])))
    return mess,mess1[1] # first variable is message and second variable is the signature

# *****************************************************************************************************************************************************
                                                # *********** Cryptography Related End ***********
# *****************************************************************************************************************************************************


# *****************************************************************************************************************************************************
                                            # *********** MQTT Related Start ***********
# *****************************************************************************************************************************************************
import paho.mqtt.subscribe as sub
import paho.mqtt.publish as pb

# function to publish
def publishResult(value,publish_topic,host):
    pb.single(publish_topic, value, 0, False, host, PORT)


topic01=["logi_validator_to_cloudADS","logi_CADS_exit"] # for the validator data
topic02= ["logi_NQ_to_CADS_GeneralData01","logi_NQ_to_CADS_Date_range_01","logi_NQ_to_CADS_Date_variable_01",
            "logi_verifier_to_storage_for_VO",
            "logi_verifier_to_storage_for_VO_to_pharma",
            "logi_NV_to_CADS_Data_for_pharma_veri","logi_CADS_exit"] # for query data
topic03 = ["pharma_query_to_logi_query_1","pharma_to_logi_done_1","logi_CADS_exit"]

# *****************************************************************************************************************************************************
                                            # *********** Receiving blockchain Related Data Start ***********
# *****************************************************************************************************************************************************
def on_message_print_1(client, userdata, message):
    # print(message)
    if(message.topic == "logi_validator_to_cloudADS"):
        data_to_DB(message)
    elif(message.topic=="logi_CADS_exit"):
        client.disconnect()
        print("exit from logi_CADS")
# *****************************************************************************************************************************************************
                                            # ***********  Receiving blockchain Related Data End ***********
# *****************************************************************************************************************************************************\


# *****************************************************************************************************************************************************
                                            # *********** Verification Object Related Start ***********
# *****************************************************************************************************************************************************
def on_message_print_2(client, userdata, message):
    if(message.topic =="logi_verifier_to_storage_for_VO"):
        received_message = decrypt(private_key,message.payload)
        print("received data to be verified   :", received_message)
        hash_value = hashing_details(received_message)
        if(print_result=="yes"):
            print(hash_value)
        mongo_query_prepare= {"hash": hash_value}

        # Pymongo cursor does not get stored. THis is to check the presentc of value in the DB
        # even assigned, it will point back to the original variable.
        if (len(list(DisplayData.find(mongo_query_prepare)))) ==0:
            cipher_text = encrypt(Node_verifier_pub,"This value or data not present / available ")
            signature = sign(private_key,"This value or data not present / available ")
            print("Value Not present in the DB")
            publishResult(cipher_text+b'signature'+signature,"logi_storage_to_verifier_No_VO",host_veri_and_query)
        mongo_query_execute=DisplayData.find(mongo_query_prepare)
        for x in mongo_query_execute:
            # print(x)
            if(print_result == "yes"):
                print("On-chain Data     :", x["on_chain_data"])
                print("Transaction hash  :", x["Txn_hash"])  # return the same result as that of the result variable
                print("block hash        :", x["block_hash"])
                print("block Number :",x["block_no"])
                print("\n")
            # sending_hash = x["Txn_hash"]+","+x["block_no"]+","+x["block_hash"]
            sending_hash = x["on_chain_data"]+","+ x["Txn_hash"]+","+x["block_no"]+","+x["block_hash"]
            cipher_text = encrypt(Node_verifier_pub,sending_hash)
            signature = sign(private_key,sending_hash)
            publishResult(cipher_text+b'signature'+signature,"logi_storage_to_verifier_VO",host_veri_and_query)
    
    # For the verification object for the pharma verifier
    elif(message.topic =="logi_verifier_to_storage_for_VO_to_pharma"):
        mess,signature = splitTheMessage1(message.payload)
        # print(mess)
        # received_message = decrypt(private_key,message.payload)
        if(verify(public_key,mess,signature)):
            print("received data to be verified   :", mess)
            hash_value = hashing_details(mess)
            if(print_result=="yes"):
                print(hash_value)
            mongo_query_prepare= {"hash": hash_value}

            # Pymongo cursor does not get stored. THis is to check the presentc of value in the DB
            # even assigned, it will point back to the original variable.
            if (len(list(DisplayData.find(mongo_query_prepare)))) ==0:
                cipher_text = encrypt(pub_remote_node_verifier,"This value or data not present / available ")
                signature = sign(private_key,"This value or data not present / available ")
                print("Value Not present in the DB")
                publishResult(cipher_text+b'signature'+signature,"logi_storage_to_verifier_No_VO",host_remote_query)
            mongo_query_execute=DisplayData.find(mongo_query_prepare)
            for x in mongo_query_execute:
                # print(x)
                if(print_result == "yes"):
                    print("On-chain Data     :", x["on_chain_data"])
                    print("Transaction hash  :", x["Txn_hash"])  # return the same result as that of the result variable
                    print("block hash        :", x["block_hash"])
                    print("block Number :",x["block_no"])
                    print("\n")
                # sending_hash = x["Txn_hash"]+","+x["block_no"]+","+x["block_hash"]
                sending_hash = x["on_chain_data"]+","+ x["Txn_hash"]+","+x["block_no"]+","+x["block_hash"]
                cipher_text = encrypt(pub_remote_node_verifier,sending_hash)
                signature = sign(private_key,sending_hash)
                publishResult(cipher_text+b'signature'+signature,"logi_CADS_to_pharma_verifier_VO",host_remote_query) # sending data to pharma

                # send txn_data to validator for verification
                cipher_text = encrypt(public_key_Node_Validator,x["Txn_hash"])
                signature = sign(private_key,x["Txn_hash"])
                publishResult(cipher_text+b'signature'+signature,"logi_verifier_to_validator_for_VO_to_pharma",host_validator)

# *****************************************************************************************************************************************************
                                            # *********** Verification Object Related End ***********
# *****************************************************************************************************************************************************

# *****************************************************************************************************************************************************
                                            # *********** Simple query Related Start ***********
# *****************************************************************************************************************************************************
    
    # Get some general data
    elif(message.topic=="logi_NQ_to_CADS_GeneralData01"):
        mess,signature = splitTheMessage1(message.payload)
        if(verify(Node_query_pub,mess,signature)):
            if(print_result == "yes"):
                print("Received Query request for ",mess)
            mongo_query_prepare_general={"logi_id":"logi0003885"} # kept this value as default
            for x in DisplayData.find(mongo_query_prepare_general):
                general_result = x["logi_id"]+","+x["uni_pro_id"]+","+x["date_rec"]+","+x["date_deli"]+","+x["deli_location"]+","+x["hash"]
                if(print_result == "yes"):
                    print(general_result)
                cipher_text = encrypt(Node_query_pub,general_result)
                signature = sign(private_key,general_result)
                publishResult(cipher_text+b'signature'+signature,"logi_CADS_to_NQ_GeneralData01",host_veri_and_query)
                
    # Get the range query of two datetime
    elif(message.topic=="logi_NQ_to_CADS_Date_range_01"):
        mess,signature = splitTheMessage1(message.payload)
        if(verify(Node_query_pub,mess,signature)):
            dates = mess.split(",")
            starting_date,ending_date = dates[0],dates[1]
            if(print_result == "yes"):
                print("Received Query request for data between ",starting_date, " and ", ending_date)
            mongo_query_range_date={"date_deli":{"$gt":starting_date,"$lte":ending_date}}
            for x in DisplayData.find(mongo_query_range_date):
                range_date = x["logi_id"]+","+x["uni_pro_id"]+","+x["date_rec"]+","+x["date_deli"]+","+x["deli_location"]+","+x["hash"]
                if(print_result == "yes"):
                    print(range_date)
                cipher_text = encrypt(Node_query_pub,range_date)
                signature = sign(private_key,range_date)
                publishResult(cipher_text+b'signature'+signature,"logi_CADS_to_NQ_Range_date01",host_veri_and_query)
    
    # Get datetime range quey of a particular variable
    elif(message.topic=="logi_NQ_to_CADS_Date_variable_01"):
        mess,signature = splitTheMessage1(message.payload)
        if(verify(Node_query_pub,mess,signature)):
            dates = mess.split(",")
            starting_date,ending_date,variable = dates[0],dates[1],dates[2]
            if(print_result == "yes"):
                print("Received Query request for data between ",starting_date, " and ", ending_date, " of logistics id  ",variable)
            mongo_query_range_date_variable={"logi_id":variable,"date_deli":{"$gt":starting_date,"$lte":ending_date}}
            for x in DisplayData.find(mongo_query_range_date_variable):
                range_variable = x["logi_id"]+","+x["uni_pro_id"]+","+x["date_rec"]+","+x["date_deli"]+","+x["deli_location"]+","+x["hash"]
                cipher_text = encrypt(Node_query_pub,range_variable)
                signature = sign(private_key,range_variable)
                publishResult(cipher_text+b'signature'+signature,"logi_CADS_to_NQ_Range_variable_01",host_veri_and_query)
                if(print_result == "yes"):
                    print(range_variable)
    
    # Get logistics details for verification for pharma
    elif(message.topic=="logi_NV_to_CADS_Data_for_pharma_veri"):
        mess,signature = splitTheMessage1(message.payload)
        # print("received")
        if(verify(Node_verifier_pub,mess,signature)):
            data = mess.split(",")
            data01,data02 = data[0],data[1]
            if(print_result == "yes"):
                print("Received Query request for data between ",data01, " and ", data02)
            mongo_query_range_date_variable={"logi_id":data02,"uni_pro_id":data01}
            for x in DisplayData.find(mongo_query_range_date_variable):
                range_variable = x["logi_id"]+","+x["uni_pro_id"]+","+x["date_rec"]+","+x["date_deli"]+","+x["deli_location"]
                cipher_text = encrypt(public_key,range_variable)
                signature = sign(private_key,range_variable)
                publishResult(cipher_text+b'signature'+signature,"logi_verifier_to_storage_for_VO_to_pharma",host_cloud_ads_1)
                if(print_result == "yes"):
                    print(range_variable)           
    elif(message.topic=="logi_CADS_exit"):
        client.disconnect()
        print("exit from logi_CADS")
# *****************************************************************************************************************************************************
                                            # *********** Simple query Related End ***********
# *****************************************************************************************************************************************************

# *****************************************************************************************************************************************************
                                            # *********** Remote query Related start ***********
# *****************************************************************************************************************************************************

def on_message_print_3(client, userdata, message):
    if(message.topic=="pharma_query_to_logi_query_1"):
        mess,signature = splitTheMessage1(message.payload)
        if verify(Node_query_pub,mess,signature):
            data_from_pharma = mess.split(",")
            # print(data_from_pharma)
            if(data_from_pharma[0]!="done"):
                pro_id,logi_id = data_from_pharma[0],data_from_pharma[1]
                if(print_result == "yes"):
                    print("Received Query request for ",pro_id, " and logistics id",logi_id)
                mongo_query_range_date={"uni_pro_id":pro_id,"logi_id":logi_id}
                for x in DisplayData.find(mongo_query_range_date):
                    logistic_data = x["logi_id"]+","+x["uni_pro_id"]+","+x["date_rec"]+","+x["date_deli"]+","+x["deli_location"]+","+x["hash"]
                    cipher_text = encrypt(Node_query_pub,logistic_data)
                    signature = sign(private_key,logistic_data)
                    if(print_result == "yes"):
                        print(logistic_data)
                    publishResult(cipher_text+b'signature'+signature,"logi_CADS_to_pharma_query_1",host_remote_query)
            elif(data_from_pharma[0]=="done"):
                cipher_text1 = encrypt(Node_query_pub,"done,,,,")
                signature1 = sign(private_key,"done,,,,")
                if(print_result == "yes"):
                    print("Completed the subscription from Pharma")
                publishResult(cipher_text1+b'signature'+signature1,"logi_CADS_to_pharma_query_1",host_remote_query)          
            #    hash_verify(mess)
                    # print(cipher_text+b'signature'+signature)
    # elif(message.topic =="pharma_to_logi_done_1"):
    #     publishResult("done","logi_CADS_to_pharma_query/done",host_remote_query)
    elif(message.topic=="logi_CADS_exit"):
        client.disconnect()
        print("exit from logi_CADS")
# *****************************************************************************************************************************************************
                                            # *********** remote query Related End ***********
# *****************************************************************************************************************************************************
def subscribe_thread_1(topic,host1,PORT):
    sub.callback(on_message_print_1, topic, hostname=host1, port=PORT)
def subscribe_thread_2(topic,host2,PORT):
    sub.callback(on_message_print_2, topic, hostname=host2, port=PORT)
def subscribe_thread_3(topic,host3,PORT):
    # print(host_remote_query)
    sub.callback(on_message_print_3, topic, hostname=host3, port=PORT)

subscribe1 = Thread(target=subscribe_thread_1,args=(topic01,host_validator,PORT,)) # Lister from the validator nodes
subscribe2 = Thread(target=subscribe_thread_2,args=(topic02,host_veri_and_query,PORT,)) # Lister from the query and verify
subscribe3 = Thread(target=subscribe_thread_3,args=(topic03,host_remote_query,PORT,)) # Listen from pharma query
subscribe1.start()
subscribe2.start()
subscribe3.start()
subscribe1.join()
subscribe2.join()
subscribe3.join()

# sub.callback(on_message_print, ["Validator_Display_01/encrypted","Validator_Display_02/encrypted","Validator_Display_02/encrypted",
#                                 "NQ_to_CADS_GeneralData01",
#                                 "NQ_to_CADS_Date_range_01",
#                                 "NQ_to_CADS_Date_variable_01",
#                                 "verifier_to_storage_for_VO"], hostname=HOST, port=PORT)

# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************

