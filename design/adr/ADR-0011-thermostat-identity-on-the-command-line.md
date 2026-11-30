# ADR-0011 - The Identity of Each Thermostat Is Given on the Command Line

- Status: Accepted
- Date: 2026-11-30
- Related: FR-02, FR-14, QR-04, ASM-02, ADR-0008

## Context
`config.json` ([ADR-0008](ADR-0008-configuration-read-from-a-json-file.md)) had one device id for the MQTT thermostat
and one id and address for the CoAP thermostat: the system could run exactly one thermostat of each kind. With any
number of thermostats, every thermostat process needs its own id, and every CoAP thermostat its own address (two
servers cannot share a port on the same computer). The actuation clients must know which thermostat to command.

## Alternatives
1. A list of thermostats in `config.json`, and each process told which entry it is.
2. One configuration file per thermostat.
3. Command-line arguments: `--id` for every thermostat and client, `--host` and `--port` for a CoAP thermostat,
   `--uri` for a CoAP client; `config.json` keeps only the values shared by the whole system.

## Decision
Option 3. Starting one more thermostat is one more command, with no file to edit. A list in `config.json` (option 1)
would duplicate the registry of the collector ([ADR-0010](ADR-0010-thermostat-registry-and-coap-observations.md)),
which is the only list of the thermostats in use; one file per thermostat (option 2) is heavy for one or two values.
The path of the configuration file becomes an option too (`--config`).

## Consequences
+ Any number of thermostats on one computer: the CoAP ones on different ports.
+ `config.json` describes the system, not its devices.
- The id given to a thermostat and the one used to register it must match (ASM-02): nothing checks it, except that
  the data of a wrong id are discarded.
- The commands to start the thermostats are longer (see the README).
