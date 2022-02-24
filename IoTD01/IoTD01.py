import requests as r
import pandas as pd
import time
import json
import sys
from csv import reader
from datetime import date
import datetime as day
import paho.mqtt.client as mqtt
import paho.mqtt.publish as pb
mqtt_host=sys.argv[1] # for accepting the ip dynamically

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

# url1="http://uoweb3.ncl.ac.uk/api/v1.1/sensors/PER_AIRMON_MESH1911150/data/json/?starttime="+starttime+"&endtime="+endtime+""
url="http://uoweb3.ncl.ac.uk/api/v1.1/sensors/PER_AIRMON_MESH301245/data/json/?starttime="+starttime+"&endtime="+endtime+""
# url3="http://uoweb3.ncl.ac.uk/api/v1.1/sensors/PER_EMOTE_1309/data/json/?starttime="+starttime+"&endtime="+endtime+""

number_of_rows = 0
df = pd.DataFrame()

# function to 
def publishResult(value,publish_topic):
    host=mqtt_host 
    port=1883
    pb.single(publish_topic, value, 0, False, host, port)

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
    df.to_csv("data/iotd.csv",mode='w+',index=False,header= None)

# Load the Keys
with open('data/IoTD01_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())

# with open('data/IoTD01_pub.pem', 'r') as f:
#     public_key_EDC = RSA.importKey(f.read())

with open('data/EDC_Display_pub.pem', 'r') as f:
    public_key_EDC = RSA.importKey(f.read())

def encrypt(key,data):
    cipher = Cipher_PKCS1_v1_5.new(key)
    return cipher.encrypt(data.encode())

dataCollection(url)

def prepareForPublish1(fileName):
    with open(fileName,'r') as lines:
        row_reader = reader(lines)
        for row in row_reader:
            line = ','.join(row)
            cipher_text_1 = encrypt(public_key_EDC,line)
            publishResult(cipher_text_1,"IoTD01/encrypted")
    # publishResult(KIE.encrypt(("done").encode()),publish_topic)

prepareForPublish1("data/iotd.csv")