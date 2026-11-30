# 02 - Design

[← 01 - Requirements](01-requirements.md) · [↑ Smart Thermostat](../README.md) · [03 - Contracts →](03-contracts.md)

## Contents

1. [Architecture](#1-architecture)
2. [Components and Processes](#2-components-and-processes)
3. [Data Model](#3-data-model)
4. [Classes](#4-classes)
5. [Interactions](#5-interactions)
6. [Actuator States](#6-actuator-states)
7. [CoAP Observation in the Collector](#72-the-observation-of-a-registered-coap-thermostat)
8. [Statistics Computation](#8-statistics-computation)
9. [Traceability](#9-traceability)

## 1. Architecture

```mermaid
flowchart LR
    subgraph MQTT_SIDE["MQTT"]
        T1["MQTT thermostats<br/><i>0..N processes, one per device id</i>"]
        MC["MQTT actuation clients<br/><i>one process per thermostat commanded</i>"]
        B[("MQTT broker<br/>localhost:1883<br/><i>external</i>")]
    end
    subgraph COAP_SIDE["CoAP"]
        T2["CoAP thermostats<br/><i>0..N CoAP servers, one address each</i>"]
        CC["CoAP actuation clients<br/><i>one process per thermostat commanded</i>"]
    end
    DC["Data Collector & Manager<br/><i>process, HTTP on port 7070,<br/>registry of the thermostats</i>"]
    F[("data/devices.csv<br/>data/telemetry.csv<br/>data/actuator.csv")]
    CFG[/"config.json<br/><i>read by every process</i>"/]
    U["Operator / other application<br/><i>external</i>"]

    T1 -->|"C-01 telemetry (SenML, QoS 0)<br/>C-02 actuator change (JSON, QoS 1, retained)"| B
    B -->|"C-03 command (JSON, QoS 1)"| T1
    MC -->|"C-03 command"| B
    B -->|"C-02 actuator change"| MC
    B -->|"C-01, C-02<br/>(only registered thermostats)"| DC
    DC -->|"C-04 observe /temperature<br/>C-05 observe /actuator<br/>(each registered thermostat)"| T2
    CC -->|"C-06 PUT /actuator<br/>C-05 observe /actuator"| T2
    DC -->|"rewrite devices.csv, append rows,<br/>read at start-up"| F
    U -->|"C-07 ... C-13 HTTP GET<br/>C-14 POST, C-15 DELETE (registry)"| DC
    CFG -.-> DC
```

All the thermostats share the same logic (`Thermostat`, `TemperatureModel`); only the communication layer changes
between the two kinds ([ADR-0001](adr/ADR-0001-one-thermostat-logic-two-protocol-adapters.md)). Any number of
thermostats of each kind can run, each in its own process with its own device id given on the command line
([ADR-0011](adr/ADR-0011-thermostat-identity-on-the-command-line.md)). The thermostats do not know the collector:
over MQTT they publish on the broker, over CoAP they are servers observed by the collector
([ADR-0003](adr/ADR-0003-collector-observes-the-coap-thermostat.md)).

The collector keeps a **registry** of the thermostats in use, filled and emptied through the HTTP API (C-14, C-15): it
accepts only the data of the registered thermostats, and observes each registered CoAP thermostat
([ADR-0010](adr/ADR-0010-thermostat-registry-and-coap-observations.md)). The actuation clients talk **directly** to
their thermostat; the collector never commands. Every process reads the shared values (broker, periods, port, files)
from `config.json` ([ADR-0008](adr/ADR-0008-configuration-read-from-a-json-file.md)); in the diagram only the arrow
to the collector is drawn.

## 2. Components and Processes

| Component | Type | Multiplicity | Responsibility | Requirements |
|---|---|---|---|---|
| MQTT thermostat | Developed, process | 0..N | Emulate a thermostat; publish telemetry and actuator changes over MQTT; execute MQTT commands | FR-01 ... FR-05 |
| CoAP thermostat | Developed, process | 0..N | Emulate a thermostat; expose `/temperature` and `/actuator` as observable CoAP resources; execute PUT commands | FR-01 ... FR-05 |
| Data Collector & Manager | Developed, process | 1 | Keep the registry of the thermostats; receive the data of the registered ones over MQTT and CoAP; store them through a `StorageManager` (CSV files); compute the statistics; serve the HTTP API | FR-06 ... FR-13, FR-16 ... FR-18, QR-02, QR-03, QR-05 |
| MQTT actuation client | Developed, process | one per thermostat commanded | Send commands to one MQTT thermostat, show its actuator changes and confirm the commands | FR-14, FR-15, QR-01 |
| CoAP actuation client | Developed, process | one per thermostat commanded | Send commands to one CoAP thermostat, show its actuator changes and confirm the commands | FR-14, FR-15, QR-01 |
| Configuration file | Local file, read by every process, never written | 1 | `config.json`: broker, periods, HTTP port, files ([Files Read and Written by the System](#32-files-read-and-written-by-the-system)) | QR-04 |
| CSV files | Local files, written and read only by the collector (`CsvStorageManager`) | 3 | `devices.csv`, `telemetry.csv`, `actuator.csv` ([Files Read and Written by the System](#32-files-read-and-written-by-the-system)) | FR-06, QR-02 |
| MQTT broker | External | 1 | Route the MQTT messages; keep the last actuator change of each thermostat (retained) | CON-02 |

Every process is a class with a `run()` method, in the package `smart_thermostat.process`. Each one reads
`config.json` from the folder where it is started, or the file given with `--config`; the thermostats and the clients
also receive the identity of their thermostat:

| Process | Class | Command (from the folder of the project) | Network |
|---|---|---|---|
| MQTT thermostat | `MqttThermostatProcess` | `uv run python -m smart_thermostat.process.mqtt_thermostat_process --id thermostat-001` | MQTT client |
| CoAP thermostat | `CoapThermostatProcess` | `uv run python -m smart_thermostat.process.coap_thermostat_process --id thermostat-002 [--host 127.0.0.1] [--port 5683]` | CoAP server, UDP port of `--port` |
| Data Collector & Manager | `DataCollectorProcess` | `uv run python -m smart_thermostat.process.data_collector_process` | MQTT client, CoAP client, HTTP server, TCP 7070 |
| MQTT actuation client | `MqttActuationClientProcess` | `uv run python -m smart_thermostat.process.mqtt_actuation_client_process --id thermostat-001` | MQTT client |
| CoAP actuation client | `CoapActuationClientProcess` | `uv run python -m smart_thermostat.process.coap_actuation_client_process --id thermostat-002 [--uri coap://127.0.0.1:5683]` | CoAP client |

### 2.1 Communication Matrix

**MQTT topics** (**P** = publishes, **S** = subscribes); `<device_id>` is the id of one MQTT thermostat:

| Topic | Contract | MQTT thermostat `<device_id>` | Data Collector & Manager | MQTT actuation client of `<device_id>` |
|---|---|---|---|---|
| `thermostats/<device_id>/telemetry` | C-01 | P | S (`thermostats/+/telemetry`; only registered ids accepted) | - |
| `thermostats/<device_id>/actuator` | C-02 | P | S (`thermostats/+/actuator`; only registered ids accepted) | S |
| `thermostats/<device_id>/command` | C-03 | S | - | P |

**CoAP resources** of each CoAP thermostat (the server), with the clients that use them:

| Resource | Method | Contract | Data Collector & Manager | CoAP actuation client of that thermostat |
|---|---|---|---|---|
| `/temperature` | GET, Observe | C-04 | observes, while the thermostat is registered | - |
| `/actuator` | GET, Observe | C-05 | observes, while the thermostat is registered | observes |
| `/actuator` | PUT | C-06 | - | sends commands |

**HTTP endpoints** of the Data Collector & Manager (the server):

| Endpoint | Contract | Caller | Server |
|---|---|---|---|
| `GET /api/devices` | C-07 | Operator / other application | Data Collector & Manager |
| `GET /api/devices/<id>/temperature/current` | C-08 | Operator / other application | Data Collector & Manager |
| `GET /api/devices/<id>/temperature/history` | C-09 | Operator / other application | Data Collector & Manager |
| `GET /api/devices/<id>/actuator/current` | C-10 | Operator / other application | Data Collector & Manager |
| `GET /api/devices/<id>/actuator/history` | C-11 | Operator / other application | Data Collector & Manager |
| `GET /api/devices/<id>/statistics/latest` | C-12 | Operator / other application | Data Collector & Manager |
| `GET /api/storage` | C-13 | Operator / other application | Data Collector & Manager |
| `POST /api/devices` | C-14 | Operator / other application | Data Collector & Manager |
| `DELETE /api/devices/<id>` | C-15 | Operator / other application | Data Collector & Manager |

## 3. Data Model

### 3.1 Entities

```mermaid
erDiagram
    THERMOSTAT ||--o{ TEMPERATURE_MEASUREMENT : measures
    THERMOSTAT ||--o{ ACTUATOR_CHANGE : notifies
    THERMOSTAT ||--o| TEMPERATURE_STATISTICS : "summarized by (latest)"

    THERMOSTAT {
        string device_id PK "thermostat-001"
        string protocol "MQTT or CoAP"
        string uri "coap://host:port, CoAP only"
    }
    TEMPERATURE_MEASUREMENT {
        string device_id FK
        float temperature "Cel"
        float timestamp "Unix time, s"
    }
    ACTUATOR_CHANGE {
        string device_id FK
        string state "OFF, WARM, COLD"
        float timestamp "Unix time, s"
    }
    TEMPERATURE_STATISTICS {
        string device_id FK
        float mean "Cel"
        float std_dev "Cel"
        int sample_count "1..10"
        float timestamp "Unix time, s"
    }
```

**Data dictionary**

| Entity | Field | Type | Unit / values | Constraints | Owner |
|---|---|---|---|---|---|
| `DeviceDescription` | `device_id` | string | e.g. `thermostat-001` | 1 .. 64 letters, digits, `-`, `_`; unique | operator (registration, C-14) |
| | `protocol` | string | `MQTT`, `CoAP` | | operator |
| | `uri` | string or none | `coap://<host>:<port>` | required for `CoAP`, none for `MQTT` | operator |
| `TemperatureMeasurement` | `device_id` | string | e.g. `thermostat-001` | not empty | thermostat |
| | `temperature` | float | °C (`Cel`), 2 decimals | 5.0 .. 35.0 | thermostat |
| | `timestamp` | float | Unix time, seconds | time of the measurement | thermostat |
| `ActuatorChange` | `device_id` | string | | not empty | thermostat |
| | `state` | `ActuatorState` | `OFF`, `WARM`, `COLD` | | thermostat |
| | `timestamp` | float | Unix time, seconds | time of the change | thermostat |
| `TemperatureStatistics` | `device_id` | string | | | collector |
| | `mean`, `std_dev` | float | °C, 3 decimals | `std_dev` ≥ 0 | collector |
| | `sample_count` | int | | 1 .. 10 | collector |
| | `timestamp` | float | Unix time, seconds | time of the computation | collector |

**Ownership.** Each thermostat owns its measurements and its actuator state: it is the only one that creates them,
with its own clock. The registry (`DeviceDescription`) belongs to who registers the thermostats (an operator or
another application, C-14, C-15); the collector keeps it. The collector owns the **copies** of the data it stores and
the statistics, which only the collector computes
([ADR-0005](adr/ADR-0005-statistics-computed-by-the-collector.md)). The data of a removed thermostat are not deleted
(OUT-09): they are no longer shown, and come back if the same device id is registered again.

**Where the data live.** The collector does not know it: it stores and reads everything through a `StorageManager`
([ADR-0009](adr/ADR-0009-storage-manager-with-a-csv-implementation.md), [Storage](#43-storage)). With
`CsvStorageManager`, the one used by the process:

| Data | Kept in | Lifetime |
|---|---|---|
| Registered thermostats (`DeviceDescription`) | `devices.csv`, and in memory | Survive the restarts, until removed |
| Temperatures, actuator changes | `telemetry.csv`, `actuator.csv` (all of them); in memory only the last 10 per thermostat | Survive the restarts; the last 10 are read again at start-up |
| Statistics | Memory only | Recomputed every 10 s from the saved temperatures |

### 3.2 Files Read and Written by the System

**Configuration file** (`config.json`, read at start-up by every process, never written; QR-04,
[ADR-0008](adr/ADR-0008-configuration-read-from-a-json-file.md)): only the static values shared by the whole
system. The identity of each thermostat is not here: it is given on the command line of its process
([ADR-0011](adr/ADR-0011-thermostat-identity-on-the-command-line.md)), and the thermostats in use are in the registry.

```json
{
  "mqtt": {"host": "localhost", "port": 1883, "topic_prefix": "thermostats"},
  "periods": {"sample_s": 2.0, "statistics_s": 10.0, "history_size": 10, "coap_retry_s": 5.0,
              "coap_silence_s": 6.0, "coap_sync_s": 1.0, "command_timeout_s": 1.0},
  "collector": {"http_host": "0.0.0.0", "http_port": 7070, "data_dir": "data",
                "devices_csv": "devices.csv", "telemetry_csv": "telemetry.csv",
                "actuator_csv": "actuator.csv"}
}
```

| Key | Type | Unit | Meaning | Used by |
|---|---|---|---|---|
| `mqtt.host`, `mqtt.port` | string, int | - | Address of the broker | MQTT processes |
| `mqtt.topic_prefix` | string | - | First level of the topics (C-01 ... C-03) | MQTT processes |
| `periods.sample_s` | float | s | Period of the measurements (FR-02) | thermostats |
| `periods.statistics_s` | float | s | Period of the statistics (FR-08) | collector |
| `periods.history_size` | int | - | Values kept per thermostat (FR-08 ... FR-10) | collector |
| `periods.coap_retry_s` | float | s | Wait before a new CoAP observation ([The Observation of a Registered CoAP Thermostat](#72-the-observation-of-a-registered-coap-thermostat), QR-03) | collector |
| `periods.coap_silence_s` | float | s | Silence after which the observation of `/temperature` is considered lost ([The Observation of a Registered CoAP Thermostat](#72-the-observation-of-a-registered-coap-thermostat), QR-03) | collector |
| `periods.coap_sync_s` | float | s | How often the CoAP observations are compared with the registry ([The Observation of a Registered CoAP Thermostat](#72-the-observation-of-a-registered-coap-thermostat), FR-18) | collector |
| `periods.command_timeout_s` | float | s | Maximum wait for the confirmation of a command (FR-15, QR-01) | actuation clients |
| `collector.http_host`, `collector.http_port` | string, int | - | Address of the HTTP API | collector |
| `collector.data_dir`, `collector.devices_csv`, `collector.telemetry_csv`, `collector.actuator_csv` | string | - | Folder and names of the CSV files | collector |

| Rule | Reason |
|---|---|
| A missing file, a missing key or a value of the wrong type stops the process with `configuration error: <reason>` | Running with a partial configuration would hide the error (QR-04) |
| The file is read only at start-up: a change applies when the process is restarted | Simple and predictable; the values do not change while running |
| All the processes of a system use the same file (or copies of it) | The broker, the topic prefix and the periods must agree on both sides of every contract |

**CSV files** (`data/devices.csv`, `data/telemetry.csv`, `data/actuator.csv`; written and read only by
`CsvStorageManager`; FR-06, QR-02, [ADR-0009](adr/ADR-0009-storage-manager-with-a-csv-implementation.md)). They are
also an interface: people and other tools (e.g., a spreadsheet) read them.

| Item | Value |
|---|---|
| Location | `collector.data_dir`, relative to the folder where the collector is started |
| Format | CSV, comma separator, UTF-8, one header row |
| Policy | `telemetry.csv` and `actuator.csv`: append only, never rewritten. `devices.csv`: one row per registered thermostat, rewritten at every registration and removal through a temporary file. All of them survive restarts (QR-02) |

```
devices.csv
device_id,protocol,uri
thermostat-001,MQTT,
thermostat-002,CoAP,coap://127.0.0.1:5683

telemetry.csv                                 actuator.csv
timestamp,device_id,temperature               timestamp,device_id,state
1764410000.0,thermostat-001,20.15             1764410000.0,thermostat-001,OFF
1764410000.4,thermostat-002,19.92             1764410008.0,thermostat-001,WARM
```

| File | Column | Type | Unit / values |
|---|---|---|---|
| `devices.csv` | `device_id` | string | one row per registered thermostat (C-14) |
| | `protocol` | string | `MQTT`, `CoAP` |
| | `uri` | string | `coap://<host>:<port>` for CoAP, empty for MQTT |
| `telemetry.csv` | `timestamp` | float | Unix time, s (time of the measurement) |
| | `device_id` | string | |
| | `temperature` | float | °C |
| `actuator.csv` | `timestamp` | float | Unix time, s (time of the change) |
| | `device_id` | string | |
| | `state` | string | `OFF`, `WARM`, `COLD` |

The rows are written in the order of arrival, which is not always the order of the timestamps (several thermostats, two
protocols).

| Rule | Reason |
|---|---|
| A registration or a removal is written to `devices.csv` **before** the API answers; if the file cannot be written, the registry does not change and the API answers `500` | The answer always tells the truth about the saved registry |
| A temperature or an actuator change is written to its file **before** it is kept in memory; if the file cannot be written, the error is logged and the item is discarded | The files and the memory never disagree |
| At start-up the three files are read once; for each thermostat the last 10 temperatures and actuator changes are kept in memory; invalid rows are skipped and counted in the log | The API returns the saved data after a restart (QR-02), without scanning a growing file at every request |
| An actuator change equal to the last one saved (same thermostat, state and timestamp) is not written | QoS 1 duplicates and the retained state received again at every restart (ADR-0002) |
| The data of thermostats that are not registered (removed ones) are loaded too, but not shown | They come back if the same device id is registered again (FR-17) |
| At start-up `devices.csv` is rewritten with its valid rows | Invalid rows, and files written by an older version without `uri`, are cleaned |

## 4. Classes

The code is organized in sub-packages by responsibility:

| Package | Classes | Used by |
|---|---|---|
| `config` | `SystemConfig` | all the processes |
| `model` | `ActuatorState`, `TemperatureMeasurement`, `ActuatorChange`, `TemperatureStatistics`, `DeviceDescription`, `StorageInfo` | everybody |
| `codec` | `SenmlTemperatureCodec`, `JsonMessageCodec` | MQTT, CoAP, HTTP and client classes |
| `thermostat` | `Thermostat`, `TemperatureModel`, `ThermostatPublisher`, `PeriodicSampler` | all the thermostats |
| `mqtt` | `MqttTopics`, `MqttClientFactory`, `MqttThermostatPublisher`, `MqttCommandHandler`, `MqttCollectorListener` | MQTT thermostats, collector |
| `coap` | `ThermostatCoapSite`, `TemperatureResource`, `ActuatorResource`, `CoapThermostatPublisher`, `CoapCollectorObserver`, `CoapObservationManager` | CoAP thermostats, collector |
| `collector` | `DataCollector`, `StatisticsCalculator`, `StatisticsScheduler` | collector |
| `storage` | `StorageManager`, `InMemoryStorageManager`, `CsvStorageManager`, `CsvFile` | collector |
| `http` | `CollectorHttpApi` | collector |
| `client` | `MqttActuationClient`, `CoapActuationClient` | actuation clients |
| `process` | the five `...Process` classes | entry points |

### 4.1 Thermostat

```mermaid
classDiagram
    class Thermostat {
        +device_id: str
        +model: TemperatureModel
        +publisher: ThermostatPublisher
        +state: ActuatorState
        +measure() TemperatureMeasurement
        +apply_command(command: ActuatorState) bool
        +announce_state() ActuatorChange
    }
    class TemperatureModel {
        +celsius: float
        +rng: Random
        +next_temperature(state: ActuatorState) float
    }
    class ThermostatPublisher {
        <<abstract>>
        +publish_telemetry(measurement: TemperatureMeasurement)
        +publish_actuator_change(change: ActuatorChange)
    }
    class MqttThermostatPublisher {
        +client: mqtt.Client
        +topics: MqttTopics
    }
    class CoapThermostatPublisher {
        +temperature_resource: TemperatureResource
        +actuator_resource: ActuatorResource
    }
    class MqttCommandHandler {
        +thermostat: Thermostat
        +attach(client: mqtt.Client)
        +on_connect(...)
        +on_message(...)
    }
    class PeriodicSampler {
        +thermostat: Thermostat
        +period_s: float
        +start()
        +stop()
    }
    class ThermostatCoapSite {
        +temperature_resource: TemperatureResource
        +actuator_resource: ActuatorResource
        +publisher: CoapThermostatPublisher
        +connect(thermostat: Thermostat)
        +build() Site
    }
    class TemperatureResource {
        +latest: TemperatureMeasurement
        +update(measurement: TemperatureMeasurement)
        +render_get(request) Message
    }
    class ActuatorResource {
        +thermostat: Thermostat
        +latest: ActuatorChange
        +update(change: ActuatorChange)
        +render_get(request) Message
        +render_put(request) Message
    }

    Thermostat --> TemperatureModel
    Thermostat --> ThermostatPublisher
    ThermostatPublisher <|-- MqttThermostatPublisher
    ThermostatPublisher <|-- CoapThermostatPublisher
    MqttCommandHandler --> Thermostat : apply_command
    PeriodicSampler --> Thermostat : measure
    ThermostatCoapSite *-- TemperatureResource
    ThermostatCoapSite *-- ActuatorResource
    ThermostatCoapSite *-- CoapThermostatPublisher
    CoapThermostatPublisher --> TemperatureResource : update
    CoapThermostatPublisher --> ActuatorResource : update
    ActuatorResource --> Thermostat : apply_command
```

`Thermostat` contains the whole behavior of FR-01 ... FR-04 and does not import any network library: it receives a
`ThermostatPublisher`. An MQTT thermostat gives it an `MqttThermostatPublisher` and samples it with a
`PeriodicSampler` (a thread); a CoAP thermostat gives it the `CoapThermostatPublisher` of its `ThermostatCoapSite` and
samples it in the asyncio loop of its CoAP server. Commands arrive from another thread (Paho) or from the CoAP
server: `Thermostat` protects its state with a lock.

### 4.2 Data Collector & Manager

```mermaid
classDiagram
    class DataCollector {
        +storage: StorageManager
        +history_size: int
        +register_device(device: DeviceDescription) bool
        +remove_device(device_id: str) bool
        +add_measurement(measurement, protocol: str)
        +add_actuator_change(change, protocol: str)
        +update_statistics(now: float) list~TemperatureStatistics~
        +devices() list~DeviceDescription~
        +device(device_id: str) DeviceDescription
        +is_registered(device_id: str) bool
        +temperature_history(device_id: str) list~TemperatureMeasurement~
        +actuator_history(device_id: str) list~ActuatorChange~
        +latest_statistics(device_id: str) TemperatureStatistics
        +storage_info() dict~str, StorageInfo~
    }
    class StorageManager {
        <<abstract>>
    }
    class StatisticsCalculator {
        +compute(device_id, samples, timestamp) TemperatureStatistics
    }
    class StatisticsScheduler {
        +period_s: float
        +start()
        +stop()
    }
    class MqttCollectorListener {
        +attach(client: mqtt.Client)
        +on_connect(...)
        +on_message(...)
    }
    class CoapObservationManager {
        +retry_s: float
        +silence_s: float
        +sync_s: float
        +run_forever()
        +manage_forever()
        +synchronize(context: Context)
    }
    class CoapCollectorObserver {
        +device_id: str
        +base_uri: str
        +retry_s: float
        +silence_s: float
        +observe_forever(context: Context)
        +handle(path: str, message: Message)
    }
    class CollectorHttpApi {
        +app: Flask
        +get_devices()
        +get_current_temperature(device_id)
        +get_temperature_history(device_id)
        +get_current_actuator(device_id)
        +get_actuator_history(device_id)
        +get_latest_statistics(device_id)
        +get_storage()
        +post_device()
        +delete_device(device_id)
    }

    DataCollector --> StorageManager : stores and reads
    DataCollector --> StatisticsCalculator
    StatisticsScheduler --> DataCollector : update_statistics
    MqttCollectorListener --> DataCollector : add_...
    CoapObservationManager "1" *-- "0..*" CoapCollectorObserver : one per registered CoAP thermostat
    CoapObservationManager --> DataCollector : devices
    CoapCollectorObserver --> DataCollector : add_...
    CollectorHttpApi --> DataCollector : register, remove, read
```

`DataCollector` contains the logic of the collector: it registers and removes the thermostats, accepts only the data of
the registered ones (through the protocol they were registered with; the others raise `ValueError`, logged and discarded
by the input), ignores a duplicate actuator change, and computes the statistics on the last 10 temperatures. The inputs
(`MqttCollectorListener`, the `CoapCollectorObserver`s), the timer (`StatisticsScheduler`) and the API
(`CollectorHttpApi`) only call its methods. `CoapObservationManager` reads the registry every second and keeps one
`CoapCollectorObserver` for each registered CoAP thermostat ([The Observation of a Registered CoAP
Thermostat](#72-the-observation-of-a-registered-coap-thermostat),
[ADR-0010](adr/ADR-0010-thermostat-registry-and-coap-observations.md)). `DataCollector` keeps no data of its own and
does not know where they are kept: it receives a `StorageManager` (see [Storage](#43-storage)) and uses only its
methods.

### 4.3 Storage

```mermaid
classDiagram
    class StorageManager {
        <<abstract>>
        +store_device_description(description: DeviceDescription) bool
        +remove_device_description(device_id: str) bool
        +get_device_description(device_id: str) DeviceDescription
        +get_all_device_descriptions() list~DeviceDescription~
        +store_measurement(measurement: TemperatureMeasurement)
        +get_measurements(device_id: str, count: int) list~TemperatureMeasurement~
        +store_actuator_change(change: ActuatorChange)
        +get_actuator_changes(device_id: str, count: int) list~ActuatorChange~
        +store_statistics(statistics: TemperatureStatistics)
        +get_latest_statistics(device_id: str) TemperatureStatistics
        +get_storage_info() dict~str, StorageInfo~
    }
    class InMemoryStorageManager {
        +capacity: int
    }
    class CsvStorageManager {
        +devices_file: CsvFile
        +telemetry_file: CsvFile
        +actuator_file: CsvFile
        +cache: InMemoryStorageManager
    }
    class CsvFile {
        +path: Path
        +header: list~str~
        +append(row: list~str~)
        +rewrite(rows: list)
        +read_rows() list
        +info() StorageInfo
    }

    StorageManager <|-- InMemoryStorageManager
    StorageManager <|-- CsvStorageManager
    CsvStorageManager *-- "3" CsvFile
    CsvStorageManager *-- InMemoryStorageManager : last 10 items per thermostat
```

`StorageManager` plays the same role as the `StorageManager` of the *Python OOP* laboratory: it centralizes the
methods to store and retrieve the data and **hides how they are kept**. Its methods use the DTOs of `model`; the base
class only defines them (each one raises `NotImplementedError`), and the subclasses implement them
([ADR-0009](adr/ADR-0009-storage-manager-with-a-csv-implementation.md)):

| Class | How it keeps the data | Used by |
|---|---|---|
| `InMemoryStorageManager` | Dictionaries indexed by device id; only the last `capacity` temperatures and actuator changes of each thermostat; lost when the process stops; no files (`get_storage_info` is empty) | `CsvStorageManager`, as its memory; also usable alone, e.g., to run the collector without files |
| `CsvStorageManager` | The three CSV files of [Files Read and Written by the System](#32-files-read-and-written-by-the-system) (through `CsvFile`, which knows rows of strings, not DTOs) plus an `InMemoryStorageManager` for the last values, filled from the files at start-up | `DataCollectorProcess` |

`DataCollectorProcess` is the only class that chooses the implementation: replacing the CSV files with a database
would mean writing a third subclass and changing that one line. The storage is called by several threads (Paho, CoAP,
scheduler, HTTP server): every implementation protects its data with a lock and returns **copies**.

### 4.4 Configuration, Codecs and Clients

```mermaid
classDiagram
    class SystemConfig {
        +broker_host: str
        +broker_port: int
        +topic_prefix: str
        +sample_period_s: float
        +command_timeout_s: float
        +http_port: int
        +...
        +load(path: Path)$ SystemConfig
        +load_or_exit(path: Path)$ SystemConfig
    }
    class MqttActuationClient {
        +device_id: str
        +state: ActuatorState
        +send_command(state: ActuatorState)
        +confirm(state: ActuatorState, timeout_s: float) float
        +on_connect(...)
        +on_message(...)
    }
    class CoapActuationClient {
        +device_id: str
        +base_uri: str
        +state: ActuatorState
        +send_command(state: ActuatorState) Code
        +confirm(state: ActuatorState, timeout_s: float) float
        +observe_actuator()
    }
```

`SystemConfig` has one attribute for each key of `config.json` (see
[Files Read and Written by the System](#32-files-read-and-written-by-the-system); only some are shown). `load` raises
`ValueError` for a missing or wrong value; `load_or_exit`, used by the processes, turns it into an exit with the reason.
The processes receive a `SystemConfig` and pass the values to the other classes: no other class reads the file. The
identity of a thermostat (`--id`, `--host`, `--port`, `--uri`) is read by each process from its command line
([ADR-0011](adr/ADR-0011-thermostat-identity-on-the-command-line.md)) and passed to its constructor.

`confirm` returns the seconds elapsed since the last `send_command`, or `None` when the requested state is not
confirmed in time (FR-15). The state is the last one received on C-02 or C-05, so a command for the current state
is confirmed at once.

| Class | Responsibility | Main methods |
|---|---|---|
| `SenmlTemperatureCodec` | SenML+JSON packs of one thermostat (one or many records) | `encode(measurements)`, `decode(text)` |
| `JsonMessageCodec` | Commands, actuator changes and descriptions of thermostats (C-14) | `encode_command`, `decode_command`, `encode_actuator_change`, `decode_actuator_change`, `decode_device`, `device_to_dict` |
| `MqttTopics` | Build and parse the topics, with the prefix of the configuration | `telemetry(id)`, `actuator(id)`, `command(id)`, `parse(topic)` |

## 5. Interactions

The diagrams use two levels of detail: **system** diagrams show processes and external systems, and must agree with
the [contracts](03-contracts.md); **internal** diagrams show the classes inside a component, and must agree with the
class diagrams of [Classes](#4-classes).

| Section | Level | Scenario | Requirements | Contracts |
|---|---|---|---|---|
| 5.1 | System | MQTT telemetry, from a thermostat to the CSV file; a thermostat not registered | FR-02, FR-06, FR-07 | C-01 |
| 5.2 | Internal | The same telemetry, through the classes and the storage | FR-02, FR-06, FR-07, FR-09 | C-01 |
| 5.3 | System | A command over MQTT, confirmed or not | FR-04, FR-14, FR-15, QR-01 | C-02, C-03 |
| 5.4 | System | A command over CoAP, with Observe | FR-04, FR-05, FR-14, FR-15 | C-05, C-06 |
| 5.5 | Internal | Statistics every 10 s, through the storage | FR-08 | - |
| 5.6 | System | A CoAP thermostat is not reachable, or restarts (failure) | QR-03 | C-04, C-05 |
| 5.7 | System | A CoAP thermostat is registered, then removed | FR-16 ... FR-18 | C-04, C-05, C-14, C-15 |
| 5.8 | Internal | A registration, through the classes and the storage | FR-16, FR-18 | C-14 |

### 5.1 System: MQTT Telemetry, from the Thermostat to the CSV File

```mermaid
sequenceDiagram
    participant T1 as thermostat-001 (registered)
    participant T9 as thermostat-009 (not registered)
    participant B as MQTT broker
    participant DC as Data Collector & Manager
    participant F as telemetry.csv

    loop every 2 s
        T1->>B: C-01 thermostats/thermostat-001/telemetry (SenML, QoS 0)
        B->>DC: C-01 (subscription thermostats/+/telemetry)
        alt valid
            DC->>F: append timestamp, device_id, temperature
        else invalid (FR-07)
            DC->>DC: log and discard
        end
        T9->>B: C-01 thermostats/thermostat-009/telemetry
        B->>DC: C-01
        DC->>DC: not registered (FR-07): log and discard
    end
```

### 5.2 Internal: the Same Telemetry, through the Classes

```mermaid
sequenceDiagram
    participant S as PeriodicSampler
    participant T as Thermostat
    participant P as MqttThermostatPublisher
    participant B as MQTT broker
    participant L as MqttCollectorListener
    participant D as DataCollector
    participant M as CsvStorageManager
    participant F as CsvFile (telemetry)
    participant C as InMemoryStorageManager

    loop every 2 s
        S->>T: measure()
        T->>T: model.next_temperature(state)
        T->>P: publish_telemetry(measurement)
        P->>B: thermostats/thermostat-001/telemetry (SenML, QoS 0)
        B->>L: on_message
        L->>L: decode SenML, check device id
        alt valid payload
            L->>D: add_measurement(measurement, "MQTT")
            D->>M: get_device_description(thermostat-001)
            M-->>D: DeviceDescription(thermostat-001, MQTT)
            alt registered as MQTT
                D->>M: store_measurement(measurement)
                M->>F: append(timestamp, device_id, temperature)
                M->>C: store_measurement(measurement) (keeps the last 10)
            else not registered, or registered as CoAP (FR-07)
                D-->>L: ValueError
                L->>L: log and discard
            end
        else invalid payload (FR-07)
            L->>L: log and discard
        end
    end
```

### 5.3 System: a Command over MQTT, Confirmed or Not

```mermaid
sequenceDiagram
    actor O as Operator
    participant C as MQTT actuation client
    participant B as MQTT broker
    participant T1 as thermostat-001
    participant DC as Data Collector & Manager

    O->>C: warm
    C->>B: C-03 thermostats/thermostat-001/command {"command": "WARM"} (QoS 1)
    alt thermostat running, state changes
        B->>T1: C-03 command
        T1->>B: C-02 thermostats/thermostat-001/actuator {"state": "WARM", ...} (QoS 1, retained)
        B->>C: C-02 actuator change
        C->>O: [actuator] thermostat-001 is WARM
        C->>O: [confirmed] thermostat-001 is WARM (0.003 s after the command)
        B->>DC: C-02 (saved in actuator.csv)
    else thermostat running, already WARM
        B->>T1: C-03 command
        Note over T1: nothing is published (FR-04)
        C->>O: [confirmed] ... (the known state is already WARM)
    else thermostat stopped
        Note over C: no C-02 with WARM within 1 s (FR-15)
        C->>O: [warning] thermostat-001 did not confirm WARM within 1.0 s
    end
```

### 5.4 System: a Command over CoAP, with Observe

```mermaid
sequenceDiagram
    actor O as Operator
    participant C as CoAP actuation client
    participant T2 as thermostat-002
    participant DC as Data Collector & Manager

    C->>T2: C-05 GET /actuator (observe)
    T2-->>C: 2.05 {"state": "OFF", ...}
    DC->>T2: C-05 GET /actuator (observe)
    T2-->>DC: 2.05 {"state": "OFF", ...}
    O->>C: cold
    C->>T2: C-06 PUT /actuator {"command": "COLD"}
    alt valid command
        T2-->>C: 2.04 Changed
        T2-->>C: C-05 notification {"state": "COLD", ...}
        T2-->>DC: C-05 notification {"state": "COLD", ...}
        C->>O: [confirmed] thermostat-002 is COLD (0.003 s after the command)
    else invalid body (FR-05)
        T2-->>C: 4.00 Bad Request
        Note over C,T2: no notification, no confirmation waited for
    end
```

Inside `thermostat-002`, `ActuatorResource.render_put` calls `Thermostat.apply_command`, which calls
`CoapThermostatPublisher.publish_actuator_change`, which updates `ActuatorResource`: the update notifies the observers.

### 5.5 Internal: Statistics every 10 s

```mermaid
sequenceDiagram
    participant S as StatisticsScheduler
    participant D as DataCollector
    participant M as StorageManager
    participant C as StatisticsCalculator

    loop every 10 s
        S->>D: update_statistics()
        D->>M: get_all_device_descriptions()
        loop for each thermostat
            D->>M: get_measurements(device_id, 10)
            D->>C: compute(device_id, samples, now)
            alt at least one sample
                C-->>D: TemperatureStatistics
                D->>M: store_statistics(statistics)
            else no samples
                C-->>D: None (previous statistics kept)
            end
        end
    end
```

### 5.6 System: the CoAP Thermostat Is Not Reachable, or Restarts

```mermaid
sequenceDiagram
    participant DC as Data Collector & Manager
    participant T2 as thermostat-002

    DC->>T2: C-04 GET /temperature (observe), C-05 GET /actuator (observe)
    Note over T2: not started yet
    DC-->>DC: network error: log, wait 5 s
    DC->>T2: C-04, C-05 GET (observe)
    T2-->>DC: 2.05 latest temperature, 2.05 actuator state
    loop every 2 s
        T2-->>DC: C-04 notification
    end
    Note over T2: restarted: the new process does not know its observers
    DC-->>DC: no notification of /temperature for 6 s: log, wait 5 s
    DC->>T2: C-04, C-05 GET (observe)
    T2-->>DC: 2.05 latest temperature, 2.05 actuator state
```

### 5.7 System: a CoAP Thermostat Is Registered, then Removed

```mermaid
sequenceDiagram
    actor O as Operator / other application
    participant DC as Data Collector & Manager
    participant F as devices.csv
    participant T4 as thermostat-004 (CoAP, port 5684)

    Note over T4: already running (started with --id thermostat-004 --port 5684)
    O->>DC: C-14 POST /api/devices {"id": "thermostat-004", "protocol": "CoAP", "uri": "coap://127.0.0.1:5684"}
    alt valid, not registered yet
        DC->>F: append thermostat-004,CoAP,coap://127.0.0.1:5684
        DC-->>O: 201 {"id": "thermostat-004", ...}
        Note over DC: within 1 s the observation starts
        DC->>T4: C-04, C-05 GET (observe)
        T4-->>DC: 2.05 latest temperature, actuator state
        loop every 2 s
            T4-->>DC: C-04 notification (saved)
        end
    else already registered
        DC-->>O: 409
    else invalid (no uri, wrong id, ...)
        DC-->>O: 400
    end
    O->>DC: C-15 DELETE /api/devices/thermostat-004
    DC->>F: rewrite without thermostat-004
    DC-->>O: 204
    Note over DC: within 1 s the observation stops; a late notification is discarded (FR-07)
    O->>DC: GET /api/devices/thermostat-004/temperature/current
    DC-->>O: 404 (the rows already saved stay in telemetry.csv)
```

### 5.8 Internal: a Registration, through the Classes and the Storage

```mermaid
sequenceDiagram
    participant H as CollectorHttpApi
    participant J as JsonMessageCodec
    participant D as DataCollector
    participant M as CsvStorageManager
    participant F as CsvFile (devices)
    participant G as CoapObservationManager

    H->>J: decode_device(body)
    alt invalid
        J-->>H: ValueError
        H-->>H: 400
    else valid
        J-->>H: DeviceDescription
        H->>D: register_device(device)
        D->>M: store_device_description(device)
        alt already registered
            M-->>D: False
            D-->>H: False
            H-->>H: 409
        else new
            M->>F: append(device_id, protocol, uri)
            M-->>D: True
            D-->>H: True
            H-->>H: 201
        end
    end
    loop every 1 s (in the CoAP thread)
        G->>D: devices()
        G->>G: start an observer for each new CoAP thermostat,<br/>stop the observer of each removed one
    end
```

The API and `CoapObservationManager` never call each other: the registry in the storage is the only thing they share.
If `devices.csv` cannot be written, `store_device_description` raises `OSError` and the API answers `500`.

## 6. Actuator States

```mermaid
stateDiagram-v2
    [*] --> OFF: start (FR-01)
    OFF --> WARM: command WARM
    OFF --> COLD: command COLD
    WARM --> OFF: command OFF
    WARM --> COLD: command COLD
    COLD --> OFF: command OFF
    COLD --> WARM: command WARM
    note right of WARM: every 2 s +0.5 C (max 35 C)
    note right of COLD: every 2 s -0.5 C (min 5 C)
    note right of OFF: every 2 s a random change of at most 0.1 C
```

**Transition table** (one row per state, one column per event; `-` = the state does not change and nothing is
notified):

| State \ Event | command `OFF` | command `WARM` | command `COLD` | invalid command | measurement (every 2 s) |
|---|---|---|---|---|---|
| **OFF** | - | WARM, notified | COLD, notified | -, logged (FR-05) | -, random change ±0.1 °C |
| **WARM** | OFF, notified | - | COLD, notified | -, logged (FR-05) | -, +0.5 °C (max 35 °C) |
| **COLD** | OFF, notified | WARM, notified | - | -, logged (FR-05) | -, -0.5 °C (min 5 °C) |

The diagonal (a command equal to the current state) is the case that the diagram leaves implicit: it is not a
transition, so nothing is notified (FR-04), and the actuation client confirms the command from the state it already
knows (FR-15). Every real transition is notified with an `ActuatorChange` (C-02 over MQTT, C-05 over CoAP). The
temperature is an attribute of `TemperatureModel`, not a state.

## 7. Registration and CoAP Observation in the Collector

### 7.1 A Thermostat in the Registry

```mermaid
stateDiagram-v2
    direction LR
    [*] --> NotRegistered
    NotRegistered --> Registered: C-14 POST, valid (201)
    Registered --> NotRegistered: C-15 DELETE (204)
    note right of Registered
        messages accepted, data shown,
        CoAP thermostat observed
    end note
    note left of NotRegistered
        messages discarded and logged,
        data not shown (404), saved rows kept
    end note
```

| State \ Event | C-14 POST (valid) | C-14 POST (invalid) | C-15 DELETE | message of the thermostat | collector restarted |
|---|---|---|---|---|---|
| **Not registered** | Registered, `201` | -, `400` | -, `404` | -, logged and discarded (FR-07) | - |
| **Registered** | -, `409` | -, `400` | Not registered, `204` | -, accepted if it arrives through the registered protocol | Registered (`devices.csv`, QR-02) |

The registry is the only state of the collector that someone outside changes; the transitions are saved in
`devices.csv` before the answer. Registering the same device id again after a removal returns its saved data
(FR-17).

### 7.2 The Observation of a Registered CoAP Thermostat

`CoapObservationManager` keeps one `CoapCollectorObserver` for each thermostat registered as `CoAP`: every second
(`periods.coap_sync_s`) it starts the observer of a new thermostat and cancels the observer of a removed one
([ADR-0010](adr/ADR-0010-thermostat-registry-and-coap-observations.md)). Each observer observes `/temperature` and
`/actuator` of its thermostat together: when one observation fails, the other is cancelled too, and both start again
([ADR-0003](adr/ADR-0003-collector-observes-the-coap-thermostat.md), QR-03).

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Requesting: thermostat registered (or collector started)
    Requesting --> Observing: 2.05 from both resources
    Requesting --> Waiting: network error, or answer not 2.05
    Observing --> Observing: notification (data to DataCollector)
    Observing --> Waiting: observation ended or error
    Observing --> Waiting: no notification of /temperature for 6 s
    Waiting --> Requesting: after 5 s
    Requesting --> [*]: thermostat removed
    Observing --> [*]: thermostat removed
    Waiting --> [*]: thermostat removed
```

| State \ Event | 2.05 answer or notification | network error, answer not 2.05 | observation ended | no `/temperature` for 6 s | 5 s elapsed | thermostat removed (C-15) |
|---|---|---|---|---|---|---|
| **Requesting** | Observing | Waiting, logged | - | - | - | observer cancelled |
| **Observing** | Observing, data passed to `DataCollector` | Waiting, logged | Waiting, logged | Waiting, logged | - | observer cancelled |
| **Waiting** | - | - | - | - | Requesting | observer cancelled |

The column "no `/temperature` for 6 s" was added while filling the table: a CoAP server that restarts does not know
its old observers, and the client is not told. Without that column the collector stayed in *Observing* forever,
receiving nothing. Only `/temperature` is checked, because it is notified every 2 s; `/actuator` is notified only when
the state changes, so its silence is normal. The last column is valid in every state: it is one column instead of
three arrows. The periods are `periods.coap_silence_s`, `periods.coap_retry_s` and `periods.coap_sync_s` of
`config.json`.

## 8. Statistics Computation

```mermaid
flowchart TD
    START([every 10 s]) --> NEXT{"another registered<br/>thermostat?"}
    NEXT -->|"no"| END([done])
    NEXT -->|"yes"| SAMPLES["take the last samples<br/>(at most 10)"]
    SAMPLES --> ANY{"at least<br/>one sample?"}
    ANY -->|"no"| NEXT
    ANY -->|"yes"| COMPUTE["mean = fmean(values)<br/>std_dev = pstdev(values)<br/>sample_count = len(values)"]
    COMPUTE --> STORE["replace the latest statistics<br/>of the thermostat"]
    STORE --> NEXT
```

The standard deviation is computed over exactly the samples taken (Python `statistics.pstdev`): with one sample it is
`0.0`. Mean and standard deviation are rounded to 3 decimals.

## 9. Traceability

Each requirement, with the components and classes that realize it, the contracts and decisions involved, and the
[increment](04-implementation-plan.md) where it is built.

| Requirement | Components | Main classes | Contracts | ADRs | Increment |
|---|---|---|---|---|---|
| FR-01 | thermostats | `Thermostat`, `ActuatorState` | C-02, C-05 | ADR-0001 | 2, 3 |
| FR-02 | thermostats | `Thermostat`, `PeriodicSampler`, `MqttThermostatPublisher`, `TemperatureResource`, the thermostat processes | C-01, C-04 | ADR-0001, ADR-0003, ADR-0011 | 1, 3, 10 |
| FR-03 | thermostats | `TemperatureModel` | - | - | 1 |
| FR-04 | thermostats | `Thermostat`, `MqttCommandHandler`, `ActuatorResource` | C-02, C-03, C-05, C-06 | ADR-0001, ADR-0002 | 2, 3 |
| FR-05 | thermostats | `JsonMessageCodec`, `MqttCommandHandler`, `ActuatorResource` | C-03, C-06 | - | 2, 3 |
| FR-06 | collector | `DataCollector`, `CsvStorageManager`, `CsvFile` | C-01, C-02, C-04, C-05 | ADR-0009 | 1, 2, 4, 9 |
| FR-07 | collector | `MqttCollectorListener`, `CoapCollectorObserver`, codecs, `DataCollector` (registration check) | C-01, C-02, C-04, C-05 | ADR-0006, ADR-0010 | 7, 10 |
| FR-08 | collector | `StatisticsScheduler`, `StatisticsCalculator`, `DataCollector`, `StorageManager` | - | ADR-0005 | 5, 9 |
| FR-09 | collector | `CollectorHttpApi`, `StorageManager` | C-08, C-09 | ADR-0006, ADR-0009 | 6, 9 |
| FR-10 | collector | `CollectorHttpApi`, `StorageManager` | C-10, C-11 | ADR-0009 | 6, 9 |
| FR-11 | collector | `CollectorHttpApi` | C-12 | ADR-0005 | 6 |
| FR-12 | collector | `CollectorHttpApi`, `CsvStorageManager`, `CsvFile` | C-13 | ADR-0009 | 6, 9 |
| FR-13 | collector | `CollectorHttpApi`, `DataCollector`, `StorageManager` | C-07 ... C-12 | ADR-0009, ADR-0010 | 6, 9, 10 |
| FR-14 | actuation clients | `MqttActuationClient`, `CoapActuationClient`, the client processes | C-02, C-03, C-05, C-06 | ADR-0002, ADR-0011 | 2, 3, 10 |
| FR-15 | actuation clients | `MqttActuationClient`, `CoapActuationClient` | C-02, C-03, C-05, C-06 | - | 8 |
| FR-16 | collector | `CollectorHttpApi`, `JsonMessageCodec`, `DataCollector`, `CsvStorageManager` | C-14 | ADR-0010 | 10 |
| FR-17 | collector | `CollectorHttpApi`, `DataCollector`, `CsvStorageManager`, `CsvFile` | C-15 | ADR-0010 | 10 |
| FR-18 | collector | `CoapObservationManager`, `CoapCollectorObserver`, `MqttCollectorListener` | C-01, C-02, C-04, C-05 | ADR-0003, ADR-0010 | 10 |
| QR-01 | actuation clients, thermostats | `confirm` of the clients | C-02, C-03, C-05, C-06 | ADR-0002 | 8 |
| QR-02 | collector | `CsvStorageManager`, `InMemoryStorageManager` | C-07 ... C-14 | ADR-0009, ADR-0010 | 7, 9, 10 |
| QR-03 | collector, thermostats | `MqttClientFactory` (`connect_async`), `CoapCollectorObserver`, `CoapObservationManager` | C-01 ... C-05 | ADR-0003, ADR-0010 | 7, 8, 10 |
| QR-04 | all | `SystemConfig`, the processes (`--id`, `--config`) | - | ADR-0008, ADR-0011 | 8, 10 |
| QR-05 | collector | `DataCollector`, `CsvStorageManager`, `CoapObservationManager` | C-01, C-04 | ADR-0010 | 10 |

Every requirement is realized by at least one class and built in at least one increment. The classes not listed (the
DTOs of `model`, `ThermostatPublisher`, `MqttTopics`, `ThermostatCoapSite`, `CoapThermostatPublisher`, the processes)
support several requirements at once: their role is described in [Classes](#4-classes).

---

[← 01 - Requirements](01-requirements.md) · [↑ Smart Thermostat](../README.md) · [03 - Contracts →](03-contracts.md)
