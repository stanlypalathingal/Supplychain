FROM python:3.11-alpine

ADD Node_miner.py /
ADD inbound_oracle_miner.py /
ADD oracle.json /
ADD requirements.txt /
ADD data /data

RUN apk add build-base
RUN pip install -r requirements.txt

CMD [ "python", "./Node_miner.py" ]