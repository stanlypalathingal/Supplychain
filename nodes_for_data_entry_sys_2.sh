#!/bin/bash

# Change to the first folder and run the Python script
cd /logistics/Logi_Node_01
python3 Node_01.py &

# Change to the second folder and run the Python script
cd /logistics/Logi_Node_Validator
python3 Node_Validator.py &

