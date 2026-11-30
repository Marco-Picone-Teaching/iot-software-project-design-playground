# Architecture Decision Records

[← 03 - Contracts](../03-contracts.md) · [↑ Smart Thermostat](../../README.md) · [04 - Implementation Plan →](../04-implementation-plan.md)

| ADR | Decision | Status | Related |
|---|---|---|---|
| [ADR-0001](ADR-0001-one-thermostat-logic-two-protocol-adapters.md) | One thermostat logic, two protocol adapters | Accepted | FR-01 ... FR-05 |
| [ADR-0002](ADR-0002-mqtt-delivery-guarantees.md) | MQTT delivery guarantees: QoS and retained per message | Accepted | C-01, C-02, C-03 |
| [ADR-0003](ADR-0003-collector-observes-the-coap-thermostat.md) | The collector observes the CoAP thermostats | Accepted (see ADR-0010) | FR-18, C-04, C-05, QR-03 |
| [ADR-0004](ADR-0004-csv-files-and-in-memory-history.md) | Two append-only CSV files and an in-memory history | Superseded by ADR-0009 | FR-06, FR-09, FR-10, FR-12 |
| [ADR-0005](ADR-0005-statistics-computed-by-the-collector.md) | Statistics computed by the collector | Accepted | FR-08, FR-11 |
| [ADR-0006](ADR-0006-senml-for-telemetry-json-for-the-rest.md) | SenML+JSON for telemetry, plain JSON for the rest | Accepted | CON-04, C-01 ... C-13 |
| [ADR-0007](ADR-0007-configuration-in-one-python-class.md) | Configuration in one Python class | Superseded by ADR-0008 | ASM-02 |
| [ADR-0008](ADR-0008-configuration-read-from-a-json-file.md) | Configuration read from a JSON file | Accepted | QR-04 |
| [ADR-0009](ADR-0009-storage-manager-with-a-csv-implementation.md) | A `StorageManager` with a CSV implementation | Accepted | FR-06, FR-09 ... FR-13, QR-02 |
| [ADR-0010](ADR-0010-thermostat-registry-and-coap-observations.md) | A registry of thermostats, with one CoAP observation per registered thermostat | Accepted | FR-16, FR-17, FR-18 |
| [ADR-0011](ADR-0011-thermostat-identity-on-the-command-line.md) | The identity of each thermostat is given on the command line | Accepted | FR-02, FR-14, QR-04 |

A decision that changes is not edited: a new ADR is written, the old one is marked *Superseded* and the two are linked
(ADR-0004 → ADR-0009, ADR-0007 → ADR-0008).
