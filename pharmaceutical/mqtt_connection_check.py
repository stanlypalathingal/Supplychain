import json
import time
import paho.mqtt.client as mqtt

# HOST = sys.argv[1]  # for accepting the ip dynamically
# Load the json file with walle addresses
with open('mqtt_ip.json') as f:
    ip=json.load(f)
# print(config['ip_address'])
host_local=ip["local"]
host_validator=ip["validator_1"]
host_verifier = ip["host_veri_and_query_1"]
host_cloud_ads_1 = ip["cloud_ads_1"]
remote = ip["remote"]
ip =[host_local,host_cloud_ads_1,host_validator,host_verifier,remote]
PORT = 1883

def on_connect(client,userdata,flags,rc):
    if rc==0:
        print ("connecetd")
for x in ip:
    client=mqtt.Client("python1")
    # print(x)
    client.on_connect=on_connect
    client.connect(x)
    client.loop_start()