# 06 - Contracts

[← 05 - Data Model](05-data-model.md) · [↑ Smart Thermostat](../../README.md) · [07 - Software Design →](07-software-design.md)

A **contract** fixes one exchange between two components of [ARCH.2](04-architecture.md#2-components) exactly: where it goes (topic, resource,
endpoint), what it contains, which values are valid, and what happens when they are not. Both sides are written
against the contract, so they can be developed and tested separately.

The document has four parts:

1. [Encoding of the Data](#1-encoding-of-the-data): how the entities of the [data model](05-data-model.md) are written in a message;
2. [MQTT Thermostat](#2-mqtt-thermostat): contracts C-01, C-02, C-03;
3. [CoAP Thermostat](#3-coap-thermostat): contracts C-04, C-05, C-06;
4. [HTTP Interface of the Collector](#4-http-interface-of-the-collector): contracts C-07, C-08, C-09, C-10, C-11, C-12, C-13, C-14, C-15.

Each of the last three starts with its contracts, then gives the rules of the protocol, the exchanges of the scenario
of [ARCH.3](04-architecture.md#3-main-scenarios) written exactly, and one section for each contract.

In the examples, `thermostat-001` is an MQTT thermostat and `thermostat-002` a CoAP thermostat at
`coap://127.0.0.1:5683`. Addresses and ports are the default values of the settings ([ADR-0008](adr/ADR-0008.md)).

## 1. Encoding of the Data

How each entity of [DM.1](05-data-model.md#1-entities) is written in a message ([ADR-0007](adr/ADR-0007.md)): a temperature in SenML+JSON, everything else in small
JSON objects. The meaning of the fields is in [DM.1.2](05-data-model.md#12-data-dictionary); here only the encoding and the validation. The `device_id` is
**never** inside a JSON object: it comes from the topic, from the address of the CoAP thermostat or from the URL.

### 1.1 Temperature

A SenML+JSON pack (`application/senml+json`, RFC 8428) with one record:

```json
[{"bn": "urn:dev:thermostat-001:", "n": "temperature", "u": "Cel", "v": 21.5, "t": 1764410000.0}]
```

| Field | Data model field | Validation |
|---|---|---|
| `bn` | `device_id`, as `urn:dev:<device_id>:` | Must be the thermostat that sent it |
| `n` | — | `temperature` |
| `u` | — | `Cel`, the SenML unit of degrees Celsius |
| `v` | `temperature` | A number |
| `t` | `timestamp` | A number |

A **list** of temperatures is one pack with one record for each temperature, the oldest first. The base name is
written only in the **first** record, and applies to the following ones (RFC 8428):

```json
[{"bn": "urn:dev:thermostat-001:", "n": "temperature", "u": "Cel", "v": 20.68, "t": 1764410000.0},
 {"n": "temperature", "u": "Cel", "v": 21.18, "t": 1764410002.0}]
```

### 1.2 Actuator Status

```json
{"state": "WARM", "timestamp": 1764410000.0}
```

| Field | Data model field | Validation |
|---|---|---|
| `state` | `state` | `OFF`, `WARM` or `COLD` |
| `timestamp` | `timestamp` | A number |

### 1.3 Command

```json
{"command": "COLD"}
```

| Field | Data model field | Validation |
|---|---|---|
| `command` | the requested `state` | `OFF`, `WARM` or `COLD`, upper case |

### 1.4 Thermostat

```json
{"id": "thermostat-002", "protocol": "CoAP", "uri": "coap://127.0.0.1:5683"}
```

| Field | Data model field | Validation |
|---|---|---|
| `id` | `device_id` | 1 to 64 letters, digits, `-` or `_`: it becomes a level of an MQTT topic |
| `protocol` | `protocol` | `MQTT` or `CoAP` |
| `uri` | `uri` | For `CoAP` only: `coap://<host>[:<port>]`, no path; port `5683` if omitted. Absent or `null` for `MQTT` |

### 1.5 Temperature Statistics

```json
{"mean": 21.568, "std_dev": 1.255, "unit": "Cel", "samples": 10, "timestamp": 1764410020.0}
```

| Field | Data model field |
|---|---|
| `mean` | `mean` |
| `std_dev` | `std_dev` |
| `unit` | — : always `Cel` |
| `samples` | `sample_count` |
| `timestamp` | `timestamp` |

### 1.6 Error

Not data of the domain: the answer of the HTTP interface when a request fails.

```json
{"error": "device thermostat-999 not found"}
```

| Field | Meaning |
|---|---|
| `error` | A readable description of the error, naming what was wrong |

## 2. MQTT Thermostat

| Contract | Exchange | From | To |
|---|---|---|---|
| [C-01](#23-c-01---temperature) | Temperature | MQTT thermostat | Data collector |
| [C-02](#24-c-02---actuator-status) | Actuator status | MQTT thermostat | Data collector, MQTT command tool |
| [C-03](#25-c-03---command) | Command | MQTT command tool | MQTT thermostat |

### 2.1 Rules

| Item | Value |
|---|---|
| Protocol | MQTT 3.1.1 |
| Broker | The MQTT broker of the company, `localhost:1883` by default; no TLS, no authentication (OUT-03, ASM-03) |
| Topics | `thermostats/<id>/<kind>`, with `<kind>` = `telemetry`, `actuator` or `command`. The collector subscribes to all the thermostats with the wildcard `+` |
| Client identifiers | `<id>` for a thermostat, `data-collector`, `command-tool-<id>`: unique on the broker (ASM-02) |
| Content | Fixed **by topic**, since MQTT 3.1.1 has no content type: temperature in SenML+JSON, the rest in JSON, UTF-8 |
| Delivery ([ADR-0003](adr/ADR-0003.md)) | Temperature QoS 0, not retained; actuator status QoS 1, **retained**; command QoS 1, not retained |
| Reconnection | The thermostats, the collector and the command tools reconnect by themselves when the broker comes back, and subscribe again at every connection (QR-03) |
| Registration | The collector accepts only the messages of the thermostats registered as `MQTT` (C-14); the others are logged and discarded (FR-13) |

### 2.2 Exchanges

The scenario of [ARCH.3.1](04-architecture.md#31-mqtt-thermostat), with the exact messages.

```mermaid
sequenceDiagram
    participant DC as Data collector
    participant B as MQTT broker
    participant T as thermostat-001
    participant CT as MQTT command tool

    DC->>B: SUBSCRIBE thermostats/+/telemetry, thermostats/+/actuator
    T->>B: PUBLISH thermostats/thermostat-001/actuator, QoS 1, retained<br/>{"state": "OFF", "timestamp": 1764410000.0}
    B->>DC: actuator status
    loop every 2 s
        T->>B: PUBLISH thermostats/thermostat-001/telemetry, QoS 0<br/>[{"bn": "urn:dev:thermostat-001:", ..., "v": 21.5}]
        B->>DC: temperature
    end
    CT->>B: SUBSCRIBE thermostats/thermostat-001/actuator
    B-->>CT: {"state": "OFF", ...} (retained)
    CT->>B: PUBLISH thermostats/thermostat-001/command, QoS 1<br/>{"command": "WARM"}
    B->>T: {"command": "WARM"}
    T->>B: PUBLISH thermostats/thermostat-001/actuator, QoS 1, retained<br/>{"state": "WARM", "timestamp": 1764410008.0}
    B->>DC: actuator status
    B->>CT: actuator status
```

### 2.3 C-01 - Temperature

| Item | Value |
|---|---|
| Topic | `thermostats/<id>/telemetry` |
| Publisher → subscribers | Each MQTT thermostat → Data collector |
| QoS, retained | 0, no |
| Content | Temperature ([CTR.1.1](#11-temperature)) |
| When | Every 2 s |
| Requirements | FR-02, FR-11, FR-13 |

**Invalid message** (not a valid temperature, base name different from the topic, thermostat not registered as
`MQTT`): logged and discarded by the collector, nothing is saved.

### 2.4 C-02 - Actuator Status

| Item | Value |
|---|---|
| Topic | `thermostats/<id>/actuator` |
| Publisher → subscribers | Each MQTT thermostat → Data collector, MQTT command tool |
| QoS, retained | 1, **yes** |
| Content | Actuator status ([CTR.1.2](#12-actuator-status)) |
| When | At every real change of the state, and once when the thermostat starts |
| Requirements | FR-04, FR-11, FR-13, FR-21, FR-22 |

Being retained, the last state is given at once to every new subscriber. With QoS 1 the same change can arrive
twice, and the collector receives the retained state again at every restart: a change with the same state and time
as the last one received is a repetition ([ADR-0003](adr/ADR-0003.md)). If the thermostat stops, its last state stays on the broker.

**Invalid message**: logged and discarded by the collector, ignored by the command tool.

### 2.5 C-03 - Command

| Item | Value |
|---|---|
| Topic | `thermostats/<id>/command` |
| Publisher → subscriber | MQTT command tool → the MQTT thermostat named in the topic |
| QoS, retained | 1, no |
| Content | Command ([CTR.1.3](#13-command)) |
| Requirements | FR-04, FR-05, FR-20, FR-22 |

**Invalid message**: logged and discarded by the thermostat; its state does not change (FR-05).

**Sending is not executing.** A command has no answer: the command tool cannot tell whether the thermostat received
it. The execution is confirmed only by the actuator status of C-02 with the requested state. After each command the
tool waits for it at most 1 s (FR-22, QR-01):

| What the tool receives within 1 s | What the tool shows |
|---|---|
| C-02 with the requested state, or the thermostat was already in that state | `[confirmed] thermostat-001 is WARM (0.004 s after the command)` |
| Nothing, or another state (thermostat stopped, broker down) | `[warning] thermostat-001 did not confirm WARM within 1.0 s` |

## 3. CoAP Thermostat

| Contract | Exchange | From | To |
|---|---|---|---|
| [C-04](#33-c-04---temperature-get-observe) | `/temperature` (GET, Observe) | CoAP thermostat | Data collector |
| [C-05](#34-c-05---actuator-get-observe) | `/actuator` (GET, Observe) | CoAP thermostat | Data collector, CoAP command tool |
| [C-06](#35-c-06---actuator-put) | `/actuator` (PUT) | CoAP thermostat | CoAP command tool |

### 3.1 Rules

| Item | Value |
|---|---|
| Protocol | CoAP (RFC 7252) over UDP; no DTLS (OUT-03) |
| Servers | One for each CoAP thermostat, at the address given when it is started and when it is registered ([ADR-0009](adr/ADR-0009.md)); `127.0.0.1:5683` by default. Two thermostats on one computer use two ports |
| Resources | `/temperature`, `/actuator`, and `/.well-known/core` (the list of the resources) |
| Observe (RFC 7641) | `/temperature` and `/actuator` are observable: the first answer gives the current value, then a notification arrives at every new value |
| Content formats | **110** `application/senml+json` for the temperature, **50** `application/json` for the actuator. |
| Observations of the collector | Every thermostat registered as `CoAP` is observed from its registration to its removal; if it cannot be reached, or the observation ends, the collector tries again ([ADR-0002](adr/ADR-0002.md)) |
| Restart of a thermostat | A restarted server forgets its observers and does not tell them: the observers must notice it and observe again ([ADR-0002](adr/ADR-0002.md)) |

| Response code | Meaning in this system |
|---|---|
| 2.05 Content | A GET answered, and every notification |
| 2.04 Changed | A command accepted |
| 4.00 Bad Request | The body of a PUT is not a valid command |
| 4.04 Not Found | Unknown resource |
| 5.03 Service Unavailable | No value yet (e.g., `/temperature` before the first measurement) |

### 3.2 Exchanges

The scenario of [ARCH.3.2](04-architecture.md#32-coap-thermostat), with the exact messages.

```mermaid
sequenceDiagram
    participant DC as Data collector
    participant T as thermostat-002<br/>coap://127.0.0.1:5683
    participant CT as CoAP command tool

    DC->>T: GET /temperature, Observe
    T-->>DC: 2.05 Content, format 110<br/>[{"bn": "urn:dev:thermostat-002:", ..., "v": 19.5}]
    DC->>T: GET /actuator, Observe
    T-->>DC: 2.05 Content, format 50<br/>{"state": "OFF", "timestamp": 1764410000.0}
    loop every 2 s
        T-->>DC: 2.05 Content, format 110, temperature
    end
    CT->>T: GET /actuator, Observe
    T-->>CT: 2.05 Content {"state": "OFF", ...}
    CT->>T: PUT /actuator, format 50<br/>{"command": "WARM"}
    T-->>CT: 2.04 Changed
    T-->>DC: 2.05 Content {"state": "WARM", "timestamp": 1764410008.0}
    T-->>CT: 2.05 Content {"state": "WARM", "timestamp": 1764410008.0}
```

### 3.3 C-04 - `/temperature` (GET, Observe)

| Item | Value |
|---|---|
| Resource | `/temperature`, GET with or without Observe |
| Server → clients | Each CoAP thermostat → Data collector |
| Content | Temperature ([CTR.1.1](#11-temperature)), format 110 |
| Notifications | At every measurement, every 2 s |
| Requirements | FR-02, FR-11, FR-13 |

**Errors:** `5.03 Service Unavailable` before the first measurement. A temperature whose base name is not the
thermostat registered at that address is logged and discarded by the collector.

### 3.4 C-05 - `/actuator` (GET, Observe)

| Item | Value |
|---|---|
| Resource | `/actuator`, GET with or without Observe |
| Server → clients | Each CoAP thermostat → Data collector, CoAP command tool |
| Content | Actuator status ([CTR.1.2](#12-actuator-status)), format 50 |
| Notifications | At every real change of the state |
| Requirements | FR-04, FR-11, FR-13, FR-21, FR-22 |

**Errors:** an invalid content is logged and discarded by the collector, ignored by the command tool.

### 3.5 C-06 - `/actuator` (PUT)

| Item | Value |
|---|---|
| Resource | `/actuator`, PUT |
| Client → server | CoAP command tool → its CoAP thermostat |
| Content | Command ([CTR.1.3](#13-command)), format 50 |
| Requirements | FR-04, FR-05, FR-20, FR-22 |

| Answer | When |
|---|---|
| `2.04 Changed` | A valid command, also when the state does not change |
| `4.00 Bad Request` | An invalid body; the state does not change (FR-05) |

**Sending is not executing**, as for C-03: `2.04` means that the command was **accepted**, not that the state
changed. The new state is confirmed by the notification of C-05, sent only if the state really changed:

| What happens | What the tool shows |
|---|---|
| `2.04`, then within 1 s the requested state on C-05, or the thermostat was already in that state | `[put] 2.04 Changed`, then `[confirmed] thermostat-002 is WARM (0.003 s after the command)` |
| `2.04`, but no notification with the requested state within 1 s | `[put] 2.04 Changed`, then `[warning] thermostat-002 did not confirm WARM within 1.0 s` |
| `4.00` | `[put] 4.00 Bad Request`, without waiting |
| No answer (thermostat not running) | `[error] thermostat-002 not reachable: <reason>` |

## 4. HTTP Interface of the Collector

| Contract | Exchange | From | To |
|---|---|---|---|
| [C-07](#43-c-07---list-the-thermostats) | `GET /api/devices` | Data collector | Other applications |
| [C-08](#44-c-08---read-a-thermostat) | `GET /api/devices/<id>` | Data collector | Other applications |
| [C-09](#45-c-09---current-temperature) | `GET /api/devices/<id>/temperature/current` | Data collector | Other applications |
| [C-10](#46-c-10---recent-temperatures) | `GET /api/devices/<id>/temperature/history` | Data collector | Other applications |
| [C-11](#47-c-11---current-actuator-state) | `GET /api/devices/<id>/actuator/current` | Data collector | Other applications |
| [C-12](#48-c-12---recent-actuator-statuses) | `GET /api/devices/<id>/actuator/history` | Data collector | Other applications |
| [C-13](#49-c-13---temperature-statistics) | `GET /api/devices/<id>/temperature/statistics` | Data collector | Other applications |
| [C-14](#410-c-14---register-a-thermostat) | `POST /api/devices` | Data collector | Other applications |
| [C-15](#411-c-15---remove-a-thermostat) | `DELETE /api/devices/<id>` | Data collector | Other applications |

### 4.1 Rules

| Item | Value |
|---|---|
| Protocol | HTTP/1.1 |
| Server | The data collector, port `7070` by default; no authentication (OUT-03) |
| Base path | `/api`; `<id>` is the identifier of a thermostat |
| Methods | `GET` to read; `POST` and `DELETE` only to register and remove thermostats; no commands (OUT-06) |
| Content | Temperatures in `application/senml+json`, everything else in `application/json`, UTF-8 |
| Recent values | At most 10, the oldest first |
| Errors | An Error ([CTR.1.6](#16-error)): `404` for a thermostat that is not registered, data that do not exist yet, or an unknown URI; `400` for an invalid request; `409` for a conflict; `405` for a method that a resource does not offer; `500` when a change cannot be saved (FR-19) |
| Restart | The registered thermostats and their latest values are returned at once after a restart; the temperature statistics only after the next computation ([ADR-0004](adr/ADR-0004.md)) |

### 4.2 Exchanges

The scenario of [ARCH.3.3](04-architecture.md#33-reading-the-data), with the registration and the removal, written exactly.

```mermaid
sequenceDiagram
    participant U as Other application
    participant DC as Data collector

    U->>DC: POST /api/devices<br/>{"id": "thermostat-002", "protocol": "CoAP", "uri": "coap://127.0.0.1:5683"}
    DC-->>U: 201 Created, Location: /api/devices/thermostat-002
    U->>DC: GET /api/devices/thermostat-002
    DC-->>U: 200 {"id": "thermostat-002", "protocol": "CoAP", ...}
    U->>DC: GET /api/devices
    DC-->>U: 200 [{"id": "thermostat-001", ...}, {"id": "thermostat-002", ...}]
    U->>DC: GET /api/devices/thermostat-002/temperature/history
    DC-->>U: 200 application/senml+json, the last 10 temperatures
    U->>DC: GET /api/devices/thermostat-999/temperature/current
    DC-->>U: 404 {"error": "device thermostat-999 not found"}
    U->>DC: DELETE /api/devices/thermostat-002
    DC-->>U: 204 No Content
```

### 4.3 C-07 - List the Thermostats

| Item | Value |
|---|---|
| Request | `GET /api/devices` |
| Answer | `200`, a list of Thermostats ([CTR.1.4](#14-thermostat)), sorted by `id`; `[]` if none is registered |
| Requirements | FR-15 |

```
GET /api/devices
200 application/json
[{"id": "thermostat-001", "protocol": "MQTT", "uri": null},
 {"id": "thermostat-002", "protocol": "CoAP", "uri": "coap://127.0.0.1:5683"}]
```

### 4.4 C-08 - Read a Thermostat

| Item | Value |
|---|---|
| Request | `GET /api/devices/<id>` |
| Answer | `200`, a Thermostat ([CTR.1.4](#14-thermostat)) |
| Requirements | FR-15, FR-19 |

```
GET /api/devices/thermostat-002
200 application/json
{"id": "thermostat-002", "protocol": "CoAP", "uri": "coap://127.0.0.1:5683"}
```

**Errors:** `404` for a thermostat that is not registered.

### 4.5 C-09 - Current Temperature

| Item | Value |
|---|---|
| Request | `GET /api/devices/<id>/temperature/current` |
| Answer | `200`, a Temperature ([CTR.1.1](#11-temperature)): the latest one |
| Requirements | FR-16, FR-19 |

```
GET /api/devices/thermostat-001/temperature/current
200 application/senml+json
[{"bn": "urn:dev:thermostat-001:", "n": "temperature", "u": "Cel", "v": 21.68, "t": 1764410004.0}]
```

**Errors:**

```
GET /api/devices/thermostat-999/temperature/current
404 {"error": "device thermostat-999 not found"}

GET /api/devices/thermostat-002/temperature/current      (registered, no temperature yet)
404 {"error": "no temperature available yet for thermostat-002"}
```

### 4.6 C-10 - Recent Temperatures

| Item | Value |
|---|---|
| Request | `GET /api/devices/<id>/temperature/history` |
| Answer | `200`, a list of Temperatures ([CTR.1.1](#11-temperature)): the last 10, oldest first |
| Requirements | FR-16, FR-19 |

**Errors:** as C-09.

### 4.7 C-11 - Current Actuator State

| Item | Value |
|---|---|
| Request | `GET /api/devices/<id>/actuator/current` |
| Answer | `200`, an Actuator Status ([CTR.1.2](#12-actuator-status)): the latest one |
| Requirements | FR-17, FR-19 |

**Errors:** as C-09, with `no actuator state available yet for <id>`.

### 4.8 C-12 - Recent Actuator Statuses

| Item | Value |
|---|---|
| Request | `GET /api/devices/<id>/actuator/history` |
| Answer | `200`, a list of Actuator Statuses ([CTR.1.2](#12-actuator-status)): the last 10, oldest first |
| Requirements | FR-17, FR-19 |

**Errors:** as C-11.

### 4.9 C-13 - Temperature Statistics

| Item | Value |
|---|---|
| Request | `GET /api/devices/<id>/temperature/statistics` |
| Answer | `200`, the Temperature Statistics ([CTR.1.5](#15-temperature-statistics)) |
| Requirements | FR-18, FR-19 |

**Errors:** as C-09, and before the first computation: `404 {"error": "no statistics available yet for <id>"}`.

### 4.10 C-14 - Register a Thermostat

| Item | Value |
|---|---|
| Request | `POST /api/devices`, with a Thermostat ([CTR.1.4](#14-thermostat)) |
| Answer | `201`, the registered Thermostat (with the port, if it was omitted); header `Location: /api/devices/<id>`, the URI of C-08 |
| Requirements | FR-07, FR-08, FR-10 |

The registration is saved **before** the answer ([ADR-0005](adr/ADR-0005.md)). From the answer on, the data of the thermostat are
accepted; a CoAP thermostat is observed within a few seconds. If the same identifier was registered before and then
removed, its saved data are returned again (FR-09).

**Errors:**

```
POST /api/devices   {"id": "thermostat-002", "protocol": "CoAP", "uri": "coap://127.0.0.1:5683"}   (again)
409 {"error": "thermostat thermostat-002 is already registered"}

POST /api/devices   {"id": "thermostat-005", "protocol": "CoAP"}
400 {"error": "invalid thermostat: a CoAP thermostat needs a uri, e.g. coap://127.0.0.1:5683"}

POST /api/devices   (the registration cannot be saved)
500 {"error": "the registration of thermostat-005 could not be saved"}
```

`400` is also the answer for a body that is not a JSON object, an invalid `id`, an unknown `protocol`, or a `uri` for
an MQTT thermostat. To change the address of a thermostat, it is removed and registered again.

### 4.11 C-15 - Remove a Thermostat

| Item | Value |
|---|---|
| Request | `DELETE /api/devices/<id>` |
| Answer | `204`, no body |
| Requirements | FR-09 |

From the answer on, the messages of the thermostat are discarded and its data are no longer returned (`404`); a CoAP
thermostat is no longer observed. The data already saved are kept (FR-09).

**Errors:** `404` for a thermostat that is not registered; `500` if the removal cannot be saved, and then the
thermostat stays registered.

---

[← 05 - Data Model](05-data-model.md) · [↑ Smart Thermostat](../../README.md) · [07 - Software Design →](07-software-design.md)
