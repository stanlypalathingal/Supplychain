# !/bin/bash

# # Change to the first folder and run the Python script
# cd pharmaceutical/Node_01
# python3  Node_01.py &

# # Change to the second folder and run the Python script
# cd ../../pharmaceutical/Node_Validator
# python3 Node_Validator.py &


# # Change to the second folder and run the Python script
# cd ../../logistics/Node_Validator
# python3 Node_Validator.py &

# # Change to the first folder and run the Python script
# cd ../../logistics/Node_01
# python3 Node_01.py &






# Loop through code1 to code5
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

