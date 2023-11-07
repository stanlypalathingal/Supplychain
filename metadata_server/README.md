# Metdata server

Handles and stores all database schema from all contractors and sub-contractors.

## Requirements for contractors

* All contractors must prepare a schema and submit it to the metadata server via the global broker
* Queue name: `metadata_server`
* This schema must be signed and sent to the global broker in a format like so
    * `{"schema": <schema>, "signature": <signature>}`
    * The signature must be a base64 encoded string of the SHA256 hash of the schema
    * The signature must be signed with the contractor's private key
    * The header of the message must contain the following
        * `system_id: <system_id>`
        * Where `system_id` is the ID of the contractor's system
* The schema must be in a JSON array
    * Each item contains a JSON object with the following fields
        * `name`: The name of the field
        * `type`: The type of the field
            * Data types are limited to `string`, `number`, `boolean`, `timestamp`
            * `timestamp` is a unix timestamp in milliseconds
            * `number` is a floating point number
        * `nullable`: Whether the field can be null or not

## Requesting metadata

* Use queue `metadata_request`
* In the message body, use `{"system_id": <system_id>}`
* Your client must prepare a callback function for this RPC call