import requests as r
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
import hashlib
HOST = sys.argv[1]  # for accepting the ip dynamically
PORT = 1883

#pycryptodome for cryptography
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
from Crypto.Hash import SHA1
from Crypto.Signature import pkcs1_15

today = date.today()
duration= 2 # date of two days

#selecting hte stating date and ending date
endtime = today - day.timedelta(days=1)
endtime = endtime.strftime("%Y%m%d")
starttime = today - day.timedelta(days = (duration+1))
starttime = starttime.strftime("%Y%m%d")

# url="http://uoweb3.ncl.ac.uk/api/v1.1/sensors/PER_AIRMON_MESH1911150/data/json/?starttime="+starttime+"&endtime="+endtime+""
url="http://uoweb3.ncl.ac.uk/api/v1.1/sensors/PER_AIRMON_MESH301245/data/json/?starttime="+starttime+"&endtime="+endtime+""
# url3="http://uoweb3.ncl.ac.uk/api/v1.1/sensors/PER_EMOTE_1309/data/json/?starttime="+starttime+"&endtime="+endtime+""

number_of_rows = 0
df = pd.DataFrame()

# function to 
def publishResult(value,publish_topic):
    pb.single(publish_topic, value, 0, False, HOST, PORT)

def dataCollection(url):
    start = time.time()
    global df
    global number_of_rows
    response=r.get(url)
    content=[]
    values= response.json()
    for item in values['sensors']:
        variable =list(item['data'].keys())
        variableLength= len(item['data'].keys())
        for x in range(0,variableLength):
            a=variable[x]
            subitem=item['data'][a]
            for item1 in subitem:
                item1['Timestamp']=day.datetime.fromtimestamp(item1['Timestamp']/1000) ## divide by 1000 is to make the values proper
                mydict={'Sensor':item1['Sensor Name'],'Type':item1['Variable'],'Units':item1['Units'],
                        'time':item1['Timestamp'],'Value':item1['Value'],
                        'Flag':item1['Flagged as Suspect Reading']}
                content.append(mydict)
    if(len(content)>0):
        df = df.append(content, ignore_index=True)
    end = time.time()
    print(url)
    print(df.shape[0])
    number_of_rows= df.shape[0]
    print(end-start)
    df[0:10].to_csv("data/iotd.csv",mode='w+',index=False,header= None)

# Load the Keys
with open('data/IoTD01_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())

with open('data/EDC_Query_pub.pem', 'r') as f:
    public_key_EDC_Query = RSA.importKey(f.read())

with open('data/EDC_Validator_pub.pem', 'r') as f:
    public_key_EDC_Validator = RSA.importKey(f.read())

def encrypt(key,data):
    cipher = Cipher_PKCS1_v1_5.new(key)
    return cipher.encrypt(data.encode())

dataCollection(url)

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

prepareForPublish1("data/iotd.csv",public_key_EDC_Validator,"IoTD01/encrypted")

def decrypt(key,data):
    decipher = Cipher_PKCS1_v1_5.new(key)
    return decipher.decrypt(data, None).decode()
def on_message_print(client, userdata, message):
    mess =(decrypt(private_key,(message.payload)))
    # print(mess)
    if(message.topic=="EDC_Query01/sensors"):
        print(mess)
        # print("before publish")
        prepareForPublishMessage(df['Sensor'].unique()[0],"IoTD01/Sensor_names")
        print(df['Sensor'].unique()[0].encode())
    elif(message.topic=="EDC_Query_GeneralData01"):
        print("data sent to EDC query at ", datetime.now().strftime("%H:%M:%S.%f")[:-3])
        prepareForPublish1("data/iotd.csv",public_key_EDC_Query,"general_data01")
    elif(message.topic=="EDC_Query_Column_Data01_01"):
        print("data sent to EDC query at ", datetime.now().strftime("%H:%M:%S.%f")[:-3])
        cipher_text_1 = encrypt(public_key_EDC_Query,str(df.columns.tolist()))
        publishResult(cipher_text_1,"Column_Data01_01")
    elif(message.topic=="EDC_Query_Column_Data01_02"):
        print("data sent to EDC query at ", datetime.now().strftime("%H:%M:%S.%f")[:-3])
        # print(mess)
        # print(type(mess))
        cols=mess.split()
        # print(cols)
        # print(type(cols))
        df[cols][0:10].to_csv("data/cols1.csv",mode='w+',index=False,header= None)
        prepareForPublish1("data/cols1.csv",public_key_EDC_Query,"Column_Data01_02")
        # cipher_text_1 = encrypt(public_key_EDC_Query,str(df.columns.tolist()))
        # publishResult(cipher_text_1,"Column_Data01_02")

topic01 = "EDC_Query01/sensors"
topic02 = "EDC_Query_GeneralData01"
topic03 = "EDC_Query_Column_Data01_01"
topic04 = "EDC_Query_Column_Data01_02"

sub.callback(on_message_print, [topic01,topic02,topic03,topic04], hostname=HOST, port=PORT)