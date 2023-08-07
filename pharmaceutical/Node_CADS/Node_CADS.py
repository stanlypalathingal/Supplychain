# contains the code for the Node_CADS
# it acts as the cloud storage for the data -Cloud Authenticated Data Structure (ADS)
# It is assumed that only validator has permission to write the data to it.
# when the validator get transaction details back from the blockchain, it will send the data to the cloud storage and its local storage
from threading import *
import pandas as pd
import time
import json
with open('../mqtt_ip.json') as f:
    ip=json.load(f)
# print(config['ip_address'])
host_local=ip["local"]
host_validator=ip["validator_1"]
host_veri_and_query= ip["host_veri_and_query_1"]
host_cloud_ads_1 = ip["cloud_ads_1"]
# ip =[host_local,host_cloud_ads_1,host_validator,host_verifier]
PORT = 1883

print_result =input("CADS - print the result  y/n   ")

# *****************************************************************************************************************************************************
                                            # *********** MongoDB Related Start ***********
# *****************************************************************************************************************************************************
from pymongo import MongoClient
# Mongodb connection
# client = MongoClient(HOST, 27017) # monog 
client = MongoClient('localhost', 27017)
DisplayDB = client["Pharmaceutical"]     #mongo Database
DisplayData = DisplayDB["Pharmaceutical_data"] # mongo table

# the DB is preconfigured with cloumns.
def data_to_DB(message):
    mess,hashes,on_chain_data = splitTheMessage(message.payload)
    mess_temp=mess.split(",")
    hash_temp=hashes.split(",")
    mydict={'uni_pro_id':mess_temp[0],'pro_name':mess_temp[1],'pro_mfg_date':mess_temp[2],'pro_exp_date':mess_temp[3], 'plant':mess_temp[4],'prod_country':mess_temp[5],'weight':mess_temp[6],'logi_id':mess_temp[7],'deli_location':mess_temp[8],'hash':mess_temp[9],
            'on_chain_data':on_chain_data,'Txn_hash':hash_temp[0],'block_no':hash_temp[1],'block_hash':hash_temp[2]}
    if(print_result=="y"):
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
from cryptography.fernet import Fernet
sym_Key=""
verification = ""

# Load the keys private keys of CADS
with open('data/Node_storage_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())

# load the public key of the verifiers
with open('data/Node_verifier_pub.pem', 'r') as f:
    Node_verifier_pub = RSA.importKey(f.read())

# load the public key of the Node_query
with open('data/Node_Query_pub.pem', 'r') as f:
    Node_query_pub = RSA.importKey(f.read())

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


# This function split the byte string of data and signature from data nodes.
# the data is sent as string, but contains 3 parts seperated by "message"
def splitTheMessage(mess):
    mess1=mess.split(b'message')
    mess_1 =(decrypt(private_key,(mess1[0])))
    mess_2 =(decrypt(private_key,(mess1[1])))
    mess_3 =(decrypt(private_key,(mess1[2])))
    return mess_1,mess_2,mess_3 # first variable is message and second variable is the

# data is sent as string, but contains 2 parts seperated by "signature"
def splitTheMessage1(mess):
    # print(mess)
    mess1=mess.split(b'signature')
    mess =(decrypt(private_key,(mess1[0])))
    return mess,mess1[1] # first variable is message and second variable is the signature

# *****************************************************************************************************************************************************
                                                # *********** Cryptography Related End ***********
# *****************************************************************************************************************************************************

# the fucntion clear the content of the file -take file name as input
def clearFiles(file):
	f = open(file, "w")
	f.truncate()
	f.close()

#  the fucntion query the data from the database
#  it has a few input parameters
#  1. filename - the file where the data is stored
#  2. key - the key to decrypt the data
#  3. topic1 - the topic to publish the symmetric key
#  4. topic2 - the topic to publish the encrypted data
#  5. destinationIp - the ip address of the destination
def query_data_result(filename,key,topic1,topic2,destinationIp):
    f=open(filename)
    file=f.read()
    byteFile= bytes(file,"utf-8")
    symKey=Fernet.generate_key() # generate symmetric key
    # print("symKey  ",symKey)
    hex1=symKey.hex()
    # print(symKey)
    f=Fernet(symKey)
    fileToSend = f.encrypt(byteFile)
    cipher_text = encrypt(key,hex1)
    signature = sign(private_key,hex1)
    publishResult(cipher_text+b'signature'+signature,topic1,destinationIp)
    # time.sleep(1)
    publishResult(fileToSend,topic2,destinationIp)
    # print(fileToSend)
    # print("sent data to query")
    # Node_query_pub,"CADS_to_NQ_symKey","CADS_to_NQ_encFile",host_veri_and_query

# the  function prepare the data to be sent to the query node
# it has one input parameter - the query file
def prepareData(query_file,verification):
    df=pd.DataFrame(query_file)
    # print(verification.decode())
    if(print_result=="y"):
        print("total number of records are ", len(df))
    if(len(df)>0):
        if(print_result=="y"):
            print(df)
        if verification.decode()=="n":
            df.drop(["on_chain_data","Txn_hash","block_hash","block_no","_id"],axis=1,inplace=True)
            df.to_csv("data/CADS_temp_data_to_NQ.csv",mode="a+",index=False)
            # print(df)
            query_data_result("data/CADS_temp_data_to_NQ.csv",Node_verifier_pub,"CADS_to_verifier_symKey","CADS_to_verifier_encFile",host_veri_and_query)
            clearFiles("data/CADS_temp_data_to_NQ.csv")
        elif verification.decode() =="y":
            df.drop(["block_hash","block_no","_id"],axis=1,inplace=True)
            df.to_csv("data/CADS_temp_data_to_NQ.csv",mode="a+",index=False)
            # print(df)
            query_data_result("data/CADS_temp_data_to_NQ.csv",Node_verifier_pub,"CADS_to_verifier__vo_symKey","CADS_to_verifier_vo_encFile",host_veri_and_query)
            clearFiles("data/CADS_temp_data_to_NQ.csv")
    
# *****************************************************************************************************************************************************
                                            # *********** MQTT Related Start ***********
# *****************************************************************************************************************************************************
import paho.mqtt.subscribe as sub
import paho.mqtt.publish as pb

# function to publish
def publishResult(value,publish_topic,host):
    pb.single(publish_topic, value, 0, False, host, PORT)


topic01=["pharma_Validator_NodeCADS/encrypted","CADS_exit"] # for the validator data
topic02= [
            # "pharma_NQ_to_CADS_GeneralData01","pharma_NQ_to_CADS_Date_range_01","pharma_NQ_to_CADS_Date_variable_01",
            # "pharma_verifier_to_storage_for_VO",
            # "pharma_NQ_to_CADS_benchmark_1",
            # "pharma_multi_veri_to_cads_symKey","pharma_multi_veri_to_cads_file", 
            "verifier_1_to_CADS_1","verifier_1_to_CADS_1_benchmarking",
            "CADS_exit"] # for query data

# *****************************************************************************************************************************************************
                                            # *********** Receiving blockchain Related Data Start ***********
# *****************************************************************************************************************************************************
def on_message_print_1(client, userdata, message):
    # print(message)
    if(message.topic == "pharma_Validator_NodeCADS/encrypted"): 
        data_to_DB(message)
    elif(message.topic=="CADS_exit"):
        if(print_result == "y"):
            print("Exit the Cloud ADS")
        client.disconnect()
# *****************************************************************************************************************************************************
                                            # ***********  Receiving blockchain Related Data End ***********
# *****************************************************************************************************************************************************\


# *****************************************************************************************************************************************************
                                            # *********** Verification Object Related Start ***********
# *****************************************************************************************************************************************************
# this deals with the data from node verifier
# there can be two situations
# 1. the data is a single record
# 2. the data is multiple records
#  in case of a single record it is a stream of data
#  in case of multiple records it is an encrypted file for which the file and the key is sent seperately
def on_message_print_2(client, userdata, message):
    global sym_Key, verification

    #  if the data is a single record
    # if(message.topic =="pharma_verifier_to_storage_for_VO"):
    #     # print("123")
    #     mess,signature = splitTheMessage1(message.payload)
    #     # print(mess)
    #     # print(signature)
    #     if(verify(Node_verifier_pub,mess,signature)):
    #         # received_message = decrypt(private_key,message.payload)
    #         if(print_result == "y"):
    #             print("received data to be verified   :", mess)
    #         hash_value = hashing_details(mess)
    #         if(print_result=="y"):
    #             print(hash_value)
    #         mongo_query_prepare= {"hash": hash_value}

    #         # Pymongo cursor does not get stored. THis is to check the presentc of value in the DB
    #         # even assigned, it will point back to the original variable.
    #         if (len(list(DisplayData.find(mongo_query_prepare)))) ==0:
    #             cipher_text = encrypt(Node_verifier_pub,"This value or data not present / available ")
    #             signature = sign(private_key,"This value or data not present / available ")
    #             print("Value Not present in the DB")
    #             publishResult(cipher_text+b'signature'+signature,"pharma_storage_to_verifier_No_VO",host_veri_and_query)
    #         mongo_query_execute=DisplayData.find(mongo_query_prepare)
    #         for x in mongo_query_execute:
    #             # print(x)
    #             if(print_result == "y"):
    #                 print("On-chain Data     :", x["on_chain_data"])
    #                 print("Transaction hash  :", x["Txn_hash"])  # return the same result as that of the result variable
    #                 print("block hash        :", x["block_hash"])
    #                 print("block Number :",x["block_no"])
    #                 print("\n")
    #             # sending_hash = x["Txn_hash"]+","+x["block_no"]+","+x["block_hash"]
    #             sending_hash = x["on_chain_data"]+","+ x["Txn_hash"]+","+x["block_no"]+","+x["block_hash"]
    #             cipher_text = encrypt(Node_verifier_pub,sending_hash)
    #             signature = sign(private_key,sending_hash)
    #             publishResult(cipher_text+b'signature'+signature,"pharma_storage_to_verifier_VO",host_veri_and_query)

    # # if the data is a file it receives the key here
    # elif(message.topic =="pharma_multi_veri_to_cads_symKey"):
    #     mess,signature = splitTheMessage1(message.payload)
    #     # print(mess)
    #     if(verify(Node_verifier_pub,mess,signature)):
    #         # print(mess)
    #         sym_Key= bytes.fromhex(mess)
    #         # if(print_result =="y"):
    #         #     print("received data to be verified   :", logi_veri_sym_key)

    # # if the data is a file it receives the file here
    # elif(message.topic =="pharma_multi_veri_to_cads_file"):
    #     # df_logi_dec_data = decFile_verifier(logi_veri_sym_key,message.payload)
    #     f=Fernet(sym_Key)
    #     mess= (f.decrypt(message.payload))
    #     mess=mess.decode()
    #     # time_data_from_pharma = time.time()
    #     # print("received data from Pharma at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
            
    #     dataFromCADS=open("data/logi_multi_veri_data.csv","w+")
    #     dataFromCADS.write(mess)
    #     dataFromCADS.close()
    #     with open("data/logi_multi_veri_data.csv") as file:
    #         records = [x.strip("\n") for x in file.readlines()]
    #     hashed = [hashing_details(x) for x in records]
    #     mongo_query_prepare={ 'hash' : { '$in' : hashed}}
    #     query_file= DisplayData.find(mongo_query_prepare)
    #     logi_query_result =pd.DataFrame(query_file)
    #     logi_query_result.drop(["_id","uni_pro_id","pro_name","pro_mfg_date","pro_exp_date","plant","prod_country","weight","logi_id","deli_location","hash"],axis=1,inplace=True)
    #     logi_query_result.to_csv("data/vo_cads_pharma.csv",mode="w+",index=False)
    #     if(print_result =="y"):
    #         print(logi_query_result)
        
    #     query_data_result("data/vo_cads_pharma.csv",Node_verifier_pub,"pharma_cads_multi_veri_sym_key","pharma_cads_multi_veri_file",host_cloud_ads_1)


# *****************************************************************************************************************************************************
                                            # *********** Verification Object Related End ***********
# *****************************************************************************************************************************************************

# *****************************************************************************************************************************************************
                                            # *********** Simple query Related Start ***********
# *****************************************************************************************************************************************************
    
    # Get some general data - can manage any query
    # the input is the query itself
    if(message.topic=="verifier_1_to_CADS_1"):
        mess1, verification_status = (message.payload).split(b'verification')
        mess,signature = splitTheMessage1(mess1)
        if(verify(Node_verifier_pub,mess,signature)):
            if(print_result == "y"):
                print("Received Query request for ",mess)
            mess = json.loads(mess)
            # mongo_query_prepare_general={"uni_pro_id":mess} # kept this value as default
            
            query_file= DisplayData.find(mess)
            prepareData(query_file,verification_status)
    
    # meant for benchmarking purposes
    # the input is number of records to be fetched
    elif(message.topic=="verifier_1_to_CADS_1_benchmarking"):
        mess1, verification_status = (message.payload).split(b'verification')
        mess,signature = splitTheMessage1(mess1)
        if(verify(Node_verifier_pub,mess,signature)):
            if(print_result == "y"):
                print("Received Query request for ",mess)
            no_of_records = int(mess)
            # print(type(no_of_records))
            print("benchmarking for ",no_of_records," records")
            # mongo_query_range_date={"pro_name":variable,"pro_mfg_date":{"$gt":starting_date,"$lte":ending_date}}
            query_file = DisplayData.find({}).limit(no_of_records)
            prepareData(query_file,verification_status)


    # # Get some general data
    # elif(message.topic=="pharma_NQ_to_CADS_GeneralData01"):
    #     mess,signature = splitTheMessage1(message.payload)
    #     if(verify(Node_query_pub,mess,signature)):
    #         if(print_result == "y"):
    #             print("Received Query request for ",mess)
    #         mongo_query_prepare_general={"uni_pro_id":mess} # kept this value as default
            
    #         query_file= DisplayData.find(mongo_query_prepare_general)
    #         prepareData(query_file)
    #         # df=pd.DataFrame(query_file)
    #         # df.drop(["on_chain_data","Txn_hash","block_hash","block_no","_id"],axis=1,inplace=True)
    #         # df.to_csv("data/CADS_temp_data_to_NQ.csv",mode="a+",index=False)

    #         # if(print_result == "y"):
    #         #     print(df)

    #         # query_data_result("data/CADS_temp_data_to_NQ.csv",Node_query_pub,"CADS_to_NQ_symKey","CADS_to_NV_encFile",host_veri_and_query)
    #         # clearFiles("data/CADS_temp_data_to_NQ.csv")

    # # Get the range query of two datetime
    # elif(message.topic=="pharma_NQ_to_CADS_Date_range_01"):
    #     mess,signature = splitTheMessage1(message.payload)
    #     if(verify(Node_query_pub,mess,signature)):
    #         dates = mess.split(",")
    #         starting_date,ending_date = dates[0],dates[1]
    #         if(print_result == "y"):
    #             print("Received Query request for data between ",starting_date, " and ", ending_date)

    #         mongo_query_range_date={"pro_mfg_date":{"$gt":starting_date,"$lte":ending_date}}
    #         query_file= DisplayData.find(mongo_query_range_date)
    #         prepareData(query_file)
    #         # df=pd.DataFrame(query_file)
    #         # df.drop(["on_chain_data","Txn_hash","block_hash","block_no","_id"],axis=1,inplace=True)
    #         # df.to_csv("data/CADS_temp_data_to_NQ.csv",mode="a+",index=False)

    #         # if(print_result == "y"):
    #         #     print(df)

    #         # query_data_result("data/CADS_temp_data_to_NQ.csv",Node_query_pub,"CADS_to_NQ_symKey","CADS_to_NV_encFile",host_veri_and_query)
    #         # clearFiles("data/CADS_temp_data_to_NQ.csv")

    # # Get datetime range quey of a particular variable
    # elif(message.topic=="pharma_NQ_to_CADS_Date_variable_01"):
    #     mess,signature = splitTheMessage1(message.payload)
    #     if(verify(Node_query_pub,mess,signature)):
    #         dates = mess.split(",")
    #         starting_date,ending_date,variable = dates[0],dates[1],dates[2]
    #         if(print_result == "y"):
    #             print("Received Query request for data between ",starting_date, " and ", ending_date, " of Medicine  ",variable)
    #         mongo_query_range_date={"pro_name":variable,"pro_mfg_date":{"$gt":starting_date,"$lte":ending_date}}

    #         query_file= DisplayData.find(mongo_query_range_date)
    #         prepareData(query_file)
    #         # df=pd.DataFrame(query_file)
    #         # df.drop(["on_chain_data","Txn_hash","block_hash","block_no","_id"],axis=1,inplace=True)
    #         # df.to_csv("data/CADS_temp_data_to_NQ.csv",mode="a+",index=False)

    #         # if(print_result == "y"):
    #         #     print(df)

    #         # query_data_result("data/CADS_temp_data_to_NQ.csv",Node_query_pub,"CADS_to_NQ_symKey","CADS_to_NV_encFile",host_veri_and_query)
    #         # clearFiles("data/CADS_temp_data_to_NQ.csv")

    # For the benchmarking purposes
    # elif(message.topic=="pharma_NQ_to_CADS_benchmark_1"):
    #     mess,signature = splitTheMessage1(message.payload)
    #     if(verify(Node_query_pub,mess,signature)):
    #         # print(mess)
    #         no_of_records = int(mess)
    #         # print(type(no_of_records))
    #         print("benchmarking for ",no_of_records," records")
    #         # mongo_query_range_date={"pro_name":variable,"pro_mfg_date":{"$gt":starting_date,"$lte":ending_date}}
    #         query_file = DisplayData.find({}).limit(no_of_records)
    #         prepareData(query_file)
    #         # query_file= DisplayData.find(mongo_query)
    #         # df=pd.DataFrame(query_file)
    #         # df.drop(["on_chain_data","Txn_hash","block_hash","block_no","_id"],axis=1,inplace=True)
    #         # df.to_csv("data/CADS_temp_data_to_NQ.csv",mode="a+",index=False)

    #         # if(print_result == "y"):
    #         #     print(df)

    #         # query_data_result("data/CADS_temp_data_to_NQ.csv",Node_query_pub,"CADS_to_NQ_symKey","CADS_to_NV_encFile",host_veri_and_query)
    #         # clearFiles("data/CADS_temp_data_to_NQ.csv")
    
    elif(message.topic=="CADS_exit"):
        if(print_result == "y"):
            print("Exit the Cloud ADS")
        client.disconnect()
# *****************************************************************************************************************************************************
                                            # *********** Simple query Related End ***********
# *****************************************************************************************************************************************************
def subscribe_thread_1(topic,host1,PORT):
    sub.callback(on_message_print_1, topic, hostname=host1, port=PORT)
def subscribe_thread_2(topic,host2,PORT):
    sub.callback(on_message_print_2, topic, hostname=host2, port=PORT)

subscribe1 = Thread(target=subscribe_thread_1,args=(topic01,host_validator,PORT,)) # Lister from the validator nodes
subscribe2 = Thread(target=subscribe_thread_2,args=(topic02,host_veri_and_query,PORT,)) # Lister from the query and verify

subscribe1.start()
subscribe2.start()
subscribe1.join()
subscribe2.join()

# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************

