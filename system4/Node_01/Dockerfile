FROM python:3.9-alpine

ADD Node_01.py /
ADD requirements.txt /
ADD data /data
ADD retailer_2.csv /

RUN apk add build-base
RUN pip install -r requirements.txt

CMD [ "python", "./Node_01.py" ]