# !/bin/bash


# If there are more systems or less, adjust the number in the for loop
# This start two nodes of all the systems
#    1. Open the node for sending data to validator
#    2. Open the node for validating the data
# one need to start the node of CADS as well to store the data.
# If the purpose is only to query, then this is not required to start
# Loop through system folders and run the Python scripts
for i in {1..4}; do
    dir="system$i"
    # echo "processing $dir/Node_01/"
    cd $dir/Node_01/
    # cd Node_01
    python3  Node_01.py &
    echo "processing at  $(pwd)"

    # Change to the second folder and run the Python script
    cd ../../$dir/Node_Validator/
    echo "processing at  $(pwd)"
    python3 Node_Validator.py &
    cd ..
    cd ..
done

