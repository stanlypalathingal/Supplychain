FROM python:3.9-alpine

ADD Node_01.py /
ADD requirements.txt /
ADD pharmaceutical.csv /
ADD data /data

RUN apk add build-base
RUN pip install -r requirements.txt

CMD [ "python", "./Node_01.py" ]