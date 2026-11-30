# ADR-0006 - SenML+JSON for Telemetry, Plain JSON for the Rest

- Status: Accepted
- Date: 2026-11-30
- Related: CON-04, C-01 ... C-13

## Context
CON-04 requires SenML+JSON for the telemetry. The system has other kinds of data: commands, actuator changes,
statistics, storage information, errors. The HTTP API also returns **lists** of temperatures.

## Alternatives
1. SenML for everything (commands and states as SenML records with `vs`, string values).
2. SenML+JSON only for the temperatures; plain JSON objects for everything else.
3. Plain JSON for everything, SenML only on MQTT.

## Decision
Option 2. The temperatures are telemetry and use SenML+JSON everywhere (MQTT, CoAP and HTTP), with unit `Cel` and the
device in the base name `urn:dev:<device_id>:`. A list of temperatures is one SenML pack with one record per value,
the base name only in the first record. Commands, actuator changes and statistics are not measurements of a sensor:
small JSON objects (`{"command": "WARM"}`, `{"state": "WARM", "timestamp": ...}`) are simpler to read and to validate.

## Consequences
+ One codec (`SenmlTemperatureCodec`) for all the telemetry of the system; any SenML-aware tool can read it.
+ Commands and states stay easy to type by hand (e.g., with `aiocoap-client` or `mosquitto_pub`).
- Two formats to document and validate (two codecs).
- The device id is not inside the JSON messages: it must come from the topic, the CoAP address or the URL.
