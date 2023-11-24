import warnings
warnings.filterwarnings("ignore")

from threading import *
import pandas as pd
import time
import sys
import json

with open('../common_things.json') as f:
    broker=json.load(f)
# print(config['ip_address'])
host_local = broker["host_local"]
system = broker["system"]
print_result = broker["print_result"]
mongo_host = broker["local_mongo"]
port = 5672

# print_result =input("print the result  y/n   ")

# Benchmarking data
# time_data_from_pharma = time_logi_start = time_logi_end = time_file_encryption = time_data_send = time.time()
# *****************************************************************************************************************************************************
                                            # *********** MongoDB Related Start ***********
# *****************************************************************************************************************************************************
from pymongo import MongoClient
# Mongodb connection
# client = MongoClient(HOST, 27017) # monog 
client = MongoClient(mongo_host, 27017, username='root', password='root')

DisplayDB = client["CADS_"+system]     #mongo Database
DisplayData = DisplayDB["CADS_data_"+system ] # mongo table

# DisplayDB = client["Logistics"]     #mongo Database
# DisplayData = DisplayDB["Logistics_data" ] # mongo table

def data_to_DB(message):
    mess,hashes,on_chain_data = splitTheMessage(message)
    mess_temp=mess.split(",")
    hash_temp=hashes.split(",")
    mydict={'company_id':mess_temp[0],'uni_pro_id':mess_temp[1],'pro_name':mess_temp[2],'pro_mfg_date':mess_temp[3], 'pro_exp_date':mess_temp[4],'pharmacy':mess_temp[5],
            'hash':mess_temp[6],'on_chain_data':on_chain_data,'Txn_hash':hash_temp[0],'block_no':hash_temp[1],'block_hash':hash_temp[2]}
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
verification_status=""
logi_veri_sym_key = ""

# Load the keys
with open('data/Node_storage_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())

with open('data/Node_verifier_pub.pem', 'r') as f:
    Node_verifier_pub = RSA.importKey(f.read())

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
    # print(mess1)
    mess =(decrypt(private_key,(mess1[0])))
    # print(mess)
    return mess,mess1[1] # first variable is message and second variable is the signature

# *****************************************************************************************************************************************************
                                                # *********** Cryptography Related End ***********
# *****************************************************************************************************************************************************
def clearFiles(file):
	f = open(file, "w")
	f.truncate()
	f.close()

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
    if(print_result=="y"):
        # print("time for file encryption is   ", time_file_encryption)
        print("sent data to query")

def file_decrypt(sym_key,message,filename):
    f=Fernet(sym_key)
    mess= (f.decrypt(message))
    mess=mess.decode()
    dataFromCADS=open(filename,"w+")
    dataFromCADS.write(mess)
    dataFromCADS.close()

def prepareData(query_file,verification):
    df=pd.DataFrame(query_file)
    if(len(df.columns)>0):
        if(print_result=="y"):
            print("cads- number of records are ",len(df))
            print(df)
        if verification.decode()=="n":
            df.drop(["on_chain_data","Txn_hash","block_hash","block_no","_id"],axis=1,inplace=True)
            df.to_csv("data/CADS_temp_data_to_NQ.csv",mode="w+",index=False)
            query_data_result("data/CADS_temp_data_to_NQ.csv",Node_verifier_pub,"CADS_to_verifier_symKey_"+system,"CADS_to_verifier_encFile_"+system,host_local)
            clearFiles("data/CADS_temp_data_to_NQ.csv")

        elif verification.decode() =="y":
            df.drop(["block_hash","block_no","_id"],axis=1,inplace=True)
            df.to_csv("data/CADS_temp_data_to_NQ.csv",mode="w+",index=False)
            query_data_result("data/CADS_temp_data_to_NQ.csv",Node_verifier_pub,"CADS_to_verifier__vo_symKey_"+system,"CADS_to_verifier_vo_encFile_"+system,host_local)
            clearFiles("data/CADS_temp_data_to_NQ.csv")

# *****************************************************************************************************************************************************
                                            # *********** RabbitMQ Related Start ***********
# *****************************************************************************************************************************************************
import pika
def publishResult(message,queue,host):
    connection = pika.BlockingConnection(pika.ConnectionParameters(host))
    channel = connection.channel()
    channel.queue_declare(queue=queue)
    channel.basic_publish(exchange='', routing_key=queue, body=message)
    # print("Message sent:", message)
    connection.close()

# *****************************************************************************************************************************************************
                                            # *********** Receiving blockchain Related Data Start ***********
# *****************************************************************************************************************************************************
def on_message_print_1(channel, method,properties, message):
    # print(message)
    if(method.routing_key == "validator_to_CADS_"+system):
        data_to_DB(message)
    elif(method.routing_key =="logi_CADS_exit"):
        channel.stop_consuming()
        print("exit from CADS  " + system)
# *****************************************************************************************************************************************************
                                            # ***********  Receiving blockchain Related Data End ***********
# *****************************************************************************************************************************************************\


def on_message_print_2(channel, method,properties, message):
    global sym_Key, time_data_from_pharma, time_data_send, time_file_encryption, verification_status
       
    # for data from the query node
    if(method.routing_key == "verifier_to_CADS_"+system):
        mess1, verification_status = (message).split(b'verification')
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
    elif(method.routing_key == "verifier_to_CADS_benchmarking_"+system):
        mess1, verification_status = (message).split(b'verification')
        mess,signature = splitTheMessage1(mess1)
        if(verify(Node_verifier_pub,mess,signature)):
            if(print_result == "y"):
                print("Received Query request for ",mess)
            no_of_records = int(mess)
            # print(type(no_of_records))
            print("benchmarking for ",no_of_records," records")
            # mongo_query_range_date={"pro_name":variable,"pro_mfg_date":{"$gt":starting_date,"$lte":ending_date}}
            query_file = DisplayData.find({}).limit(no_of_records)
            # print("query file is ",query_file)
            prepareData(query_file,verification_status)

    elif(method.routing_key =="logi_CADS_exit"):
         if(print_result == "y"):
            print("Exit the Cloud ADS  "+system)
         channel.stop_consuming()
         time.sleep(5)
         sys.exit()


queue01=["validator_to_CADS_"+system,"logi_CADS_exit"] # for the validator data
queue02 = ["verifier_to_CADS_"+system,"verifier_to_CADS_benchmarking_"+system,"logi_CADS_exit"]

def subscribe_thread_1(queue01,host1,port):
    connection = pika.BlockingConnection(pika.ConnectionParameters(host=host1, port=port))
    channel = connection.channel()

    # Ensure that the queue exists
    for queue_name in queue01:
        channel.queue_declare(queue=queue_name)
        channel.basic_consume(queue=queue_name,
                              on_message_callback=on_message_print_1,
                              auto_ack=True)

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

    channel.basic_consume(queue=queue_name,on_message_callback=on_message_print_2,auto_ack=True)
    channel.start_consuming()

subscribe1 = Thread(target=subscribe_thread_1,args=(queue01,host_local,port)) # Lister from the validator nodes
subscribe2 = Thread(target=subscribe_thread_2,args=(queue02,host_local,port)) # Listen from pharma query

subscribe1.start()
subscribe2.start()

subscribe1.join()
subscribe2.join()

# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************

