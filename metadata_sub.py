import json
from threading import Thread
import pika
from Node_Query_subscribe import *
with open('common_things.json') as f:
    broker=json.load(f)
host_global = broker["host_global"]
host_local = broker["host_local"]
port = 5672
print("host_global",host_global)
sym_key=""

from Crypto.PublicKey import RSA
# from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
# from Crypto.Signature import pkcs1_15
# from Crypto.Hash import SHA1
from cryptography.fernet import Fernet

Node_verifier_pub = {} # stores the public key of other entities
# def load_public_key(file_path):
#     with open(file_path, 'r') as f:
#         return RSA.importKey(f.read())
    
general_query_topics = ["metadata_update_file_symKey_","metadata_update_file_"]
print("subscribing to ",general_query_topics)
query_topics =[]
with open("merged_1.json", "r") as f:
        metadata = json.load(f)

system = list(metadata.keys())
for i in range(len(system)):
    # print("\nsubscribing to ",system[i])
    # print(general_query_topics)
    for j in range(len(general_query_topics)):
        # print(general_query_topics[j]+system[i])
        # print(general_query_topics[j]+system[i])
        Node_verifier_pub[system[i]] = load_public_key('data/Node_verifier_pub_'+system[i]+'.pem')
        query_topics.append(general_query_topics[j]+system[i])
query_topics.append("NQ_exit")
print(query_topics)

# Load the Keys
with open('data/Node_Query_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())

# def verify(pub,message,signature):
#     # print("verify")
#     h = SHA1.new()
#     h.update(message.encode())
#     try:
#         pkcs1_15.new(pub).verify(h, signature)
#         return True
#     except (ValueError, TypeError):
#         return False
    
# def decrypt(key,data):
#     decipher = Cipher_PKCS1_v1_5.new(key)
#     return decipher.decrypt(data, None).decode()

# def splitTheMessage(mess):
#     mess1=mess.split(b'signature')
#     mess =(decrypt(private_key,(mess1[0])))
#     return mess,mess1[1] # first variable is message and second variable is the signature

def file_decrypt(sym_key,message,filename):
    # print(sym_Key)
    f=Fernet(sym_key)
    # print(message)
    mess= (f.decrypt(message))
    mess=mess.decode()
    
    dataFromCADS=open(filename,"w+")
    dataFromCADS.write(mess)
    dataFromCADS.close()

def compare_and_append(file1, file2, output_file):
    with open(file1, "r") as f1, open(file2, "r") as f2:
        data1 = json.load(f1)
        data2 = json.load(f2)

    # print(data1.keys().items())
  
    # Compare and append if the keys are the same
    if (
        data1.get("columns") == data2.get("columns") and
        data1.get("primary_keys") == data2.get("primary_keys") and
        data1.get("foreign_keys") == data2.get("foreign_keys") and
        data1.get("query_structure") == data2.get("query_structure")
    ):
        append_or_update(output_file, data2)
# print(query_topics)
def append_or_update(file, data_to_append):
    try:
        with open(file, "r") as f:
            existing_data = json.load(f)
    except FileNotFoundError:
        existing_data = {}

    for key, value in data_to_append.items():
        if key in existing_data:
            existing_data[key].update(value)
        else:
            existing_data[key] = value

    with open(file, "w") as f:
        json.dump(existing_data, f)


# for setting time
def on_message_print_1(channel, method,properties, message):
    global sym_key
    for i in range(len(system)):
        if method.routing_key == "metadata_update_file_"+system[i]:
            f=Fernet(sym_key)
            mess= (f.decrypt(message))
            mess=mess.decode()
            print(mess)

        elif method.routing_key == "metadata_update_file_symKey_"+system[i]:
            # print("received sym key from verifier 2")
            mess,signature = splitTheMessage(message)
            if(verify(Node_verifier_pub[system[i]],mess,signature)):
                sym_key= bytes.fromhex(mess)
                # print("sym key verified ", sym_Key)
        # print(system[i])
        # if method.routing_key == "metadata_update_"+system[i]:
        #     mess,signature = splitTheMessage(message)
        #     if(verify(Node_verifier_pub[system[i]],mess,signature)):
        #         # sym_Key= bytes.fromhex(mess)
        #         print(mess)

        # # print(time_query_sent)
            
        elif(method.routing_key=="NQ_exit"):
            print("exit the query")
            channel.stop_consuming()

def subscribe_thread_1(queue01,host1,port):
    connection = pika.BlockingConnection(pika.ConnectionParameters(host=host1, port=port))
    channel = connection.channel()
    # Ensure that the queue exists
    for queue_name in queue01:
        channel.queue_declare(queue=queue_name)
        channel.basic_consume(queue=queue_name,
                              on_message_callback=on_message_print_1,
                              auto_ack=True)

    # Start consuming messages from the queue
    channel.basic_consume(queue=queue_name,on_message_callback=on_message_print_1,auto_ack=True)
    channel.start_consuming()

queue01 = query_topics
print(queue01)
subscribe1 = Thread(target=subscribe_thread_1,args=(queue01,host_local,port)) # Listen from the query layer itself for getting time

subscribe1.start()

subscribe1.join()
