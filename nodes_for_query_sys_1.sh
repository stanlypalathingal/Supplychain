#!/bin/bash


# # Change to the first folder and run the Python script
# cd pharmaceutical/Node_verifier/
# python3 Node_verifier_subscribe.py &

# # Change to the second folder and run the Python script
# cd ../../pharmaceutical/Node_CADS/
# python3 Node_CADS.py &

# # Change to the third folder and run the Python script
# cd ../../pharmaceutical/Node_miner/
# python3 Node_miner.py &

# # Change to the fourth folder and run the Python script
# cd ../../logistics/Node_verifier/
# python3 Node_verifier_subscribe.py &

# # Change to the fifth folder and run the Python script
# cd ../../logistics/Node_CADS/
# python3 Node_CADS.py &

# # Change to the sixth folder and run the Python script
# cd ../../logistics/Node_miner/
# python3 Node_miner.py &

# # Go back to the original directory
# cd ../..



# Loop through code1 to code5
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