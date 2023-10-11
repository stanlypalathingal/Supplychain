FROM python:3.11-alpine

ADD Node_CADS.py /
ADD requirements.txt /
ADD data /data

RUN apk add build-base
RUN pip install -r requirements.txt

CMD [ "python", "./Node_CADS.py" ]