import pika
import json

with open('pharmaceutical/common_things.json') as f:
    broker=json.load(f)

host_local=broker["host_local"]
host_global=broker["host_global"]

def publishResult(message,queue,host):
    connection = pika.BlockingConnection(pika.ConnectionParameters(host))
    channel = connection.channel()
    channel.queue_declare(queue=queue)
    channel.basic_publish(exchange='', routing_key=queue, body=message)
    connection.close()

option =""
option = input("Do you want to terminate the system 1 (y/n): ")

if option == "y":
# System 1
    publishResult("exit the subscribe","CADS_exit",host_local) 
    publishResult("exit the subscribe","CADS_exit",host_local)            # for cloud ads
    publishResult("exit the subscribe","NV_exit",host_local)
    publishResult("exit the subscribe","NVer_exit",host_local)                 # for validator and miner
    publishResult("exit the subscribe","NVer_exit",host_global)    # for verifier
    publishResult("exit the subscribe","NQ_exit",host_global)     
    publishResult("exit the subscribe","NQ_exit",host_local)                # for query
else:
    None
# System 2
option = input("Do you want to terminate the system 2 (y/n): ")
if option == "y":
    publishResult("exit the subscribe","logi_CADS_exit",host_local)       # for cloud ads
    publishResult("exit the subscribe","logi_CADS_exit",host_local)  
    publishResult("exit the subscribe","logi_NV_exit",host_local)           # for validator and miner
    publishResult("exit the subscribe","logi_NVer_exit",host_global)  # for verifier
    publishResult("exit the subscribe","logi_NVer_exit",host_local)

else:
    None


