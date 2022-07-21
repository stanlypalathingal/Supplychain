import pandas as pd
import time
import json
import sys
from csv import reader
from datetime import date
from datetime import datetime
import datetime as day

import paho.mqtt.client as mqtt
import paho.mqtt.publish as pb
import paho.mqtt.subscribe as sub
HOST = sys.argv[1]  # for accepting the ip dynamically
PORT = 1883

#pycryptodome for cryptography
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
from Crypto.Signature import pkcs1_15

today = date.today()
df = pd.DataFrame()

# function to 
def publishResult(value,publish_topic):
    pb.single(publish_topic, value, 0, False, HOST, PORT)

# Load the Keys
with open('data/IoTD02_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())

with open('data/EDC_Query_pub.pem', 'r') as f:
    public_key_EDC_Query = RSA.importKey(f.read())
    
with open('data/EDC_Validator_pub.pem', 'r') as f:
    public_key_EDC_Validator = RSA.importKey(f.read())

with open('data/EDC_Display_pub.pem', 'r') as f:
    public_key_EDC = RSA.importKey(f.read())

def encrypt(key,data):
    cipher = Cipher_PKCS1_v1_5.new(key)
    return cipher.encrypt(data.encode())

def prepareForPublish1(fileName,key,topic):
    with open(fileName,'r') as lines:
        row_reader = reader(lines)
        for row in row_reader:
            line = ','.join(row)
            cipher_text_1 = encrypt(key,line)
            publishResult(cipher_text_1,topic)
    # publishResult(KIE.encrypt(("done").encode()),publish_topic)

def prepareForPublishMessage(data,topic):
    cipher_text_1 = encrypt(public_key_EDC_Query,data)
    publishResult(cipher_text_1,topic)
    print(topic)

prepareForPublish1("data/iotd.csv",public_key_EDC_Validator,"IoTD02/encrypted")

def decrypt(key,data):
    decipher = Cipher_PKCS1_v1_5.new(key)
    return decipher.decrypt(data, None).decode()
def on_message_print(client, userdata, message):
    mess =(decrypt(private_key,(message.payload)))
    # print(mess)
    if(message.topic=="EDC_Query02/sensors"):
        print(mess)
        # print("before publish")
        prepareForPublishMessage(df['Sensor'].unique()[0],"IoTD02/Sensor_names")
        print(df['Sensor'].unique()[0].encode())
    elif(message.topic=="EDC_Query_GeneralData02"):
        print("data sent to EDC query at ", datetime.now().strftime("%H:%M:%S.%f")[:-3])
        prepareForPublish1("data/iotd.csv",public_key_EDC_Query,"general_data02")
    elif(message.topic=="EDC_Query_Column_Data02_01"):
        print("data sent to EDC query at ", datetime.now().strftime("%H:%M:%S.%f")[:-3])
        cipher_text_1 = encrypt(public_key_EDC_Query,str(df.columns.tolist()))
        publishResult(cipher_text_1,"Column_Data02_01")
# publishResult("123","IoTD01/Sensor_names")

topic01 = "EDC_Query02/sensors"
topic02 = "EDC_Query_GeneralData02"
topic03 = "EDC_Query_Column_Data02_01"
sub.callback(on_message_print, [topic01,topic02,topic03], hostname=HOST, port=PORT)