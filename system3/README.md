# Building instructions

## Prerequisites

* Docker
* Docker compose

## Build

```bash
cd $PROJECT_ROOT/system3
docker-compose build
```

## Configuration

Configuration is done at `common_things.json`. It contains the following fields:

* `host_local`: The host for the local RabbitMQ broker. If you are running this in Docker, use `rabbitmq-local`
* `host_global`: The host for the global RabbitMQ broker. This instance should be hosted outside of the current stack
* `mongo`: The host for the MongoDB instance. If you are running this in Docker, use `mongo`
* `system`: Label for the system
* `print_result`: Whether to print the result to the console. `y` or `n`

For the validator, you'll need to edit `config.json` as well. It contains the following fields:

* `contract_address`: The address of the contract. This can be hardcoded
* `wallet_private_key`: The private key of the wallet. This will be available after ganache is started
* `wallet_address`: The address of the wallet. This will be available after ganache is started
* `ip_address`: The IP address of the system. This is used to connect to the local ganache instance. If you are running this in Docker, use `http://ganache:8545`
* `chain_id`: The chain ID of the local ganache instance. This should be `1337`

## Start up

1. Start the local ganache instance

```bash
cd $PROJECT_ROOT/system3
docker-compose up -f docker-compose.ganache.yml -d
```

2. Copy one of the private key and its respective address to `config.json`
3. Start the rest of the services

```bash
cd $PROJECT_ROOT/system3
docker-compose up -d
```