import paho.mqtt.publish as pb
import json
PORT = 1883

with open('pharmaceutical/mqtt_ip.json') as f:
    ip=json.load(f)
host_local=ip["local"]
host_validator=ip["validator_1"]
host_verifier = {}
host_verifier['system1'] = ip["host_veri_and_query_1"]
host_verifier['system2'] = ip["host_verifier_2"]
host_cloud_ads_1 = ip["cloud_ads_1"]
host_cloud_ads_2 = ip["cloud_ads_2"]
host_query = ip["host_query"]
def publishResult(value,publish_topic,host):
    pb.single(publish_topic, value, 0, False, host, PORT)

option =""
option = input("Do you want to terminate the system 1 (y/n): ")

if option == "y":
# System 1
    publishResult("exit the subscribe","CADS_exit",host_cloud_ads_1)            # for cloud ads
    publishResult("exit the subscribe","NV_exit",host_validator)                # for validator and miner
    publishResult("exit the subscribe","NVer_exit",host_verifier['system1'])    # for verifier
    publishResult("exit the subscribe","NQ_exit",host_query)                    # for query
else:
    None
# System 2
option = input("Do you want to terminate the system 2 (y/n): ")
if option == "y":
    publishResult("exit the subscribe","logi_CADS_exit",host_cloud_ads_2)       # for cloud ads
    publishResult("exit the subscribe","logi_NV_exit",host_validator)           # for validator and miner
    publishResult("exit the subscribe","logi_NVer_exit",host_verifier['system2'] )  # for verifier

else:
    None


