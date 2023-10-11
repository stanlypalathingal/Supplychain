FROM python:3.11-alpine

ADD Node_Validator.py /
ADD inbound_oracle_validator.py /
ADD oracle.json /
ADD requirements.txt /
ADD data /data

RUN apk add build-base
RUN pip install -r requirements.txt

CMD [ "python", "./Node_validator.py" ]