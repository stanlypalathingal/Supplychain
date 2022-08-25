import pandas as pd
import time
from pymongo import MongoClient
# Mongodb connection
# client = MongoClient(HOST, 27017) # monog 
client = MongoClient('localhost', 27017)
DisplayDB = client["Pharmaceutical"]     #mongo Database
DisplayData = DisplayDB["Pharmaceutical_data"] # mongo table

x = input("Number of records    : ")
start=time.time()
y=(DisplayData.find({}).limit(int(x)))
df=pd.DataFrame(y)
df.drop(["on_chain_data","Txn_hash","block_hash","block_no","_id"],axis=1,inplace=True)
end = time.time()
df.to_csv("123.csv",mode="a+",index=False)
print(df)
print(end-start)