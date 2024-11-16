
THe findings are published in Verifiable Querying Framework for Multi-Blockchain Applications

https://doi.org/10.1109/ICBC59979.2024.10634455



python Packages Required

  ```
python3 -m pip install pika==1.3.0
python3 -m pip install pycryptodome==3.15.0
python3 -m pip install pandas==1.3.4    #use the specific version only if pandas thows any error
python3 -m pip install numpy==1.26.4    #use the specific version only if pandas thows any error
python3 -m pip install fernet
python3 -m pip install cryptography==3.4.8
python3 -m pip install pymongo

  ```

Arrange the  RabbitMQ configuraitons in one file - common_things.json. It assumes that there are at least two brokers
1. Global broker - It is used to communicate wtih the query node (query layer)
2. Local broker - It is used to communicated within the systems. Each system can have their local broker.

common_things.json also contain a key called system, whcih is the name of the file. It must be named as **system+number**. For example **system1**, **system2** etc.
This naming helps to make hte system to act and scale easily.

All the funcitosn are written to get information from here and hence can scale easily.

Need to start a Ganache which acts as a blockchain. Get the walletID and private key and palce in the config.json file along with smart contract address

Each system can have 3 operaitons 
1. System for fetching data (Query layer)
2. Sending data to blockchain and CADS
3. system for querying the information of individual systems

## **Starting the Query layer**

open the node_query and start
```
python3 Node_Query.py
```
It will start the processes for querying, metadata engine, and other related processes.

## **Sending data to blockchain and CADS**

This is meant to send data from data owners to blockchain (validaters). The file is an executable shell program. Change the number depending on the number of systems.
```
./nodes_for_data_entry_sys.sh
``` 
This does not start the CADS whcih is needed for storing data. Hence the third process is also important

## **system for querying the information of individual systems**
This start the nodes of CADS, verifier and miner of the systems.  The file is an executable shell program. Change the number depending on the number of systems.
```
./nodes_for_query_sys.sh
```

## **To stop the processes **

To stop all the processes and restart the RabitMQ to clear the ques execute the following one
```
./stop_python.sh
```
