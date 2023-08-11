#!/bin/bash

# Change to the first folder and run the Python script
cd pharmaceutical/Node_01
python3  Node_01.py &

# Change to the second folder and run the Python script
cd ../../pharmaceutical/Node_Validator
python3 Node_Validator.py &


# Change to the second folder and run the Python script
cd ../../logistics/Node_Validator
python3 Node_Validator.py &

# Change to the first folder and run the Python script
cd ../../logistics/Node_01
python3 Node_01.py &