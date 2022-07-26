# import paho.mqtt.subscribe as sub
# import paho.mqtt.publish as pb
# # from pymongo import MongoClient
# import pandas as pd
# import sys
# import time
# from subprocess import call
# import threading

# from Crypto.PublicKey import RSA
# from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
# from Crypto.Hash import SHA1
# from Crypto.Signature import pkcs1_15
# import hashlib

# HOST = sys.argv[1]
# PORT = 1883
# # # Mongodb connection
# # client = MongoClient(HOST, 27017) # monog client
# # DisplayDB = client["Display"]     #mongo Database
# # DisplayData = DisplayDB["sensorData"] # mongo table

# class subscribe(threading.Thread):
#     def run(self):
#         call(["python3", "EDC_Validator_subscribe.py",HOST])
# subs = subscribe()
# subs.start()

# with open('data/EDC_Validator_pvt.pem', 'r') as f:
#     private_key = RSA.importKey(f.read())

# with open('data/EDC_Display_pub.pem', 'r') as f:
#     public_key_EDC_Display = RSA.importKey(f.read())

# def decrypt(key,data):
#     decipher = Cipher_PKCS1_v1_5.new(key)
#     return decipher.decrypt(data, None).decode()


# def on_message_print(client, userdata, message):
#     mess =(decrypt(private_key,(message.payload)))
#     # print(mess)
#     mess_temp=mess.split(",")
#     result = hashlib.sha256(mess.encode()) 
#     hash=(result.hexdigest())
#     print(mess+","+hash)
#     mydict={'Sensor':mess_temp[0],'Type':mess_temp[1],'Units':mess_temp[2],'time':mess_temp[3],
#             'Value':mess_temp[4],'Flag':mess_temp[5],'Hash':hash}
    
# topic01 = "IoTD01/encrypted"
# topic02 = "IoTD02/encrypted"
# topic03 = "IoTD03/encrypted"
# topic02 = "EDC_Query_GeneralData01"
# topic03 = "EDC_Query_Column_Data01_01"
# topic04 = "EDC_Query_Column_Data01_02"

# with open('data/IoTD01_pub.pem', 'r') as f:
#     pub_key01 = RSA.importKey(f.read())
# with open('data/IoTD02_pub.pem', 'r') as f:
#     pub_key02 = RSA.importKey(f.read())
# with open('data/IoTD03_pub.pem', 'r') as f:
#     pub_key03 = RSA.importKey(f.read())

# # sub.callback(on_message_print, [topic01,topic02,topic03], hostname=HOST, port=PORT)
