# Smart Thermostat - IoT Software Project Design Playground

A small but complete IoT system, designed **by versions**: from the specification of a customer to the code, and then
back to the design when the running code shows a problem. The system has emulated thermostats of two kinds, MQTT and
CoAP, and a data collector that registers them, saves their data and offers them over HTTP.

## 1. How to Read This Project

The design is in [`design/`](design), one folder for each version. Read the documents in order: each one refers only
to the documents before it.

### 1.1 Version 1 - From the Specification to the Code

| # | Document | Acronym | What it answers |
|---|---|---|---|
| 00 | [Project Specification](design/v1/00-project-specification.md) | SPEC | What the customer asks for |
| 01 | [Open Questions and Answers](design/v1/01-open-questions-and-answers.md) | OQ | What was unclear, and what the customer answered |
| 02 | [Requirements](design/v1/02-requirements.md) | REQ | What the system must do, and how well; the open points of **how** |
| 03 | [ADR Definition](design/v1/03-adr-definition.md) and [ADRs](design/v1/adr/ADR-0001.md) | ADRD | Which open points need a decision, and the decisions |
| 04 | [Architecture](design/v1/04-architecture.md) | ARCH | Which programs, and how they talk |
| 05 | [Data Model](design/v1/05-data-model.md) | DM | Which data, who owns them, where they are saved |
| 06 | [Contracts](design/v1/06-contracts.md) | CTR | The exact messages of MQTT, CoAP and HTTP |
| 07 | [Software Design](design/v1/07-software-design.md) | SWD | Packages, classes, interactions, REST resources |
| 08 | [Implementation Plan](design/v1/08-implementation-plan.md) | PLAN | In which order it is built |

A reference such as `REQ.7.3` means section 7.3 of the requirements. The code in [`src/`](src) is version 1.

### 1.2 Version 2 - A Problem Found in the Implementation

| # | Document | Acronym | What it answers |
|---|---|---|---|
| 00 | [Problem](design/v2/00-problem.md) | PRB | What went wrong, how to reproduce it, why version 1 did not foresee it |
| 01 | [Changes](design/v2/01-changes.md) | CHG | Which sections of version 1 change, with the new text and the new ADR-0010 |
| 02 | [Code Changes](design/v2/02-code-changes.md) | CODE | Which code changes, and the test that shows the difference |

Version 2 lists its changes instead of copying the documents of version 1: version 2 is version 1 read with the
changes. The code changes are described, not applied, so the problem can be reproduced on the code of `src/`.

## 2. The System

```mermaid
flowchart LR
    MT["MQTT thermostats"] <-->|"temperatures, actuator status,<br/>commands"| B[("MQTT broker")]
    MC["MQTT command tool"] <-->|"commands, actuator status"| B
    B -->|"temperatures, actuator status"| DC["Data collector"]
    DC -->|"observe /temperature, /actuator"| CT["CoAP thermostats"]
    CC["CoAP command tool"] <-->|"PUT and observe /actuator"| CT
    DC --> F[("CSV files")]
    U["Other applications"] -->|"HTTP: register, remove, read"| DC
```

- A **thermostat** measures the temperature every 2 s and has an actuator: `OFF`, `WARM` or `COLD`.
- The **data collector** accepts only the registered thermostats, saves their data in CSV files, computes the
  temperature statistics every 10 s and offers everything over HTTP.
- A **command tool** lets a person command one thermostat and see the result.

The details are in [ARCH](design/v1/04-architecture.md).

## 3. Setup

A [uv](https://docs.astral.sh/uv/) project, Python 3.12 or later. From the folder of the project:

```bash
uv sync
```

The MQTT programs need a broker on `localhost:1883`, for example Mosquitto with Docker:

```bash
docker run --rm -p 1883:1883 eclipse-mosquitto:2 mosquitto -c /mosquitto-no-auth.conf
```

Every program reads [`config.json`](config.json) from the folder where it is started, or the file given with
`--config`. The keys are described in [SWD.2.3](design/v1/07-software-design.md#23-configuration).

## 4. Running the System

One terminal for each program. The order does not matter: every program reconnects by itself.

```bash
# the data collector, HTTP on port 7070
uv run python -m smart_thermostat.process.data_collector_process

# the thermostats: each with its identifier; each CoAP thermostat on its own port
uv run python -m smart_thermostat.process.mqtt_thermostat_process --id thermostat-001
uv run python -m smart_thermostat.process.coap_thermostat_process --id thermostat-002 --port 5683
```

**Register** the thermostats: until then their data are discarded. The registrations are saved, so this is done once.

```bash
curl -X POST http://localhost:7070/api/devices -d '{"id": "thermostat-001", "protocol": "MQTT"}'
curl -X POST http://localhost:7070/api/devices -d '{"id": "thermostat-002", "protocol": "CoAP", "uri": "coap://127.0.0.1:5683"}'
```

**Command** a thermostat: type `warm`, `cold`, `off` or `quit`. After each command the tool prints
`[confirmed] ...` with the time elapsed, or `[warning] ...` if the new state does not arrive within 1 s.

```bash
uv run python -m smart_thermostat.process.mqtt_command_tool_process --id thermostat-001
uv run python -m smart_thermostat.process.coap_command_tool_process --id thermostat-002 --uri coap://127.0.0.1:5683
```

**Read** the data ([CTR.4](design/v1/06-contracts.md#4-http-interface-of-the-collector)):

```bash
curl http://localhost:7070/api/devices
curl http://localhost:7070/api/devices/thermostat-001
curl http://localhost:7070/api/devices/thermostat-001/temperature/current
curl http://localhost:7070/api/devices/thermostat-001/temperature/history
curl http://localhost:7070/api/devices/thermostat-001/temperature/statistics
curl http://localhost:7070/api/devices/thermostat-002/actuator/current
curl http://localhost:7070/api/devices/thermostat-002/actuator/history
curl -X DELETE http://localhost:7070/api/devices/thermostat-002
```

The CSV files are written in `data/`, in the folder where the collector is started.

## 5. Code Structure

```
src/smart_thermostat/
├── model/        data classes, one for each entity of the data model
├── config/       settings
├── codec/        SenML+JSON and JSON encodings
├── thermostat/   behavior of a thermostat, the same for both protocols
├── collector/    core of the data collector
├── storage/      storage manager and its implementations
├── mqtt/         MQTT adapter of the thermostat, MQTT input of the collector
├── coap/         CoAP adapter of the thermostat, CoAP input of the collector
├── http/         HTTP interface of the collector: one class for each REST resource
├── client/       command tools
└── process/      one entry point for each program
```

The classes are described in [SWD](design/v1/07-software-design.md). Type check:

```bash
uv run mypy src
```
