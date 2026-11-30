# 03 - Contracts

[← 02 - Design](02-design.md) · [↑ Smart Thermostat](../README.md) · [ADRs →](adr/README.md)

For **each protocol** this document has three parts: the **protocol specifications** (the rules shared by all its
messages), the **DTOs** (the logical content of the messages, independent of the encoding) and one section per
message, resource or endpoint (`C-xx`), always with the same structure: summary table, complete example, field table,
invalid input and errors. The formats of the files (`config.json`, CSV) are part of the
[data model](02-design.md#32-files-read-and-written-by-the-system).

## Contents

1. [MQTT](#1-mqtt-mqtt-thermostats--collector-and-mqtt-actuation-clients): C-01 ... C-03
2. [CoAP](#2-coap-coap-thermostats--collector-and-coap-actuation-clients): C-04 ... C-06
3. [HTTP](#3-http-data-collector--manager--other-applications): C-07 ... C-15

| Contract | Protocol | Interface | Producer / server | Consumers / clients |
|---|---|---|---|---|
| [C-01](#13-c-01---telemetry) | MQTT | Telemetry | each MQTT thermostat | Data Collector & Manager |
| [C-02](#14-c-02---actuator-change) | MQTT | Actuator change | each MQTT thermostat | Data Collector & Manager, MQTT actuation clients |
| [C-03](#15-c-03---command) | MQTT | Command | MQTT actuation client | one MQTT thermostat |
| [C-04](#23-c-04---temperature-get-observe) | CoAP | `/temperature` (GET, Observe) | each CoAP thermostat | Data Collector & Manager |
| [C-05](#24-c-05---actuator-get-observe) | CoAP | `/actuator` (GET, Observe) | each CoAP thermostat | Data Collector & Manager, CoAP actuation clients |
| [C-06](#25-c-06---actuator-put) | CoAP | `/actuator` (PUT) | each CoAP thermostat | CoAP actuation client |
| [C-07](#33-c-07---list-the-thermostats) | HTTP | `GET /api/devices` | Data Collector & Manager | users, other applications |
| [C-08](#34-c-08---current-temperature) | HTTP | `GET /api/devices/<id>/temperature/current` | Data Collector & Manager | users, other applications |
| [C-09](#35-c-09---temperature-history) | HTTP | `GET /api/devices/<id>/temperature/history` | Data Collector & Manager | users, other applications |
| [C-10](#36-c-10---current-actuator-state) | HTTP | `GET /api/devices/<id>/actuator/current` | Data Collector & Manager | users, other applications |
| [C-11](#37-c-11---actuator-history) | HTTP | `GET /api/devices/<id>/actuator/history` | Data Collector & Manager | users, other applications |
| [C-12](#38-c-12---latest-statistics) | HTTP | `GET /api/devices/<id>/statistics/latest` | Data Collector & Manager | users, other applications |
| [C-13](#39-c-13---storage-information) | HTTP | `GET /api/storage` | Data Collector & Manager | users, other applications |
| [C-14](#310-c-14---register-a-thermostat) | HTTP | `POST /api/devices` | Data Collector & Manager | operator, other applications |
| [C-15](#311-c-15---remove-a-thermostat) | HTTP | `DELETE /api/devices/<id>` | Data Collector & Manager | operator, other applications |

The shared values written in this document (`localhost:1883`, port `7070`, the periods) are the ones of the default
`config.json` (QR-04). `thermostat-001` (MQTT) and `thermostat-002` (CoAP, on `127.0.0.1:5683`) are examples: any
number of thermostats of each kind can be registered (C-14), each with its own device id and, for CoAP, its own
address.

---

## 1. MQTT (MQTT Thermostats → Collector and MQTT Actuation Clients)

Each MQTT thermostat **pushes** its data on the broker; the collector and the clients subscribe. A client publishes the
commands for one thermostat, and that thermostat subscribes.

### 1.1 Protocol Specifications

| Item | Value |
|---|---|
| Protocol | MQTT 3.1.1, Paho 2.x (callback API version 2) |
| Broker | Mosquitto on `localhost:1883` (`mqtt.host`, `mqtt.port`); no TLS and no authentication (OUT-04, ASM-03) |
| Client identifiers | The device id for a thermostat (e.g., `thermostat-001`), `data-collector`, `actuation-client-<device_id>`; they must be unique on the broker (ASM-02) |
| Session | Clean session |
| Reconnection (QR-03) | The thermostat and the collector connect with `connect_async`: Paho reconnects automatically if the broker restarts. Subscriptions are made in `on_connect`, so they are renewed at every connection |
| Topic namespace | `thermostats/<device_id>/<kind>` (prefix `mqtt.topic_prefix`), `<kind>` = `telemetry`, `actuator` or `command`. The collector subscribes with the single-level wildcard `+` (`thermostats/+/telemetry`, `thermostats/+/actuator`) |
| Content type | Telemetry `application/senml+json`; actuator change and command `application/json`; UTF-8. MQTT 3.1.1 has no content-type field: it is fixed **per topic** by this contract |
| Times | Unix time in seconds (float), UTC |
| Device id | Never inside the JSON messages: it is the second level of the topic. In SenML it is also in the base name, and the two must agree |
| Registration | The collector subscribes to the topics of every thermostat, but accepts only the messages of the thermostats registered as `MQTT` (C-14); the others are logged and discarded (FR-07) |

**Delivery guarantees** ([ADR-0002](adr/ADR-0002-mqtt-delivery-guarantees.md)):

| Message | Contract | QoS | Retained | Reason |
|---|---|---|---|---|
| Telemetry | C-01 | 0 | No | Periodic: a lost sample is replaced by the next one 2 s later |
| Actuator change | C-02 | 1 | Yes | It is a state: a collector or a client that connects later receives the current state at once |
| Command | C-03 | 1 | No | A command must not be lost, but it must not be executed again by a thermostat that reconnects later |

With QoS 1 a message can be delivered twice: a repeated actuator change (same state and timestamp) is recognized by the
collector and saved once (FR-06), a repeated command changes nothing (FR-04). Telemetry published while the collector is
disconnected is lost.

### 1.2 DTOs

The DTOs are the classes of the package `model`. Producers build them and encode them with a codec of the package
`codec`; consumers decode the payload into the same DTO, and invalid payloads raise `ValueError` (logged and discarded).

**`TemperatureMeasurement`** (C-01, and C-04, C-08, C-09): one temperature of one thermostat.

| Field | Type | Unit | Meaning |
|---|---|---|---|
| `device_id` | string | - | Thermostat that measured it |
| `temperature` | float | °C (`Cel`) | Measured temperature, 5.0 .. 35.0 |
| `timestamp` | float | s | Time of the measurement, Unix time |

**`ActuatorChange`** (C-02, and C-05, C-10, C-11): a new state of the actuator.

| Field | Type | Unit | Meaning |
|---|---|---|---|
| `device_id` | string | - | Thermostat whose actuator changed |
| `state` | `ActuatorState` | - | `OFF`, `WARM` or `COLD` |
| `timestamp` | float | s | Time of the change (not of the publication), Unix time |

**`ActuatorState`** used as a command (C-03, and C-06): the requested state, `OFF`, `WARM` or `COLD`.

### 1.3 C-01 - Telemetry

| Item | Value |
|---|---|
| Producer | each MQTT thermostat (`MqttThermostatPublisher`) |
| Consumer | Data Collector & Manager (`MqttCollectorListener`) |
| Topic | `thermostats/<device_id>/telemetry` |
| QoS / retained | 0 / no |
| Content type | `application/senml+json` |
| DTO | `TemperatureMeasurement` |
| Period | 2 s (FR-02) |
| Requirements | FR-02, FR-06, FR-07 |

```
thermostats/thermostat-001/telemetry
[{"bn": "urn:dev:thermostat-001:", "n": "temperature", "u": "Cel", "v": 21.5, "t": 1764410000.0}]
```

| SenML field | Example | Type | Unit | Required | DTO field | Validation |
|---|---|---|---|---|---|---|
| `bn` | `urn:dev:thermostat-001:` | string | - | yes | `device_id` | text between `urn:dev:` and the final `:`; must match the topic |
| `n` | `temperature` | string | - | yes | - | must be `temperature` |
| `u` | `Cel` | string | - | yes | - | must be `Cel` (the SenML unit of degrees Celsius) |
| `v` | `21.5` | number | °C | yes | `temperature` | a number |
| `t` | `1764410000.0` | number | s | yes | `timestamp` | a number, Unix time |

**Invalid input** (not JSON, not an array, missing field, other name or unit, device different from the topic,
thermostat not registered as `MQTT`): the
message is logged and discarded; no row is written (FR-07).

### 1.4 C-02 - Actuator Change

| Item | Value |
|---|---|
| Producer | each MQTT thermostat (`MqttThermostatPublisher`) |
| Consumers | Data Collector & Manager (`MqttCollectorListener`), MQTT actuation client (`MqttActuationClient`) |
| Topic | `thermostats/<device_id>/actuator` |
| QoS / retained | 1 / yes |
| Content type | `application/json` |
| DTO | `ActuatorChange` |
| Trigger | every real change of state (FR-04), and once at start-up (`announce_state`) |
| Requirements | FR-01, FR-04, FR-06, FR-14, FR-15 |

```
thermostats/thermostat-001/actuator     (retained)
{"state": "WARM", "timestamp": 1764410000.0}
```

| Field | Example | Type | Unit | Required | DTO field | Validation |
|---|---|---|---|---|---|---|
| `state` | `WARM` | string | - | yes | `state` | `OFF`, `WARM` or `COLD` |
| `timestamp` | `1764410000.0` | number | s | yes | `timestamp` | a number, Unix time of the change |

**Invalid input** (not JSON, unknown state, missing field, thermostat not registered as `MQTT`): the collector logs
and discards it (FR-07); the client
ignores it.

Because the message is retained, every new subscriber receives the last state at once. After a restart of the
collector the retained state arrives again: it is equal to the last change saved, so it is not saved twice (FR-06,
ADR-0009). If the thermostat
stops, its last state stays on the broker (OUT-08).

### 1.5 C-03 - Command

| Item | Value |
|---|---|
| Producer | MQTT actuation client (`MqttActuationClient`) |
| Consumer | the MQTT thermostat named in the topic (`MqttCommandHandler`) |
| Topic | `thermostats/<device_id>/command` |
| QoS / retained | 1 / no |
| Content type | `application/json` |
| DTO | `ActuatorState` |
| Requirements | FR-04, FR-05, FR-14, FR-15 |

```
thermostats/thermostat-001/command
{"command": "COLD"}
```

| Field | Example | Type | Unit | Required | DTO field | Validation |
|---|---|---|---|---|---|---|
| `command` | `COLD` | string | - | yes | the `ActuatorState` | `OFF`, `WARM` or `COLD`, upper case |

**Invalid input** (not JSON, other values, missing field): logged and discarded by the thermostat; the state does not
change (FR-05).

**Transmission is not execution.** A command has no answer: the client cannot tell whether the thermostat received
it. Execution is confirmed only by the **actuator change** of C-02 with the requested state. After each command the
client waits for that state at most `periods.command_timeout_s` (1 s, QR-01):

| What the client receives within 1 s | What the client shows |
|---|---|
| C-02 with the requested state (or the thermostat was already in that state) | `[confirmed] thermostat-001 is COLD (0.004 s after the command)` |
| Nothing, or another state (thermostat stopped, broker down) | `[warning] thermostat-001 did not confirm COLD within 1.0 s` |

The confirmation is based on the last **known** state: if the thermostat stopped while in the requested state, its
retained state still "confirms" the command (OUT-08).

---

## 2. CoAP (CoAP Thermostats → Collector and CoAP Actuation Clients)

Each CoAP thermostat is a **server**: the collector and the clients **observe** its resources
([ADR-0003](adr/ADR-0003-collector-observes-the-coap-thermostat.md)), and the client sends the commands with `PUT`.

### 2.1 Protocol Specifications

| Item | Value |
|---|---|
| Protocol | CoAP (RFC 7252) over UDP, aiocoap |
| Servers | One per CoAP thermostat, on the address given when it is started (`--host`, `--port`; default `127.0.0.1:5683`) and when it is registered (`uri` of C-14); two thermostats on one computer use two ports; no DTLS (OUT-04) |
| Registration | The collector observes every thermostat registered as `CoAP`, from its registration (within `periods.coap_sync_s`, 1 s) until its removal (see [The Observation of a Registered CoAP Thermostat](02-design.md#72-the-observation-of-a-registered-coap-thermostat) in the design) |
| Resources | `/temperature`, `/actuator` and `/.well-known/core` (resource discovery, link format) |
| Observe (RFC 7641) | `/temperature` and `/actuator` are observable. A restarted server does not know its old observers and does not tell them: the collector considers the observation lost when `/temperature` is silent for `periods.coap_silence_s` (6 s), and starts a new one after `periods.coap_retry_s` (5 s), also when the thermostat is not reachable or an observation ends (see [The Observation of a Registered CoAP Thermostat](02-design.md#72-the-observation-of-a-registered-coap-thermostat) in the design) |
| Content formats | **110** `application/senml+json` for the temperature, **50** `application/json` for the actuator. (In aiocoap, `ContentFormat.SENML` is 112, SenML in CBOR: the code obtains 110 with `ContentFormat.by_media_type("application/senml+json")`) |
| Times | Unix time in seconds (float), UTC |
| Device id | Not in the payload of `/actuator`: it is known from the registered address. In the SenML of `/temperature` it must be the registered device id |

| Response code | Meaning in this system |
|---|---|
| 2.05 Content | GET answered (also the notifications of Observe) |
| 2.04 Changed | PUT command accepted |
| 4.00 Bad Request | PUT body is not a valid command |
| 4.04 Not Found | unknown resource |
| 5.03 Service Unavailable | no data yet (e.g., `/temperature` before the first measurement) |

### 2.2 DTOs

The same DTOs of the MQTT side ([1.2](#12-dtos)): `TemperatureMeasurement` for `/temperature`, `ActuatorChange` for
`/actuator`, `ActuatorState` for the command. The encodings are the same as C-01, C-02 and C-03.

### 2.3 C-04 - `/temperature` (GET, Observe)

| Item | Value |
|---|---|
| Server | each CoAP thermostat (`TemperatureResource`) |
| Clients | Data Collector & Manager (`CoapCollectorObserver`) |
| Method | `GET`, with or without the Observe option |
| Content format | 110 (`application/senml+json`) |
| DTO | `TemperatureMeasurement` |
| Notifications | at every measurement, every 2 s (FR-02) |
| Requirements | FR-02, FR-06, FR-07, QR-03 |

```
GET coap://127.0.0.1:5683/temperature   (observe)
2.05 Content   Content-Format: 110
[{"bn": "urn:dev:thermostat-002:", "n": "temperature", "u": "Cel", "v": 19.5, "t": 1764410000.0}]
```

**Fields and validation:** the same as C-01; the device in the base name must be the one registered with that
address.

**Errors:** before the first measurement the answer is `5.03 Service Unavailable`. An invalid payload is logged and
discarded by the collector (FR-07).

### 2.4 C-05 - `/actuator` (GET, Observe)

| Item | Value |
|---|---|
| Server | each CoAP thermostat (`ActuatorResource`) |
| Clients | Data Collector & Manager (`CoapCollectorObserver`), CoAP actuation client (`CoapActuationClient`) |
| Method | `GET`, with or without the Observe option |
| Content format | 50 (`application/json`) |
| DTO | `ActuatorChange` |
| Notifications | at every real change of state (FR-04) |
| Requirements | FR-01, FR-04, FR-06, FR-14, FR-15 |

```
GET coap://127.0.0.1:5683/actuator   (observe)
2.05 Content   Content-Format: 50
{"state": "OFF", "timestamp": 1764410000.0}
```

**Fields and validation:** the same as C-02.

**Errors:** an invalid payload is logged and discarded by the collector (FR-07) and ignored by the client.

### 2.5 C-06 - `/actuator` (PUT)

| Item | Value |
|---|---|
| Server | each CoAP thermostat (`ActuatorResource`) |
| Client | CoAP actuation client (`CoapActuationClient`) |
| Method | `PUT` |
| Content format | 50 (`application/json`) |
| DTO | `ActuatorState` |
| Requirements | FR-04, FR-05, FR-14, FR-15 |

```
PUT coap://127.0.0.1:5683/actuator   {"command": "WARM"}
2.04 Changed
```

**Fields and validation:** the same as C-03.

| Answer | When |
|---|---|
| `2.04 Changed` | Valid command; also when the state does not change |
| `4.00 Bad Request` | Invalid body (FR-05); the state does not change |

**Transmission is not execution.** `2.04` means that the command was **accepted**, not that the state changed. The new
state is confirmed by the notification of C-05, sent only if the state really changed. The client behaves as for C-03:

| What happens | What the client shows |
|---|---|
| `2.04`, then (within 1 s) the requested state on C-05, or the thermostat was already in that state | `[put] 2.04 Changed`, `[confirmed] thermostat-002 is WARM (0.003 s after the command)` |
| `2.04`, but no notification with the requested state within 1 s | `[warning] thermostat-002 did not confirm WARM within 1.0 s` |
| `4.00` | `[put] 4.00 Bad Request` (no confirmation is waited for) |
| No answer (thermostat not running) | `[error] thermostat-002 not reachable: ...` |

The client does not observe `/actuator` again: after a restart of its thermostat it receives no notification, so
every command that changes the state ends with the warning, which tells the operator to restart the client.

---

## 3. HTTP (Data Collector & Manager → Other Applications)

Other applications **pull** the data when they need them.

### 3.1 Protocol Specifications

| Item | Value |
|---|---|
| Protocol | HTTP/1.1, Flask development server |
| Server | Data Collector & Manager on port `7070` (`collector.http_host`, `collector.http_port`); no authentication (OUT-04) |
| Methods | `GET` to read; `POST` and `DELETE` only to register and remove thermostats (C-14, C-15); no commands (OUT-07) |
| Request body | `POST` has a JSON body (`application/json`; the `Content-Type` header is not checked) |
| Base path | `/api`; `<id>` is the device id of a thermostat |
| Content type | Temperatures in `application/senml+json`, everything else in `application/json`; UTF-8 |
| Times | Unix time in seconds (float), UTC |
| Errors | `404` with body `ErrorDto` for an unknown device, or for data that do not exist yet (FR-13) |
| Restarts | The known thermostats and their last values are saved: after a restart of the collector the API returns them at once; the statistics are missing until the next computation, at most 10 s later (QR-02, [ADR-0009](adr/ADR-0009-storage-manager-with-a-csv-implementation.md)) |
| History | At most `periods.history_size` (10) values, the oldest first |

### 3.2 DTOs

`TemperatureMeasurement` and `ActuatorChange` as in [1.2](#12-dtos). The other DTOs are built by
`CollectorHttpApi` from the data of `DataCollector`:

**`DeviceDto`** (C-07, C-14): a registered thermostat, from `DeviceDescription`.

| Field | Type | Unit | Meaning |
|---|---|---|---|
| `id` | string | - | Device id |
| `protocol` | string | - | Kind of thermostat: `MQTT` or `CoAP` |
| `uri` | string or null | - | Address of a CoAP thermostat, `coap://<host>:<port>`; `null` for MQTT |

**`StatisticsDto`** (C-12): from `TemperatureStatistics`.

| Field | Type | Unit | Meaning |
|---|---|---|---|
| `mean` | number | °C | Mean of the samples, 3 decimals |
| `std_dev` | number | °C | Standard deviation of the samples (`statistics.pstdev`), 3 decimals |
| `unit` | string | - | Always `Cel` |
| `samples` | integer | - | Number of samples used: 1 .. 10 |
| `timestamp` | number | s | Time of the computation, Unix time |

**`StorageDto`** (C-13): one per CSV file, from `StorageInfo`.

| Field | Type | Unit | Meaning |
|---|---|---|---|
| `file` | string | - | File name |
| `size_bytes` | integer | byte | Size of the file |
| `records` | integer | - | Number of rows, header excluded |

**`ErrorDto`** (all the endpoints):

| Field | Type | Meaning |
|---|---|---|
| `error` | string | Readable description of the error |

### 3.3 C-07 - List the Thermostats

| Item | Value |
|---|---|
| Endpoint | `GET /api/devices` |
| Answer | `200`, `application/json`, list of `DeviceDto` of the registered thermostats, sorted by `id` |
| Requirements | FR-13 |

```
GET /api/devices
200 application/json
[{"id": "thermostat-001", "protocol": "MQTT", "uri": null},
 {"id": "thermostat-002", "protocol": "CoAP", "uri": "coap://127.0.0.1:5683"}]
```

**Errors:** none; before the first registration the list is empty (`[]`).

### 3.4 C-08 - Current Temperature

| Item | Value |
|---|---|
| Endpoint | `GET /api/devices/<id>/temperature/current` |
| Answer | `200`, `application/senml+json`, a SenML pack with **one** record: the latest temperature |
| Requirements | FR-09, FR-13 |

```
GET /api/devices/thermostat-001/temperature/current
200 application/senml+json
[{"bn": "urn:dev:thermostat-001:", "n": "temperature", "u": "Cel", "v": 21.68, "t": 1764410004.0}]
```

**Fields:** as C-01.

**Errors:**

```
GET /api/devices/thermostat-999/temperature/current
404 application/json
{"error": "device thermostat-999 not found"}

GET /api/devices/thermostat-002/temperature/current     (thermostat registered, no temperature yet)
404 application/json
{"error": "no temperature available yet for thermostat-002"}
```

### 3.5 C-09 - Temperature History

| Item | Value |
|---|---|
| Endpoint | `GET /api/devices/<id>/temperature/history` |
| Answer | `200`, `application/senml+json`, a SenML pack with the **last 10** temperatures, oldest first |
| Requirements | FR-09, FR-13 |

```
GET /api/devices/thermostat-001/temperature/history
200 application/senml+json
[{"bn": "urn:dev:thermostat-001:", "n": "temperature", "u": "Cel", "v": 20.68, "t": 1764410000.0},
 {"n": "temperature", "u": "Cel", "v": 21.18, "t": 1764410002.0},
 {"n": "temperature", "u": "Cel", "v": 21.68, "t": 1764410004.0}]
```

**Fields:** as C-01. In a pack with several records the base name `bn` is written only in the **first** record and
applies to the following ones (RFC 8428); every record has its own `n`, `u`, `v` and `t`.

**Errors:** as C-08.

### 3.6 C-10 - Current Actuator State

| Item | Value |
|---|---|
| Endpoint | `GET /api/devices/<id>/actuator/current` |
| Answer | `200`, `application/json`, the latest `ActuatorChange` as `{"state", "timestamp"}` |
| Requirements | FR-10, FR-13 |

```
GET /api/devices/thermostat-002/actuator/current
200 application/json
{"state": "COLD", "timestamp": 1764410014.0}
```

**Fields:** as C-02.

**Errors:** `404` for an unknown device (as C-08), or `{"error": "no actuator state available yet for <id>"}`.

### 3.7 C-11 - Actuator History

| Item | Value |
|---|---|
| Endpoint | `GET /api/devices/<id>/actuator/history` |
| Answer | `200`, `application/json`, list of the **last 10** `ActuatorChange`, oldest first |
| Requirements | FR-10, FR-13 |

```
GET /api/devices/thermostat-002/actuator/history
200 application/json
[{"state": "OFF", "timestamp": 1764410000.0}, {"state": "COLD", "timestamp": 1764410014.0}]
```

**Fields:** as C-02.

**Errors:** as C-10.

### 3.8 C-12 - Latest Statistics

| Item | Value |
|---|---|
| Endpoint | `GET /api/devices/<id>/statistics/latest` |
| Answer | `200`, `application/json`, `StatisticsDto` |
| Requirements | FR-08, FR-11, FR-13 |

```
GET /api/devices/thermostat-001/statistics/latest
200 application/json
{"mean": 21.568, "std_dev": 1.255, "unit": "Cel", "samples": 10, "timestamp": 1764410020.0}
```

**Fields:** see `StatisticsDto` in [3.2](#32-dtos).

**Errors:** `404` for an unknown device (as C-08), or before the first computation (less than 10 s after the first
temperature):

```
GET /api/devices/thermostat-002/statistics/latest
404 application/json
{"error": "no statistics available yet for thermostat-002"}
```

### 3.9 C-13 - Storage Information

| Item | Value |
|---|---|
| Endpoint | `GET /api/storage` |
| Answer | `200`, `application/json`, an object with one `StorageDto` per file, keys `devices`, `telemetry` and `actuator` |
| Requirements | FR-12, QR-02 |

```
GET /api/storage
200 application/json
{"devices": {"file": "devices.csv", "size_bytes": 62, "records": 2},
 "telemetry": {"file": "telemetry.csv", "size_bytes": 1117, "records": 27},
 "actuator": {"file": "actuator.csv", "size_bytes": 181, "records": 4}}
```

**Fields:** see `StorageDto` in [3.2](#32-dtos). The record counts continue from the rows already in the files when
the collector starts (QR-02).

**Errors:** none.


### 3.10 C-14 - Register a Thermostat

| Item | Value |
|---|---|
| Endpoint | `POST /api/devices` |
| Request body | `DeviceDto` (`application/json`) |
| Answer | `201`, `application/json`, the registered `DeviceDto`; header `Location: /api/devices/<id>` |
| Requirements | FR-16, FR-18, QR-02 |

```
POST /api/devices
{"id": "thermostat-004", "protocol": "CoAP", "uri": "coap://127.0.0.1:5684"}
201 application/json   Location: /api/devices/thermostat-004
{"id": "thermostat-004", "protocol": "CoAP", "uri": "coap://127.0.0.1:5684"}

POST /api/devices
{"id": "thermostat-003", "protocol": "MQTT"}
201 application/json   Location: /api/devices/thermostat-003
{"id": "thermostat-003", "protocol": "MQTT", "uri": null}
```

| Field | Example | Type | Required | Validation |
|---|---|---|---|---|
| `id` | `thermostat-004` | string | yes | 1 .. 64 letters, digits, `-` or `_` (it becomes an MQTT topic level) |
| `protocol` | `CoAP` | string | yes | `MQTT` or `CoAP` |
| `uri` | `coap://127.0.0.1:5684` | string | for `CoAP` only | `coap://<host>[:<port>]`, no path; the port is `5683` if omitted, and the answer always contains it. Absent or `null` for `MQTT` |

The registration is saved in `devices.csv` before the answer (QR-02). The data of the thermostat are accepted from
the answer on; a CoAP thermostat is observed within 1 s. If the same device id was registered before and then removed,
its saved data are returned again (FR-17).

**Errors:**

```
POST /api/devices   {"id": "thermostat-004", "protocol": "CoAP", "uri": "coap://127.0.0.1:5684"}   (again)
409 application/json
{"error": "thermostat thermostat-004 is already registered"}

POST /api/devices   {"id": "thermostat-005", "protocol": "CoAP"}
400 application/json
{"error": "invalid thermostat: a CoAP thermostat needs a uri, e.g. coap://127.0.0.1:5683"}

POST /api/devices   (the registration cannot be written to devices.csv)
500 application/json
{"error": "the registration of thermostat-005 could not be saved"}
```

`400` is also the answer for a body that is not a JSON object, an invalid `id`, an unknown `protocol`, or a `uri` for
an MQTT thermostat. To change the address of a thermostat, it is removed (C-15) and registered again.

### 3.11 C-15 - Remove a Thermostat

| Item | Value |
|---|---|
| Endpoint | `DELETE /api/devices/<id>` |
| Answer | `204`, no body |
| Requirements | FR-17, FR-18 |

```
DELETE /api/devices/thermostat-003
204
```

From the answer on, the messages of the thermostat are discarded (FR-07) and its data are no longer returned (`404`);
a CoAP thermostat is no longer observed (within 1 s). The data already saved in the CSV files are not deleted
(OUT-09).

**Errors:**

```
DELETE /api/devices/thermostat-999
404 application/json
{"error": "device thermostat-999 not found"}
```

`500` with `{"error": "the removal of <id> could not be saved"}` if `devices.csv` cannot be written; the thermostat
stays registered.

---

[← 02 - Design](02-design.md) · [↑ Smart Thermostat](../README.md) · [ADRs →](adr/README.md)
