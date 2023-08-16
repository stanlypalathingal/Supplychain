import Crypto
from Crypto.PublicKey import RSA
from Crypto import Random
import base64

def rsakeys():  
     length=2048  
     privatekey = RSA.generate(length, Random.new().read)  
     publickey = privatekey.publickey()  
     return privatekey, publickey

#create and save keys
private_key,public_key=rsakeys() #generating keys

with open('Logi_Node_miner_1_pvt.pem', 'wb') as f:
        f.write(private_key.exportKey('PEM'))
        
with open('Logi_Node_miner_1_pub.pem', 'wb') as f:
        f.write(public_key.exportKey('PEM'))

