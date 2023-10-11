FROM python:3.11-alpine

ADD Node_01.py /
ADD requirements.txt /
ADD data /data

RUN apk add build-base
RUN pip install -r requirements.txt

CMD [ "python", "./Node_01.py" ]