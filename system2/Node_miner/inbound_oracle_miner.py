from web3 import Web3, HTTPProvider, IPCProvider, WebsocketProvider
import json as json
import time
# HOST = sys.argv[1]  # for accepting the ip dynamically
HOST='127.0.0.1'
PORT = 1883

# Starting the web3 integration
# Load the abi file
with open('oracle.json') as f:
    abi=json.load(f)
    # print("ABI loaded")

# Load the json file with walle addresses
with open('../config.json') as f:
    config=json.load(f)
# print(config['ip_address'])

# use ganache
w3 = Web3(HTTPProvider(config['ip_address']))
# contract_address= config['contract_address']
# wallet_private_key = config['wallet_private_key']
# wallet_address = config['wallet_address']
# contract = w3.eth.contract(address = contract_address,abi = abi)

# def push_data(x,print_result):
#     # print("Hash    :",x)
#     # nonce =w3.eth.getTransactionCount(wallet_address)
#     nonce =w3.eth.get_transaction_count(wallet_address)
#     # print("nonce ", nonce)
#     txn_dict = contract.functions.set(x).buildTransaction({
#         'chainId':5777,
#         'gas': 140000,
#         'gasPrice':w3.toWei('40','gwei'),
#         'nonce': nonce
#     })
#     # print(txn_dict)

#     # Sign hte transaction Pk
#     signed_txn = w3.eth.account.signTransaction(txn_dict,private_key = wallet_private_key)

#     # the signed transaction then sent to the blockchian
#     result = w3.eth.sendRawTransaction(signed_txn.rawTransaction)

#     # Wait for a receipt
#     tx_receipt = w3.eth.getTransactionReceipt(result)
#     if(print_result == "y"):
#         print("data to added in-chain :         ",x)
#         print("Data added in Chain   :",txn_dict["data"])
#         print("Transaction hash  :", tx_receipt["transactionHash"].hex())  # return the same result as that of the result variable
#         print("block hash        :", tx_receipt["blockHash"].hex())
#         print("Sender      :", tx_receipt["from"])
#         print("Receiver    :", tx_receipt["to"])
#         print("block Number :",tx_receipt["blockNumber"])

#     return txn_dict["data"],tx_receipt["transactionHash"].hex(),tx_receipt["blockNumber"],tx_receipt["blockHash"].hex()
    # count = 0
    # while tx_receipt is None and (count<30):
    #     time.sleep(10)
    #     tx_receipt= w3.eth.getTransactionReceipt(result)
    #     return(tx_receipt)
    # if tx_receipt is None:
    #     tx_receipt ="failed"
    #     return(tx_receipt)

def verification_object(txn_hash,print_result):
    # print(txn_hash)
    try:
        vo_data= w3.eth.get_transaction(txn_hash)
        # print(type(vo_data))
        if(print_result == "y"):
            print("Data added in Chain   :",vo_data["input"].hex())
            print("Transaction hash  :", vo_data["hash"].hex())  # return the same result as that of the result variable
            # print("block hash        :", vo_data["blockHash"].hex())
            # print("block Number :",vo_data["blockNumber"])
        # return vo_data["input"],vo_data["blockHash"].hex(),vo_data["blockNumber"],txn_hash
        return vo_data["input"].hex(),txn_hash

    except:
        print("Transaction hash not found")