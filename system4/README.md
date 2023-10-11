# Building instructions

## Prerequisites

* Docker
* Docker compose

## Build

```bash
cd $PROJECT_ROOT/system1
docker-compose build
```

## Configuration

Configuration is done at `common_things.json`. It contains the following fields:

* `host_local`: The host for the local RabbitMQ broker. If you are running this in Docker, use `rabbitmq-local`
* `host_global`: The host for the global RabbitMQ broker. This instance should be hosted outside of the current stack
* `system`: Label for the system
* `print_result`: Whether to print the result to the console. `y` or `n`