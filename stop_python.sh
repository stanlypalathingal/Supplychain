#!/bin/bash

# Stop the RabbitMQ subscribers by script name
pkill -f Node_verifier_subscribe.py
pkill -f Node_CADS.py
pkill -f Node_miner.py
pkill -f Node_01.py
pkill -f Ndde_Validator.py
pkill -f Node_Query.py
pkill -f Node_Query_subscribe.py
pkill -f metadata_sub.py

# brew services restart mosquitto
brew services restart rabbitmq
brew services restart mongodb-community

echo "All nodes stopped"

