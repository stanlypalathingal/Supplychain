  python Packages Required

  ```
python3 -m pip install paho-mqtt
python3 -m pip install pymongo
  ```

To work it in differnt system configure the mqtt_ip.json in the three folders. the file contains the differnt ip addresses
1. Node_Query
2. System1 (pharmaceutical)
3. System2 (logistics)

Need to start a Ganache which acts as a blockchain. Get teh walletID and private key and palce in the config.json file along with smart contract address

Currently they are to be started as different services. 

Condider the following operations 

1. Adding data.

Open the system1 and open the folder "Node_01" and start.
```
python3 Node_01.py
```
Open "Node_validator" and start. It connect to the blockchain
```
python3 Node_Validator.py
```
Open "Node_CADS" and start. It acts as the Cloud Authnticated Data Structures (CADS)
```
python3 Node_CADS.py
```

"Node_01" is the data owner which send data to "Node_validator" which acts a a full node of blockchain and store the information in the blockcahin. "Node_validator" also send the data to the "Node_CADS"


__DO the same in the system2 to get the data__ 

2. Simple verification 

If you have the the data, then you to start three entites. From "Node_Query" start
```
python3 Node_Query.py
```
From both system1 and system2 open 
Open "Node_CADS" and start. Open "Node_verifier" and start
```
python3 Node_CADS.py
```
```
python3 Node_verifier_subscribe.py
```
All the commands must be opened in separate terminals 

The inputs for the the query must be entered in the __Node_Query__ portal/terminal