import json
from threading import Thread
import subprocess
import pika
# from Node_Query_subscribe import *
from common_functions import decrypt,verify,splitTheMessage,load_public_key
with open('common_things.json') as f:
    broker=json.load(f)
host_global = broker["host_global"]
host_local = broker["host_local"]
port = 5672
sym_key=""

from Crypto.PublicKey import RSA
from cryptography.fernet import Fernet

Node_verifier_pub = {} # stores the public key of other entities
    
general_query_topics = ["metadata_update_file_symKey_","metadata_update_file_"]
# print("subscribing to ",general_query_topics)
query_topics =[]
with open("data/merged_1.json", "r") as f:
        metadata = json.load(f)

system = list(metadata.keys())
for i in range(len(system)):
    # print("\nsubscribing to ",system[i])
    for j in range(len(general_query_topics)):
        Node_verifier_pub[system[i]] = load_public_key('data/Node_verifier_pub_'+system[i]+'.pem')
        query_topics.append(general_query_topics[j]+system[i])
query_topics.append("NQ_exit")
# print(query_topics)

# Load the Keys
with open('data/Node_Query_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())

def file_decrypt(sym_key,message,filename):
    # print(sym_Key)
    f=Fernet(sym_key)
    # print(message)
    mess= (f.decrypt(message))
    mess=mess.decode()
    
    dataFromCADS=open(filename,"w+")
    dataFromCADS.write(mess)
    dataFromCADS.close()

def compare_and_append(file1, file2, system,output_file):
    with open(file1, "r") as f1:
        data1 = json.load(f1)
    data2 = file2
 
    if(list(data1["system"].keys())==list(data2[system].keys())):    
        append_or_update(output_file, data2)
        print("contain all the same keys")
        restart_path = "./restart_query.sh"
        subprocess.Popen(["bash", restart_path])

    else:
        print("not contain all the same keys")
        print("expected keys   ",list(data1["system"].keys()))
        print("received  keys   ",list(data2[system].keys()))

def append_or_update(file, data_to_append):
    try:
        with open(file, "r") as f:
            existing_data = json.load(f)
    except FileNotFoundError:
        existing_data = {}
    # print("existing data",existing_data)
    # print("data to append",data_to_append)
    for key, value in data_to_append.items():
        if key in existing_data:
            existing_data[key].update(value)
            print("metadata updated ")
            print("\nrestart the query to get the updated metadata")
        else:
            existing_data[key] = value
            print("metadata appended ")
            print("\nrestart the query to get the updated metadata")

    with open(file, "w") as f:
        json.dump(existing_data, f)


# for setting time
def on_message_print_1(channel, method,properties, message):
    global sym_key
    for i in range(len(system)):
        if method.routing_key == "metadata_update_file_"+system[i]:
            f=Fernet(sym_key)
            print(system[i])
            mess= (f.decrypt(message))
            mess=mess.decode()
            # print(mess)
            # with open("new_metafile.json", "w") as file:
            #     json.dump(mess, file)
            mess=json.loads(mess)
            compare_and_append("data/sample_meta.json", mess,system[i], "data/merged_1.json")

        elif method.routing_key == "metadata_update_file_symKey_"+system[i]:
            # print("received sym key from verifier 2")
            mess,signature = splitTheMessage(message,private_key)
            if(verify(Node_verifier_pub[system[i]],mess,signature)):
                sym_key= bytes.fromhex(mess)
                # print("sym key verified ", sym_key)
            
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
subscribe1 = Thread(target=subscribe_thread_1,args=(queue01,host_local,port)) # Listen from the query layer itself for getting time

subscribe1.start()

subscribe1.join()
