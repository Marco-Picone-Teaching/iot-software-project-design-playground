# 01 - Requirements

[← 00 - Project Specification](00-project-specification.md) · [↑ Smart Thermostat](../README.md) · [02 - Design →](02-design.md)

In the *Source* and *Imposed by* columns, a section title (e.g.,
[Expectations](00-project-specification.md#5-expectations)) links to the section of the
[project specification](00-project-specification.md) where the requirement comes from, **OQ-xx** is the open question
that the requirement answers, **ADR-xxxx** is the decision that explains how it is realized, and **Team** marks a
requirement raised by the team.

## Context and Goals

Thermostats of two kinds, **MQTT** and **CoAP**, control the temperature of rooms; several thermostats of each kind
can be in use at the same time. The goal is to register the thermostats in use in one place, to collect their
temperatures and actuator changes, to keep a simple summary (mean and standard deviation of the recent temperatures)
and to make all these data available to other applications through an HTTP API. A person must be able to command
each thermostat and see the result.

The thermostats are **emulated** in Python: the temperature of the room is computed from the state of the actuator.
In the examples, `thermostat-001` is an MQTT thermostat and `thermostat-002` a CoAP thermostat.

## Users and External Systems

- **Operator**: starts the thermostats, registers and removes them, commands a thermostat with an actuation client,
  reads the data through the HTTP API.
- **Other applications**: register and remove thermostats, read the data through the HTTP API.
- **MQTT broker** (Mosquitto): external system used by the MQTT thermostats, the collector and the MQTT actuation
  clients.

## Scope

In scope: any number of thermostats of the two kinds, one Data Collector & Manager with a registry of the thermostats,
the actuation clients of the two kinds, CSV storage, an HTTP API to register, remove and read, a configuration file.
What is excluded is listed in [Exclusions](#exclusions).

## Functional Requirements

### Thermostats

| ID    | Requirement | Source | Acceptance criterion |
|-------|-------------|--------|----------------------|
| FR-01 | Each thermostat has an actuator with three states, `OFF`, `WARM` and `COLD`; it starts in `OFF`. | [What the System Must Do](00-project-specification.md#3-what-the-system-must-do) | Right after the start, the actuator state read by a client is `OFF`. |
| FR-02 | Each thermostat measures the temperature every 2 s and makes it available as telemetry: an MQTT thermostat publishes it on the broker, a CoAP thermostat notifies it to the observers of a resource. Each thermostat is started with its own device id (and, for CoAP, its own address). | [What the System Must Do](00-project-specification.md#3-what-the-system-must-do), [Interfaces and Constraints](00-project-specification.md#4-interfaces-and-constraints), ADR-0001, ADR-0011 | Consecutive measurements of a thermostat are 2 s ± 0.5 s apart; two CoAP thermostats run at the same time on two ports. |
| FR-03 | At every measurement the temperature changes according to the actuator: `WARM` +0.5 °C, `COLD` -0.5 °C, `OFF` a random change between -0.1 and +0.1 °C. It always stays between 5 °C and 35 °C. | [What the System Must Do](00-project-specification.md#3-what-the-system-must-do), [OQ-02](00-project-specification.md#8-open-questions) | With `WARM`, 10 consecutive measurements increase by 5.0 °C (unless 35 °C is reached). |
| FR-04 | Each thermostat accepts the commands `OFF`, `WARM` and `COLD`, and notifies every **real** change of the actuator state with the new state and its time. A command equal to the current state changes nothing and is not notified. | [What the System Must Do](00-project-specification.md#3-what-the-system-must-do), [OQ-03](00-project-specification.md#8-open-questions) | Sending `WARM` to a thermostat in `OFF` produces exactly one actuator change `WARM`; sending `WARM` again produces none. |
| FR-05 | A thermostat discards and logs invalid commands (not JSON, unknown command); its state does not change. Over CoAP the client receives `4.00 Bad Request`. | [OQ-08](00-project-specification.md#8-open-questions) | `{"command": "HOT"}` produces a log line and no change; over CoAP the answer is `4.00`. |

### Data Collector & Manager: Registry

| ID    | Requirement | Source | Acceptance criterion |
|-------|-------------|--------|----------------------|
| FR-16 | A thermostat is registered through the HTTP API with its device id, its kind (`MQTT` or `CoAP`) and, for a CoAP thermostat, its address (`coap://<host>[:<port>]`). A device id already registered gives `409`; missing or invalid data give `400`. The registration is saved before the answer. | [What the System Must Do](00-project-specification.md#3-what-the-system-must-do), [Interfaces and Constraints](00-project-specification.md#4-interfaces-and-constraints), [OQ-07](00-project-specification.md#8-open-questions), ADR-0010 | `POST /api/devices` with `{"id": "thermostat-004", "protocol": "CoAP", "uri": "coap://127.0.0.1:5684"}` returns `201`; the same request again returns `409`; a CoAP thermostat without `uri` returns `400`. |
| FR-17 | A registered thermostat is removed through the HTTP API. From then on its messages are discarded and its data are no longer returned by the API (`404`); the data already saved are not deleted, and are returned again if the same device id is registered again. | [What the System Must Do](00-project-specification.md#3-what-the-system-must-do), [OQ-10](00-project-specification.md#8-open-questions), ADR-0010 | `DELETE /api/devices/thermostat-003` returns `204`, then `404`; after the removal `telemetry.csv` gains no row of `thermostat-003`, and its old rows are still there. |
| FR-18 | The collector receives the data of every registered thermostat: of the MQTT ones through the broker, of the CoAP ones by observing them from their registration until their removal. | [What the System Must Do](00-project-specification.md#3-what-the-system-must-do), ADR-0003, ADR-0010 | After registering a running CoAP thermostat, its first temperature is saved within 5 s; after its removal, no new row of it is saved. |

### Data Collector & Manager: Data

| ID    | Requirement | Source | Acceptance criterion |
|-------|-------------|--------|----------------------|
| FR-06 | The collector saves every temperature of a registered thermostat in `telemetry.csv` (timestamp, device id, temperature) and every actuator change in `actuator.csv` (timestamp, device id, state); these two files are only appended to. The registered thermostats are saved in `devices.csv`. An actuator change equal to the last one saved for that thermostat (same state and timestamp) is a duplicate and is not saved. | [What the System Must Do](00-project-specification.md#3-what-the-system-must-do), [Interfaces and Constraints](00-project-specification.md#4-interfaces-and-constraints), [OQ-04](00-project-specification.md#8-open-questions), ADR-0009 | After one minute with two registered thermostats running, `telemetry.csv` contains about 60 new rows (30 per thermostat); restarting the collector does not add a row to `actuator.csv`. |
| FR-07 | The collector discards and logs invalid messages: not SenML, wrong name or unit, device in the payload different from the one in the topic or in the registration, unknown actuator state, a thermostat that is not registered, or a thermostat registered with the other kind. | [What the System Must Do](00-project-specification.md#3-what-the-system-must-do), [OQ-08](00-project-specification.md#8-open-questions) | A telemetry message with unit `C` instead of `Cel` produces a log line and no new row; so does every message of a running thermostat that is not registered. |
| FR-08 | Every 10 s, for each registered thermostat, the collector computes the mean and the standard deviation of the **last 10** temperatures. With fewer than 10 temperatures it uses the available ones; with none it computes nothing (the previous statistics, if any, remain). | [What the System Must Do](00-project-specification.md#3-what-the-system-must-do), [OQ-01](00-project-specification.md#8-open-questions), ADR-0005 | 10 s after the registration, the statistics of a thermostat report the number of samples actually used (e.g., 5). |
| FR-09 | The HTTP API returns the current temperature and the last 10 temperatures of a thermostat, in SenML+JSON. | [What the System Must Do](00-project-specification.md#3-what-the-system-must-do), [OQ-06](00-project-specification.md#8-open-questions), ADR-0006 | `GET .../temperature/history` returns at most 10 records, the oldest first. |
| FR-10 | The HTTP API returns the current actuator state and the last 10 actuator changes of a thermostat. | [What the System Must Do](00-project-specification.md#3-what-the-system-must-do), [OQ-06](00-project-specification.md#8-open-questions) | After the commands `WARM` and `COLD`, the history ends with `WARM`, `COLD`. |
| FR-11 | The HTTP API returns the latest statistics of a thermostat (mean, standard deviation, unit, number of samples, time of the computation). | [What the System Must Do](00-project-specification.md#3-what-the-system-must-do), [OQ-01](00-project-specification.md#8-open-questions), [OQ-06](00-project-specification.md#8-open-questions) | The answer reports `samples` ≤ 10 and `unit` = `Cel`. |
| FR-12 | The HTTP API returns, for each CSV file, its name, its size in bytes and the number of records it contains. | [What the System Must Do](00-project-specification.md#3-what-the-system-must-do) | The number of records of `telemetry.csv` grows by one at every received temperature. |
| FR-13 | The HTTP API returns the list of the registered thermostats, each with its kind and, for CoAP, its address. A thermostat that is not registered, or data that do not exist yet, give `404` with an error message. | [What the System Must Do](00-project-specification.md#3-what-the-system-must-do), [OQ-06](00-project-specification.md#8-open-questions) | `GET /api/devices/thermostat-999/temperature/current` returns `404`. |

### Actuation Clients

| ID    | Requirement | Source | Acceptance criterion |
|-------|-------------|--------|----------------------|
| FR-14 | An MQTT actuation client and a CoAP actuation client let an operator send `OFF`, `WARM` or `COLD` to one thermostat, chosen when the client starts (device id and, for CoAP, address), and show every actuator change of that thermostat, including its current state when the client starts. | [What the System Must Do](00-project-specification.md#3-what-the-system-must-do), [OQ-03](00-project-specification.md#8-open-questions), ADR-0011 | Typing `warm` in the client of `thermostat-001` shows `[actuator] thermostat-001 is WARM`. |
| FR-15 | After each command, the actuation client waits for the thermostat to be in the requested state: it shows the confirmation with the time elapsed since the command, or a warning if the state is not confirmed within 1 s. Over CoAP, a thermostat that cannot be reached is reported as an error. | [OQ-03](00-project-specification.md#8-open-questions) | With `thermostat-001` stopped, typing `off` (current state `COLD`) shows `[warning] thermostat-001 did not confirm OFF within 1.0 s`. |

## Quality Requirements

The characteristic is the one of ISO/IEC 25010; the verification method is how the criterion is checked
(Demonstration, Inspection, Analysis or Test).

| ID    | Characteristic | Requirement | Source | Verification | Acceptance criterion |
|-------|----------------|-------------|--------|--------------|----------------------|
| QR-01 | Performance efficiency | On a single computer, the change requested by a command is confirmed to the actuation client within 1 s. | [Expectations](00-project-specification.md#5-expectations), [OQ-03](00-project-specification.md#8-open-questions) | Analysis | On 10 commands to an MQTT and to a CoAP thermostat, the time printed by the client in `[confirmed] ... (x s after the command)` is always below 1 s, and no `[warning]` appears. |
| QR-02 | Reliability (recoverability) | The collector can be restarted without losing the saved data: the registered thermostats are still registered, the CSV files are kept, the record counts continue from the existing rows, and the API returns the last values saved before the restart. | [What the System Must Do](00-project-specification.md#3-what-the-system-must-do), [Expectations](00-project-specification.md#5-expectations), [OQ-04](00-project-specification.md#8-open-questions), ADR-0009 | Demonstration | With the thermostats stopped, after a restart of the collector `/api/devices` lists the same thermostats as before, `/api/storage` reports the records of the previous run and `.../temperature/history` returns the last temperatures saved before the restart. |
| QR-03 | Reliability (fault tolerance) | The order in which the processes are started does not matter: a registered thermostat started (or restarted) after the collector, or a broker restarted, is reached automatically. | [Expectations](00-project-specification.md#5-expectations), [OQ-05](00-project-specification.md#8-open-questions), ADR-0003 | Demonstration | Registering a CoAP thermostat and starting it 30 s later, its first temperature reaches the collector within 10 s; after stopping and starting it again, its temperatures reach the collector again within 15 s. |
| QR-04 | Maintainability (modifiability) | The values shared by the system (broker address, periods, HTTP port, file names) are read from a configuration file; a missing or wrong file stops the process with the reason. The identity of each thermostat is given when its process is started. | [Expectations](00-project-specification.md#5-expectations), [OQ-09](00-project-specification.md#8-open-questions), ADR-0008, ADR-0011 | Inspection, Demonstration | The process classes take every shared value from `SystemConfig`, loaded from `config.json`, and no device id or address is written in the code; changing the HTTP port requires only editing `config.json`; starting a process without `config.json` prints `configuration error: ...` and exits. |
| QR-05 | Performance efficiency (capacity) | With 10 registered thermostats (5 MQTT, 5 CoAP) running on one computer, every temperature is saved. | [Expectations](00-project-specification.md#5-expectations) | Demonstration | In one minute `telemetry.csv` gains 300 rows ± 10 (30 per thermostat), and the log reports no discarded message of a registered thermostat. |

## Constraints

| ID     | Constraint | Imposed by |
|--------|------------|------------|
| CON-01 | Python 3.12, one [uv](https://docs.astral.sh/uv/) project, `src/` layout, type hints, plain classes. | [Interfaces and Constraints](00-project-specification.md#4-interfaces-and-constraints): conventions of the laboratories |
| CON-02 | MQTT with Paho 2.x and a Mosquitto broker; CoAP with aiocoap; HTTP with Flask. | [Context](00-project-specification.md#2-context-what-already-exists-and-what-is-to-be-developed), [Interfaces and Constraints](00-project-specification.md#4-interfaces-and-constraints): libraries of the laboratories |
| CON-03 | Thermostats are of two kinds: MQTT thermostats publish through the broker, CoAP thermostats are CoAP servers. | [Goal](00-project-specification.md#1-goal), [Interfaces and Constraints](00-project-specification.md#4-interfaces-and-constraints): purpose of the prototype |
| CON-04 | Telemetry is encoded in SenML+JSON (RFC 8428). | [Interfaces and Constraints](00-project-specification.md#4-interfaces-and-constraints): format of the devices under evaluation |
| CON-05 | The thermostats are emulated; their temperature model is the one of FR-03. | [Context](00-project-specification.md#2-context-what-already-exists-and-what-is-to-be-developed), [What the System Must Do](00-project-specification.md#3-what-the-system-must-do) |
| CON-06 | Data are saved in CSV files; no database. | [Interfaces and Constraints](00-project-specification.md#4-interfaces-and-constraints) |
| CON-07 | Thermostats are registered and removed through the HTTP API of the collector, without restarting anything. | [What the System Must Do](00-project-specification.md#3-what-the-system-must-do) |

Encoding commands and actuator changes in plain JSON is **not** a constraint: it is a decision of the team
([ADR-0006](adr/ADR-0006-senml-for-telemetry-json-for-the-rest.md)).

## Assumptions

| ID     | Assumption | Source | If it turns out to be false |
|--------|------------|--------|-----------------------------|
| ASM-01 | All the processes run on the same computer or on an isolated local network, and their clocks are synchronized. | [Expectations](00-project-specification.md#5-expectations) | The timestamps of different thermostats are not comparable; without isolation, authentication becomes a requirement (today OUT-04) |
| ASM-02 | Each thermostat is started with a device id that is unique in the system, and is registered with the same id and, for CoAP, the address it was started with. | [What the System Must Do](00-project-specification.md#3-what-the-system-must-do), [OQ-07](00-project-specification.md#8-open-questions) | Two MQTT thermostats with the same id disconnect each other and mix their data; a CoAP thermostat registered with a wrong address is never reached, and its data are discarded if another thermostat answers there (FR-07) |
| ASM-03 | A Mosquitto broker without authentication is reachable at the address of `config.json`. | [Context](00-project-specification.md#2-context-what-already-exists-and-what-is-to-be-developed) | The MQTT parts cannot start; with authentication, credentials must be added to the configuration |

## Exclusions

| ID     | Excluded from the prototype | Source | Note |
|--------|-----------------------------|--------|------|
| OUT-01 | Automatic control (setpoints, schedules) | [Out of Scope](00-project-specification.md#6-out-of-scope-for-the-prototype) | - |
| OUT-02 | Alarms | [Out of Scope](00-project-specification.md#6-out-of-scope-for-the-prototype) | - |
| OUT-03 | A user interface or a dashboard | [Out of Scope](00-project-specification.md#6-out-of-scope-for-the-prototype) | Data are read with the HTTP API |
| OUT-04 | Authentication and encryption | [Out of Scope](00-project-specification.md#6-out-of-scope-for-the-prototype) | Valid only under ASM-01 |
| OUT-05 | A database, and queries on the old data through the API | [Interfaces and Constraints](00-project-specification.md#4-interfaces-and-constraints), [Out of Scope](00-project-specification.md#6-out-of-scope-for-the-prototype) | The CSV files keep everything; a database would be another `StorageManager` ([ADR-0009](adr/ADR-0009-storage-manager-with-a-csv-implementation.md)) |
| OUT-06 | Automatic discovery of the thermostats | [Out of Scope](00-project-specification.md#6-out-of-scope-for-the-prototype) | They are registered explicitly (FR-16) |
| OUT-07 | Commands sent through the HTTP API | [Out of Scope](00-project-specification.md#6-out-of-scope-for-the-prototype) | Commands are sent by the actuation clients |
| OUT-08 | Detection of a stopped thermostat (e.g., MQTT Last Will) | Team | Its last state stays retained on the broker ([ADR-0002](adr/ADR-0002-mqtt-delivery-guarantees.md)) |
| OUT-09 | Deletion of the saved data of a removed thermostat | Team | The specification does not ask for it (FR-17) |

---

[← 00 - Project Specification](00-project-specification.md) · [↑ Smart Thermostat](../README.md) · [02 - Design →](02-design.md)
