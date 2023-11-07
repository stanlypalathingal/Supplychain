from typing import List
import pika
import json
import pymongo
import os
import concurrent.futures
from pathlib import Path
from Crypto.PublicKey import RSA
from Crypto.Hash import SHA256
from Crypto.Signature import pkcs1_15
from collections import namedtuple

with open('config.json') as f:
    config = json.load(f)

BROKER_IP = config['broker_ip']
BROKER_PORT = config['broker_port']
DATABASE_URL = config['database_url']

# Queue names
METADATA_QUEUE = 'metadata_server'
METADATA_REQUEST = 'metadata_request'

Column = namedtuple('Column', ['name', 'type', 'nullable'])
VALID_TYPES = ['string', 'number', 'boolean', 'timestamp']

print("Loading keys...")
keyfiles = os.listdir('keys')
keys = {}
for keyfile in keyfiles:
    with open('keys/' + keyfile, 'r') as f:
        try:
            keys.update({Path(keyfile).stem: RSA.import_key(f.read())})
        except TypeError | ValueError | IndexError:
            print(f"[*] {keyfile} is not a valid RSA key file.")

print(f"Loaded {len(keys)} keys.")

pool = concurrent.futures.ThreadPoolExecutor(max_workers=20)

print("Connecting to broker at {}:{}".format(BROKER_IP, BROKER_PORT))
connection = pika.BlockingConnection(pika.ConnectionParameters(host=BROKER_IP, port=BROKER_PORT))
channel = connection.channel()

channel.queue_declare(queue=METADATA_QUEUE, durable=True)
channel.queue_declare(queue=METADATA_REQUEST, durable=True)

def db_write(system_id, schema):
    client = pymongo.MongoClient(DATABASE_URL)
    db = client[system_id]
    collection = db['schema']
    collection.drop()
    collection.insert_many([column._asdict() for column in schema])
    client.close()

def verify(system_id, signature, message):
    h = SHA256.new()
    h.update(message.encode())
    try:
        pkcs1_15.new(keys[system_id]).verify(h, signature)
        return True
    except (ValueError, TypeError):
        return False

def on_schema(ch, method, properties, body):
    system_id = properties.headers.get('system_id')
    if system_id is None:
        return
    print(f"Received message from {system_id}.")
    message = json.loads(body)
    # Signature is takes the hash of the JSON of the schema and signs it with the private key of the system
    signature = message.get('signature')
    schema = message.get('schema')
    if signature is None:
        return
    if verify(system_id, signature, schema):
        # Parse schema
        new_schema: List[namedtuple] = []
        for column in schema:
            field_name = column.get('name')
            # string, number, boolean, timestamp (milli)
            field_type = column.get('type')
            if field_type not in VALID_TYPES:
                print(f"Message from {system_id} failed verification.")
                return
            field_nullable = column.get('nullable')
            new_schema.append(Column(field_name, field_type, field_nullable))

        # Write to database
        pool.submit(db_write, system_id, new_schema)
    else:
        print(f"Message from {system_id} failed verification.")


# RPC call for getting schema
# Message format: application/json
# Parameters: system_id - string
# Returns: schema - list of namedtuples
# ---------------------------------------------------------------------
# For clients to request schema
# Define `callback_queue` just like a regular message callback as consumers. Process the response there.
# corr_id = str(uuid.uuid4())
# channel.basic_publish(exchange='', routing_key='metadata_request', body=json.dumps({'system_id': 'system1'}), properties=pika.BasicProperties(reply_to=callback_queue, correlation_id=corr_id)
def on_request(ch, method, properties, body):
    message = json.loads(body)
    system_id = message.get('system_id')
    if system_id is None:
        return
    client = pymongo.MongoClient(DATABASE_URL)
    db = client[system_id]
    collection = db['schema']
    schema = collection.find()
    schema = [Column(**column) for column in schema]
    client.close()
    ch.basic_publish(exchange='', routing_key=properties.reply_to, properties=pika.BasicProperties(correlation_id=properties.correlation_id), body=json.dumps(schema))
    ch.basic_ack(delivery_tag=method.delivery_tag)


# May need to change exclusive to false for load balancing reasons
channel.basic_consume(queue=METADATA_QUEUE, on_message_callback=on_schema, auto_ack=True, exclusive=True)
channel.basic_consume(queue=METADATA_REQUEST, on_message_callback=on_request)

print(' [*] Waiting for messages. To exit press CTRL+C')
try:
    channel.start_consuming()
except KeyboardInterrupt:
    channel.stop_consuming()
    connection.close()