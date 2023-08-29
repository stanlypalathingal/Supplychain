#!/bin/bash

pgrep -f Node_Query.py | xargs kill -9
pgrep -f Node_Query_subscribe.py | xargs kill -9
pgrep -f metadata_sub.py | xargs kill -9