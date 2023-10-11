FROM python:3.11-alpine

ADD __init__.py /
ADD metadata_creation.py /
ADD Node_verifier_subscribe.py /
ADD metadata_publisher.py /
ADD requirements.txt /
ADD data /data

RUN apk add build-base
RUN pip install -r requirements.txt

CMD [ "python", "./Node_verifier_subscribe.py" ]