#!/bin/bash

# Change to the first folder and run the Python script
cd /pharmaceutical/Node_verifier
python3 Node_verifier_subscribe.py &

# Change to the second folder and run the Python script
cd /pharmaceutical/Node_CADS
python3 Node_CADS.py &

# Change to the third folder and run the Python script
cd pharmaceutical/Node_miner
python3 Node_miner.py &