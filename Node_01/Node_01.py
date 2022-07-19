# import requests as r
import pandas as pd
import time
import json
import sys
from csv import reader
from datetime import date
from datetime import datetime
import datetime as day
import base64
import paho.mqtt.client as mqtt
import paho.mqtt.publish as pb
import paho.mqtt.subscribe as sub
import hashlib
# HOST = sys.argv[1]  # for accepting the ip dynamically
HOST='127.0.0.1'
PORT = 1883

today = date.today()
# df = pd.DataFrame()
# df = pd.read_csv("data/iotd.csv",delimiter=",",names=["Sensor","Type","Units","time","Flag","Value"])
df = pd.read_csv("data/test1.csv",delimiter=",", header=0)
df['time'] = pd.to_datetime(df['time'])
# df = pd.read_csv("data/test1.csv",delimiter=",", header=0)
# print(df.columns)
# a=list(input("Enter the date fileds, Use comma if there more than 1  ").split(','))
# for x in range(0,len(a)):
#     df[a[0]] = pd.to_datetime(df[a[0]],infer_datetime_format=True)


# *****************************************************************************************************************************************************
                                            # *********** Cryptography Related Start ***********
# *****************************************************************************************************************************************************
#pycryptodome for cryptography
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
from Crypto.Hash import SHA1
from Crypto.Signature import pkcs1_15
# from Crypto.Cipher import PKCS1_OAEP
# Load the Keys
with open('data/Node_01_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())

with open('data/Node_Query_pub.pem', 'r') as f:
    Node_query_pub = RSA.importKey(f.read())

with open('data/Node_Validator_pub.pem', 'r') as f:
    Node_validator_pub = RSA.importKey(f.read())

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

# this function return the ranges of values, and list of objects list of objects of a dataframe
def findRange(df):
    clearFiles()
    df_cols=df.columns
    df_col_str_combination=[]
    df_col_numeric_combination=[]
    dateColumn = []
    # b=boolean i = integer u-unsigned f= folot c= comlex m=timedata M=datetime
    # https://numpy.org/doc/stable/reference/generated/numpy.dtype.kind.html
    for x in range(0,len(df_cols)):
        if(df[df_cols[x]].dtype.kind in 'iufc'):   
            print(df_cols[x], " -> ",df[df_cols[x]].min(),"   ",df[df_cols[x]].max())
            df_col_numeric_combination.append(df_cols[x])
        elif (df[df_cols[x]].dtype.kind in 'mM'):
            print(df_cols[x], " -> ",df[df_cols[x]].min(),"   ",df[df_cols[x]].max())
            dateColumn.append(df_cols[x])
        else:
            print(df_cols[x], " ->  ",df[df_cols[x]].unique())
            df_col_str_combination.append(df_cols[x])
    print("Strings :  ",df_col_str_combination)
    print("nuemeric :  ",df_col_numeric_combination)
    print("date :  ",dateColumn)
    print(len(df_col_numeric_combination))
    print(df_col_numeric_combination)

    print("\n")
    for y in range(0,len(df_col_numeric_combination)):
        # print(df_col_numeric_combination[y])
        agg_func_describe = {df_col_numeric_combination[y]: [min,max],dateColumn[0]: [min,max]}
        print(df.groupby(df_col_str_combination).agg(agg_func_describe).reset_index())
        df.groupby(df_col_str_combination).agg(agg_func_describe).reset_index().to_csv("data/groupby_data.csv",mode='a+',index=False)
        print("\n")

# function for clearing files of the real-time data
def clearFiles():
	f = open("data/groupby_data.csv", "w")
	f.truncate()
	f.close()

# *****************************************************************************************************************************************************
                                            # *********** MQTT Related Start ***********
# *****************************************************************************************************************************************************
# function to publish
def publishResult(value,publish_topic):
    # print(value)
    pb.single(publish_topic, value, 0, False, HOST, PORT)

def prepareForPublish1(fileName,key,topic,delay,drop):
    i=drop  # purpose of drop is to avoid sending the column name when sending the data if 0 drop first coulmn
    with open(fileName,'r') as lines:
        row_reader = reader(lines)
        for row in row_reader:
            line = ','.join(row)
            # print(line)
            cipher_text_1 = encrypt(key,line)
            signature = sign(private_key,line)
            # print(signature)
            # publishResult(signature,"signature_node01")
            
            # THis is doen so that the column row won't come here
            if(i!=0):
                publishResult(cipher_text_1+b'signature'+signature,topic)
                time.sleep(delay)
            i=1
    # publishResult(KIE.encrypt(("done").encode()),publish_topic)

def prepareForPublishMessage(data,topic):
    cipher_text_1 = encrypt(Node_query_pub,data)
    publishResult(cipher_text_1,topic)
    print(topic)


# this deal with subscribing values from the mqtt
def on_message_print(client, userdata, message):
    mess =(decrypt(private_key,(message.payload)))
    # print(mess)
    # print(message.topic)
    if(message.topic=="EDC_Query01/sensors"):
        print(mess)
        # print("before publish")
        prepareForPublishMessage(df['Sensor'].unique()[0],"IoTD01/Sensor_names")
        print(df['Sensor'].unique()[0].encode())
    elif(message.topic=="EDC_V_N01_G_Data01"):
        # print(mess)
        # print(message.topic)
        print("data sent to Node query at ", datetime.now().strftime("%H:%M:%S.%f")[:-3])
        # publishResult("123","general_data_node01")
        prepareForPublish1("data/test1.csv",Node_query_pub,"general_data_node01",0,0)
        # prepareForPublishMessage("123","general_data_node01")
        # publishResult("123","general_data_node01")
    elif(message.topic=="EDC_V_N01_Co_Data01_01"):
        print("data sent to EDC query at ", datetime.now().strftime("%H:%M:%S.%f")[:-3])
        cipher_text_1 = encrypt(Node_query_pub,str(df.columns.tolist()))
        signature = sign(private_key,str(df.columns.tolist()))
        print(df.columns.tolist())
        # print(signature)
        publishResult(cipher_text_1+b'signature'+signature,"Node01_Co_Data01_01")
        # publishResult(cipher_text_1,"Node01_Co_Data01_01")
    elif(message.topic=="EDC_V_N01_Co_Data01_02"):
        print("data sent to EDC query at ", datetime.now().strftime("%H:%M:%S.%f")[:-3])
        cols=mess.split()
        # print(cols)
        print(type(cols))
        print("Send Data from the colums  ",cols)

        df[cols].to_csv("data/cols1.csv",mode='w+',index=False,header= None)
        # print(df[cols][0:10])
        prepareForPublish1("data/cols1.csv",Node_query_pub,"Node01_Co_Data01_02",0,1)
        # cipher_text_1 = encrypt(Node_query_pub,str(df.columns.tolist()))
        # publishResult(cipher_text_1,"Column_Data01_02")
    elif(message.topic=="Node_V_N01_Co_Range01_01"):
        print("data sent to EDC query at ", datetime.now().strftime("%H:%M:%S.%f")[:-3])
        findRange(df)
        # print(df['Type'].head(5))
        prepareForPublish1("data/groupby_data.csv",Node_query_pub,"Node01_Co_Range01_01",0,1)

send_data = input("Send data to blockchain - yes/no ")
if(send_data == "yes"):
    # prepareForPublish1("data/iotd.csv",Node_validator_pub,"IoTD01/encrypted")
    prepareForPublish1("data/test1.csv",Node_validator_pub,"IoTD01/encrypted",0.5,0)

sub.callback(on_message_print, ["EDC_Query01/sensors",
                                "EDC_V_N01_G_Data01","EDC_V_N01_Co_Data01_01","EDC_V_N01_Co_Data01_02",
                                "Node_V_N01_Co_Range01_01"], hostname=HOST, port=PORT)

# *****************************************************************************************************************************************************
                                            # *********** MQTT Related End ***********
# *****************************************************************************************************************************************************