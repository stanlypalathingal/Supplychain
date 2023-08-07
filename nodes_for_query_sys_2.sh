#!/bin/bash

# Change to the first folder and run the Python script
cd /logistics/Logi_Node_verifier
python3 Node_verifier_subscribe.py &

# Change to the second folder and run the Python script
cd /logistics/Logi_Cloud_ADS
python3 Cloud_ADS.py &

# Change to the third folder and run the Python script
cd logistics/Logi_Node_miner
python3 Node_miner.py &