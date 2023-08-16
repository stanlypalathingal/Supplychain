#!/bin/bash


# If there are more systems or less, adjust the number in the for loop
# This start three nodes of all the systems
#    1. Starts the CADS node of all the systems
#    2. Starts verifier nodes of all the systems
#    3. Starts miner nodes of all the systems for getting the blockcahin data

# If the purpose is only to query, then this is only enough
# Loop through system folders and run the Python scripts

for i in {1..4}; do
    dir="system$i"
    cd $dir/Node_verifier/
    python3  Node_verifier_subscribe.py &

    # Change to the second folder and run the Python script
    cd ../Node_CADS
    python3 Node_CADS.py &

    # Change to the third folder and run the Python script
    cd ../Node_miner
    python3 Node_miner.py &

    cd ..
    cd ..
done