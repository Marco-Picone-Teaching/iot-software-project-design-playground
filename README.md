# IoT Software Design Playground - Smart Thermostat

A small but complete IoT system, designed and implemented following the guidelines of the *IoT Software Project
Design* guide: emulated thermostats of **two kinds** (MQTT and CoAP), in any number, and a **Data Collector &
Manager** that keeps their registry. The same thermostat logic is reached with two different protocols, and the
collected data are offered through an HTTP API.

## The Scenario

> The rooms of a building have **thermostats** of two kinds: **MQTT thermostats** publish through a broker, **CoAP
> thermostats** are CoAP servers. A thermostat measures the temperature of its room every 2 s and has an **actuator**
> with three states: `OFF`, `WARM` (heating) and `COLD` (cooling). The actuator changes the temperature of the room: it
> rises while heating, it falls while cooling and it stays almost constant when the actuator is off. Any number of
> thermostats of each kind can be in use (up to about 10 in total), each with its own device id.
>
> The thermostats in use are **registered** in the **Data Collector & Manager** through its HTTP API, and removed when
> they are no longer used. The collector accepts only the data of the registered thermostats, saves them in CSV files
> through a **storage manager** that hides how the data are kept, and, every 10 s, computes the mean and the standard
> deviation of the last 10 temperatures of each thermostat. It offers all these data through the same **HTTP API**.
>
> **Actuation clients**, one kind for MQTT and one for CoAP, let a person send commands to one thermostat and see its
> actuator changes.

```mermaid
flowchart LR
    T1["MQTT thermostats<br/><i>thermostat-001, thermostat-003, ...</i>"] <-->|"telemetry, actuator,<br/>commands"| B[("MQTT broker")]
    MC["MQTT actuation clients"] <-->|"commands, actuator"| B
    B -->|"telemetry, actuator"| DC["Data Collector & Manager<br/><i>registry of the thermostats</i>"]
    DC -->|"observe /temperature, /actuator<br/>(each registered one)"| T2["CoAP thermostats<br/><i>thermostat-002, thermostat-004, ...</i>"]
    CC["CoAP actuation clients"] <-->|"PUT and observe /actuator"| T2
    DC --> F[("devices.csv<br/>telemetry.csv<br/>actuator.csv")]
    U["Operator / other application"] -->|"HTTP: register, remove, read"| DC
```

| Actor or system | Role |
|---|---|
| Thermostat, MQTT or CoAP (any number) | Emulated device: measures the temperature, executes the commands of its actuator |
| Data Collector & Manager | Keeps the registry of the thermostats; collects, saves and summarizes the data of the registered ones; offers them over HTTP |
| Actuation clients | Command-line programs used by a person to command one thermostat |
| Operator / other application | Registers and removes the thermostats, reads the collected data through the HTTP API (e.g., with `curl`) |
| MQTT broker | External system: Mosquitto on `localhost:1883` |

## From the Specification to the Design

The project starts from a [project specification](design/00-project-specification.md) that leaves some points open.
Each open question is answered by requirements and, when the team had to choose, by an ADR:

| Open question | Answered by |
|---|---|
| OQ-01 What is a "summary of the recent temperatures"? | FR-08, FR-11, [ADR-0004](design/adr/ADR-0004-statistics-computed-by-the-collector.md) |
| OQ-02 How does the actuator change the temperature? | FR-03 |
| OQ-03 What does "see the result of a command" mean, and how fast? | FR-04, FR-14, FR-15, QR-01, [ADR-0002](design/adr/ADR-0002-mqtt-delivery-guarantees.md) |
| OQ-04 What happens to the data when the collector restarts? | FR-06, QR-02, [ADR-0007](design/adr/ADR-0007-storage-manager-with-a-csv-implementation.md) |
| OQ-05 Does the start order matter? | QR-03, [ADR-0003](design/adr/ADR-0003-collector-observes-the-coap-thermostat.md) |
| OQ-06 Which data does the API return, and in which format? | FR-09, FR-10, FR-11, FR-12, FR-13, [ADR-0005](design/adr/ADR-0005-senml-for-telemetry-json-for-the-rest.md) |
| OQ-07 Which information registers a thermostat, and what if it is registered twice? | FR-16, ASM-02, [ADR-0008](design/adr/ADR-0008-thermostat-registry-and-coap-observations.md) |
| OQ-08 What is a "wrong" message or command? | FR-05, FR-07 |
| OQ-09 Where are addresses, ports and identifiers set? | QR-04, [ADR-0006](design/adr/ADR-0006-configuration-read-from-a-json-file.md), [ADR-0009](design/adr/ADR-0009-thermostat-identity-on-the-command-line.md) |
| OQ-10 What happens when a thermostat is removed? | FR-17, OUT-09, [ADR-0008](design/adr/ADR-0008-thermostat-registry-and-coap-observations.md) |

How the logic is shared between MQTT and CoAP is a decision of the team with no open question behind it:
[ADR-0001](design/adr/ADR-0001-one-thermostat-logic-two-protocol-adapters.md).

## Design Documents

| Document | Content |
|---|---|
| [00 - Project Specification](design/00-project-specification.md) | The need, as described by who asks for the system, with its open questions |
| [01 - Requirements](design/01-requirements.md) | Functional and quality requirements, constraints, assumptions, exclusions |
| [02 - Design](design/02-design.md) | Common part (architecture, data model, shared thermostat logic, collector core), then the MQTT and the CoAP thermostats with the same phases, their comparison and the traceability |
| [03 - Contracts](design/03-contracts.md) | For MQTT, CoAP and HTTP: protocol specifications, DTOs, one contract per message or endpoint |
| [ADRs](design/adr/README.md) | The significant decisions, with alternatives and consequences |
| [04 - Implementation Plan](design/04-implementation-plan.md) | Increments, dependencies, completion criteria and status |

### How this Project Applies the Guide

The files of `design/` follow the project structure suggested by the guide (*Project Documents*, "Documentation
Structure"), not the numbers of its pages: one page of the guide describes one type of document, and several types
(architecture, data model, classes, interactions) are sections of the same file, `02-design.md`. The project
specification, which in the guide is the running example, is kept here as `00-project-specification.md`, next to the
documents that cite it.

| Page of the guide *IoT Software Project Design* | Where it is applied here |
|---|---|
| Running example - Project specification | [00 - Project Specification](design/00-project-specification.md) |
| Requirements | [01 - Requirements](design/01-requirements.md) |
| Architecture Decision Records | [ADRs](design/adr/README.md), and how the requirements lead to them: [From Requirements to Decisions](design/01-requirements.md#from-requirements-to-decisions) |
| Architecture and Components | [Architecture](design/02-design.md#1-architecture): [Context and Flows](design/02-design.md#11-context-and-flows), [Components and Processes](design/02-design.md#12-components-and-processes), [Communication Matrix](design/02-design.md#13-communication-matrix), [Packages](design/02-design.md#14-packages) |
| Data Model | [Data Model](design/02-design.md#2-data-model): [Entities](design/02-design.md#21-entities), [Ownership and Where the Data Live](design/02-design.md#22-ownership-and-where-the-data-live), [Files Read and Written by the System](design/02-design.md#23-files-read-and-written-by-the-system) (`config.json`, CSV files) |
| UML Class Diagrams | Common: [Configuration and Codecs](design/02-design.md#24-configuration-and-codecs), [Shared Thermostat Logic](design/02-design.md#31-classes), [Collector Core](design/02-design.md#41-classes), [Storage](design/02-design.md#42-storage); per protocol: [MQTT](design/02-design.md#51-classes), [CoAP](design/02-design.md#61-classes) |
| Sequence (and State) Diagrams, Flowcharts | Organized by phase ([How to Read the Behavior](design/02-design.md#how-to-read-the-behavior)): common phases in [The Collector Core](design/02-design.md#4-the-collector-core), then the same phases for the [MQTT](design/02-design.md#5-mqtt-thermostats) and the [CoAP](design/02-design.md#6-coap-thermostats) thermostats. State diagrams with their transition tables: [Actuator States](design/02-design.md#32-actuator-states), [The Registry](design/02-design.md#43-the-registry), [CoAP observation](design/02-design.md#67-failures-and-recovery); flowchart: [Statistics](design/02-design.md#45-statistics) |
| Principles - Traceability | [Traceability](design/02-design.md#8-traceability) |
| Communication Contracts | [03 - Contracts](design/03-contracts.md) |
| Implementation Plan | [04 - Implementation Plan](design/04-implementation-plan.md) |

The guide suggests keeping the code in `implementation/<project-name>/`; this project uses the `src/` layout of uv
at the root, as the laboratories do (CON-01).

### Checklist

The checklist of the guide (*Project Documents*), checked on this project:

- [x] Every requirement has an ID, a single expectation and an observable acceptance criterion.
- [x] Scope exclusions and assumptions are written down (OUT-01, OUT-02, OUT-03, OUT-04, OUT-05, OUT-06, OUT-07,
      OUT-08, OUT-09, ASM-01, ASM-02, ASM-03).
- [x] The architecture diagram shows all running parts, external systems and the direction and protocol of each flow.
- [x] The data model has a data dictionary with types, units, constraints and owner, plus an ER diagram.
- [x] Class diagrams use the same names as the code.
- [x] Each important interaction has a sequence diagram, with failure flows (5.4, 5.5, 6.5, 6.7).
- [x] The protocol specifications state the delivery guarantees of each message, with the reason.
- [x] Every topic, resource and endpoint used in the code is described in the contracts, with an example and
      validation rules.
- [x] Each message has a DTO shared by its producer and its consumers.
- [x] At least two ADRs describe real choices, with alternatives and consequences.
- [x] The implementation plan has small increments with completion criteria and owners.
- [x] Every requirement is realized by at least one component and built in one increment
  ([Traceability](design/02-design.md#8-traceability)).
- [x] The README explains how to install, configure and run the project.

## Setup

A [uv](https://docs.astral.sh/uv/) project, like the laboratories (Python 3.12 or later). From the folder of this
project:

```bash
uv sync                       # creates .venv and installs Paho, Flask and aiocoap
```

The MQTT parts need a broker on `localhost:1883`, for example Mosquitto with Docker:

```bash
docker run --rm -p 1883:1883 eclipse-mosquitto:2 mosquitto -c /mosquitto-no-auth.conf
```

## Configuration

Every process reads [`config.json`](config.json) from the folder where it is started (or the file given with
`--config`): broker address, periods, HTTP port and CSV files, i.e. the values shared by the whole system. The keys are
described in [Files Read and Written by the System](design/02-design.md#23-files-read-and-written-by-the-system). A
missing file or a wrong value stops the process with `configuration error: <reason>`. The identity of each thermostat is
**not** in the file: it is given on the command line (`--id`, and `--port` for CoAP).

```bash
uv run python -m smart_thermostat.process.data_collector_process --config my-config.json   # another configuration
```

## Running the System

Open one terminal per process, in the folder of this project. The order does not matter: every process reconnects by
itself, and the collector observes a CoAP thermostat again if it restarts. For example, two thermostats of each kind:

```bash
# the collector (HTTP on port 7070)
uv run python -m smart_thermostat.process.data_collector_process

# the thermostats: each one with its device id; each CoAP thermostat on its own port
uv run python -m smart_thermostat.process.mqtt_thermostat_process --id thermostat-001
uv run python -m smart_thermostat.process.mqtt_thermostat_process --id thermostat-003
uv run python -m smart_thermostat.process.coap_thermostat_process --id thermostat-002 --port 5683
uv run python -m smart_thermostat.process.coap_thermostat_process --id thermostat-004 --port 5684
```

Then **register** them in the collector (C-14): until then their data are discarded. The registrations are saved,
so this is done once.

```bash
curl -X POST http://localhost:7070/api/devices -d '{"id": "thermostat-001", "protocol": "MQTT"}'
curl -X POST http://localhost:7070/api/devices -d '{"id": "thermostat-003", "protocol": "MQTT"}'
curl -X POST http://localhost:7070/api/devices -d '{"id": "thermostat-002", "protocol": "CoAP", "uri": "coap://127.0.0.1:5683"}'
curl -X POST http://localhost:7070/api/devices -d '{"id": "thermostat-004", "protocol": "CoAP", "uri": "coap://127.0.0.1:5684"}'

curl -X DELETE http://localhost:7070/api/devices/thermostat-003     # remove a thermostat (C-15)
```

The actuation clients command one thermostat each:

```bash
uv run python -m smart_thermostat.process.mqtt_actuation_client_process --id thermostat-001
uv run python -m smart_thermostat.process.coap_actuation_client_process --id thermostat-004 --uri coap://127.0.0.1:5684
```

In an actuation client type `warm`, `cold`, `off` or `quit`. After each command the client waits for the new state
and prints `[confirmed] ... (x s after the command)`, or `[warning] ...` if it does not arrive within 1 s (e.g., the
thermostat is stopped). The CSV files are written in `data/` (created by the collector in the folder where it is
started).

### Reading the Data

```bash
curl http://localhost:7070/api/devices
curl http://localhost:7070/api/devices/thermostat-001
curl http://localhost:7070/api/devices/thermostat-001/temperature/current
curl http://localhost:7070/api/devices/thermostat-001/temperature/history
curl http://localhost:7070/api/devices/thermostat-002/actuator/current
curl http://localhost:7070/api/devices/thermostat-002/actuator/history
curl http://localhost:7070/api/devices/thermostat-001/temperature/statistics
curl http://localhost:7070/api/storage
```

### Talking Directly to the Thermostats

```bash
# MQTT (mosquitto_sub / mosquitto_pub, or the tools of the Mosquitto Docker image)
mosquitto_sub -t 'thermostats/#' -v
mosquitto_pub -t thermostats/thermostat-001/command -q 1 -m '{"command": "WARM"}'

# CoAP (aiocoap command-line client, installed in the project): thermostat-004 on port 5684
uv run aiocoap-client coap://127.0.0.1:5684/.well-known/core
uv run aiocoap-client --observe coap://127.0.0.1:5684/temperature
uv run aiocoap-client -m PUT --payload '{"command": "COLD"}' coap://127.0.0.1:5684/actuator
```

## Project Structure

```
iot-software-project-design-playground/
├── README.md               # this file
├── config.json             # configuration of all the processes
├── design/                 # specification, requirements, design, contracts, ADRs, implementation plan
├── pyproject.toml          # uv project
└── src/smart_thermostat/
    ├── config/             SystemConfig: loads config.json (addresses, identifiers, periods, files)
    ├── model/              ActuatorState, TemperatureMeasurement, ActuatorStatus, TemperatureStatistics,
    │                       DeviceDescription, StorageInfo
    ├── codec/              SenmlMessageCodec (temperatures), JsonMessageCodec (commands, actuator statuses)
    ├── thermostat/         Thermostat, TemperatureModel, ThermostatPublisher, PeriodicSampler
    ├── mqtt/               MqttTopics, MqttClientFactory, MqttThermostatPublisher, MqttCommandHandler,
    │                       MqttCollectorListener
    ├── coap/               ThermostatCoapSite, TemperatureResource, ActuatorResource, CoapThermostatPublisher,
    │                       CoapCollectorObserver, CoapObservationManager
    ├── collector/          DataCollector
    ├── storage/            StorageManager, InMemoryStorageManager, CsvStorageManager, CsvFile
    ├── http/               CollectorHttpApi and one Flask-RESTful resource class per resource
    ├── client/             MqttActuationClient, CoapActuationClient
    └── process/            MqttThermostatProcess, CoapThermostatProcess, DataCollectorProcess,
                            MqttActuationClientProcess, CoapActuationClientProcess
```

Conventions: telemetry always in **SenML+JSON**, commands and actuator states in **JSON**; Python 3.12, `src/` layout
organized in sub-packages by responsibility, type hints everywhere, plain classes (no dataclasses), runnable programs
as classes in the `process/` package.

The classes, their relationships and the requirements they implement are described in
[02 - Design](design/02-design.md); the messages in [03 - Contracts](design/03-contracts.md). Type checking:

```bash
uv run mypy src --ignore-missing-imports
```
