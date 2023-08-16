import pandas as pd
import json
import pika

import sys
sys.path.insert(0,'..')
from common_functions import encrypt,sign


with open('../common_things.json') as f:
    broker=json.load(f)
host_global = broker["host_global"]
system = broker["system"]
port = 5672

#pycryptodome for cryptography
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5
from Crypto.Signature import pkcs1_15
from Crypto.Hash import SHA1
from cryptography.fernet import Fernet

# # Encryption and Decryption
# def encrypt(key,data):
#     cipher = Cipher_PKCS1_v1_5.new(key)
#     return cipher.encrypt(data.encode())

# # Signature and verification 
# def sign(pvt,message):
#     digest = SHA1.new()
#     digest.update(message.encode())
#     signer = pkcs1_15.new(pvt)
#     signature = signer.sign(digest)
#     return signature

# uses
with open('data/Node_verifier_pvt.pem', 'r') as f:
    private_key = RSA.importKey(f.read())

with open('data/Node_Query_pub.pem', 'r') as f:
    Node_Query_pub = RSA.importKey(f.read())

def publishResult(message,queue,host):
    connection = pika.BlockingConnection(pika.ConnectionParameters(host))
    channel = connection.channel()
    channel.queue_declare(queue=queue)
    channel.basic_publish(exchange='', routing_key=queue, body=message)
    connection.close()

metadata = json.load(open("data/updated_metafile.json"))
byteFile= bytes(json.dumps(metadata),"utf-8")
symKey=Fernet.generate_key() # generate symmetric key
hex1=symKey.hex()
    # print(symKey)
f=Fernet(symKey)
fileToSend = f.encrypt(byteFile)
cipher_text = encrypt(Node_Query_pub,hex1)
signature = sign(private_key,hex1)

# cipher_text=encrypt(Node_Query_pub,json.dumps(dataset_metadata))    
# signature = sign(private_key,json.dumps(dataset_metadata))
publishResult(cipher_text+b'signature'+signature,"metadata_update_file_symKey_"+system,host_global)

# publishResult(cipher_text+b'signature'+signature,topic1,destinationIp)
publishResult(fileToSend,"metadata_update_file_"+system,host_global)
print("Metadata sent to the broker for "+system)