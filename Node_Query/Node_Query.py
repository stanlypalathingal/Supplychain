import time
import sys
from subprocess import call
from  threading import Thread
import paho.mqtt.publish as pb
from datetime import datetime
from metadata_engine import construct_query, remove_empty_values, remove_duplicates, check_variable_in_metadata
# Load the json file with walle addresses
import json

class subscribe(Thread):
    def run(self):
        call(["python3", "Node_Query_subscribe.py"])
subs = subscribe()
subs.start()

class subscribe(Thread):
    def run(self):
        call(["python3", "metadata_sub.py"])
subs = subscribe()
subs.start()

# Load the metadata File
with open("data/merged_1.json", "r") as f:
    metadata = json.load(f)
# *****************************************************************************************************************************************************
                                            # *********** Cryptography Related Start ***********
# *****************************************************************************************************************************************************
#pycryptodome for cryptography
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
from Crypto.Hash import SHA1
from Crypto.Signature import pkcs1_15

# Load the Keys
with open('data/Node_Query_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())
# with open('data/Node_Query_pub.pem', 'r') as f:
#     public_key = RSA.importKey(f.read())
# with open('data/Node_Validator_pub.pem', 'r') as f:
#     Node_validator_pub = RSA.importKey(f.read())
# with open('data/Cloud_ADS_pub.pem', 'r') as f:
#     Cloud_ADS_pub = RSA.importKey(f.read())

# load the public key of the verifiers
# with open('data/Node_verifier_pub.pem', 'r') as f:
#     Node_verifier_pub_system1 = RSA.importKey(f.read())

# # load the public key of the verifiers
# with open('data/Node_verifier_2_pub.pem', 'r') as f:
#     Node_verifier_pub_system2 = RSA.importKey(f.read())

def load_public_key(file_path):
    with open(file_path, 'r') as f:
        return RSA.importKey(f.read())

Node_verifier_pub = {}


systems = list(metadata.keys())
for i in range(len(systems)):
    Node_verifier_pub[systems[i]] = load_public_key('data/Node_verifier_pub_'+systems[i]+'.pem')

#Encryption adn Decryption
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

import pika
with open('common_things.json') as f:
    broker=json.load(f)
host_global = broker["host_global"]
host_local = broker["host_local"]
# ip =[host_local,host_cloud_ads_1,host_validator,host_verifier]
port = 5672

def publishResult(message,queue,host):
    connection = pika.BlockingConnection(pika.ConnectionParameters(host))
    channel = connection.channel()
    channel.queue_declare(queue=queue)
    channel.basic_publish(exchange='', routing_key=queue, body=message)
    # print("Message sent:", message)
    connection.close()

# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************

# it is used to prepare the query to publish
# it is a general function for all the system
# it has few inputs
    # 1. values = user input
    # 2. system_name = system name
    # 3. verification = verification option
    # 4. topic = topic name
    # 5. metadata = metadata
    # 6. host = host name
# the function is called from the send_query function
def prepare_for_publish(values,system_name,verification,topic,metadata,host):
    query = json.dumps(construct_query(metadata[system_name], values))
    # print("query  ",query  )

    query = json.loads(query)
    query = {key: value for key, value in query.items() if value!="" and value!=[] and value!={}}
    remove_empty_values(query)
    # print("after removing  ",query)
    query = json.dumps(query)
    cipher_text=encrypt(Node_verifier_pub[system_name],query)    
    signature = sign(private_key,query)
    publishResult(cipher_text+ b'signature'+signature+b'verification'+verification.encode(),topic + system_name,host)
    # print(topic + system_name,host)
    publishResult(str(time.time()),"NQ_query_sent",host_global)
    

# it is used to send the query
# it is a general function for all the system
# it has few inputs
    # 1. values = user input
    # 2. topic = topic name
    # 3. verification = verification option
def send_query(values,topic,verification=None):
    with open("data/merged_1.json", "r") as f:
        metadata = json.load(f)
    systems_info = []
    # print("values  ",values)
    systems_info = check_variable_in_metadata(values, metadata)
    systems_info = remove_duplicates(systems_info)
    # print("systems_info  ",systems_info)
    for system_name, is_primary_key, is_foreign_key in systems_info:
        query  ={}
        print("System  :  ", system_name)
        
        if is_primary_key:
            print("Is Primary Key:", is_primary_key)
            print("send to   ", system_name)
            prepare_for_publish(values,system_name,verification,topic,metadata=metadata,host = host_global)
            continue

        elif is_foreign_key:
            print("Is Foreign Key:", is_foreign_key)
            print("send to   ", system_name)
            prepare_for_publish(values,system_name,verification,topic,metadata=metadata,host=host_global)
            continue

        elif not is_primary_key and not is_foreign_key:
            print("Is neither Primary nor Foreign Key:", is_primary_key, is_foreign_key)
            print("send to   ", system_name)
            prepare_for_publish(values,system_name,verification,topic,metadata=metadata,host=host_global)
            continue

# it is used to send the benchmarking query
# it is a general function for all the system
# it has few inputs
    # 1. no_or_records = number of records to be send
    # 2. option2 = verification option
    # 3. system_name = system name which is inititated early (systems[0] = system[1] etc)
    # 4. topic = topic name
def benchmarking(no_or_records,option2, no, topic):
    try:
        for i in range(no):
            print("send to   ", systems[i]) 
            cipher_text=encrypt(Node_verifier_pub[systems[i]],no_or_records)    
            signature = sign(private_key,no_or_records)
            print("\nSend benchmarking request to  ",systems[i], "  at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
            publishResult(cipher_text+ b'signature'+signature+b'verification'+option2.encode(),topic +systems[i],host_global) 
            # print(topic + system_name,host_verifier[system_name])
            publishResult(str(time.time()),"NQ_query_sent",host_global)
            
    except:
        None
    
# the function is used to ask for the options from the user
# it has no inputs
# it is called from the main function
def askForOptions():
    print("1. General data - pharma ")
    print("2. Get date range data - pharma ")
    print("3. Get date range query of specific variables - pharma ")
    print("4. General data entity - logistics ")
    print("5. Get date range query of specific variables of entity - logistics ")
    print("6. Benchmarking of systems")

    user_input ={}
    option1 = input("\nEnter the option  ")
    option2 = input("\n\nData verification y/n  ")

    
    if(option1==str(1)):
        unique_id = input("Enter the medicine id  ")
        user_input["uni_pro_id"] = unique_id
        print("\nSend specific request for data at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
        send_query(user_input,"NQ_host_verifier_",verification = option2)
        publishResult(str(time.time()),"NQ_query_sent",host_global)

    elif(option1==str(2)):
        access_control = input("provide access id   ")
        if(access_control == ("sany05")):
            date1 = input("Starting date (yyyy-mm-dd) :  ")
            date2 = input("Ending date (yyyy-mm-dd)   :  ")
            # user_input["pro_mfg_date"] = {"$gte": date1, "$lte": date2}
            user_input["pro_mfg_date"] = [ date1, date2]
            print("\nSend specific request for data at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
            send_query(user_input,"NQ_host_verifier_",verification = option2)
            publishResult(str(time.time()),"NQ_query_sent",host_global)
            
        else:
            print("Invalid access id")
    elif(option1==str(3)):
        access_control = input("provide access id   ")
        if(access_control == ("sany05")):
            date1 = input("Starting date (yyyy-mm-dd) :  ")
            date2 = input("Ending date (yyyy-mm-dd)   :  ")
            variable = input("Enter the name of Medicine    :  ")
            user_input["pro_name"] = variable
            user_input["pro_mfg_date"] = [ date1, date2]
            print("\nSend specific request for data at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
            send_query(user_input,"NQ_host_verifier_",verification = option2)
            publishResult(str(time.time()),"NQ_query_sent",host_global)
        # time.sleep(1)
        else:
            print("Invalid access id")
    
    elif(option1==str(4)):
        logi_id = input("Enter the logi id  ")
        user_input["logi_id"] = logi_id
        print("\nSend specific request for data at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
        send_query(user_input,"NQ_host_verifier_",verification = option2)
        publishResult(str(time.time()),"NQ_query_sent",host_global)


    elif(option1==str(5)):
        access_control = input("provide access id   ")
        if(access_control == ("sany05")):
            date1 = input("Starting date (yyyy-mm-dd) :  ")
            date2 = input("Ending date (yyyy-mm-dd)   :  ")
            variable = input("Enter the logi_id    :  ")

            user_input["logi_id"] = variable
            user_input["date_rec"] = [ date1, date2]

            print("\nSend specific request for data at ",datetime.now().strftime("%H:%M:%S.%f")[:-3])
            send_query(user_input,"NQ_host_verifier_",verification = option2)
            publishResult(str(time.time()),"NQ_query_sent",host_global)
        else:
            print("Invalid access id")

    elif(option1==str(6)):
        access_control = input("provide access id   ")
        if(access_control == ("sany05")):
            print("ther are a total of ",len(systems)," systems")
            no_or_systems = int(input("Number of systems    : "))
            no_or_records = input("Number of records    : ")
            if(int(no_or_systems) <= len(systems)):
                benchmarking(no_or_records,option2, no_or_systems, "NQ_host_verifier_benchmarking_")
            else:
                print("Invalid number of systems")            
        else:
            print("Invalid access id")
    
    # elif(option1==str(7)):
    #     access_control = input("provide access id   ")
    #     if(access_control == ("sany05")):
    #         no_or_records = input("Number of records    : ")
    #         benchmarking(no_or_records,option2, "system2", "NQ_host_verifier_benchmarking_")

            
    #     else:
    #         print("Invalid access id")

looping=True
while(looping):
    option1=input("\nQuery - y/n :  ")
    if(option1=="y"):
        askForOptions()
        time.sleep(5)
    elif(option1=="n"):
        looping==False
        sys.exit()        

