# 07 - Software Design

[← 06 - Contracts](06-contracts.md) · [↑ Smart Thermostat](../../README.md) · [08 - Implementation Plan →](08-implementation-plan.md)

How the code realizes the components of [ARCH.2](04-architecture.md#2-components), the data of [DM](05-data-model.md) and the contracts of [CTR](06-contracts.md): packages, classes,
and how the classes work together in each phase. The constraints of [REQ.4](02-requirements.md#4-constraints) apply here: Python 3.12, `src/` layout,
type hints, plain classes; Paho for MQTT, aiocoap for CoAP, Flask and Flask-RESTful for HTTP (CON-01, CON-02).

The document follows the same order as the contracts: the parts shared by everybody, the data collector, then the MQTT
and the CoAP thermostat.

In the class diagrams, values (`str`, `float`, enumerations, data classes) are written as **attributes**; the objects
that a class works with are drawn as **associations**, with the name of the attribute on the arrow. A filled diamond
(◆, composition) means that the other object belongs only to that class and lives as long as it; a plain arrow means
that the object is shared, or belongs to someone else. Each attribute appears once, in one of the two forms.

## 1. Code Structure

### 1.1 Folders

One Python package, `smart_thermostat`, in the `src/` layout, divided by responsibility:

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
├── http/         HTTP interface of the collector: one Flask-RESTful class per resource
├── client/       command tools
└── process/      one entry point for each program
```

**Dependency rule:** `model` imports nothing of the project; `thermostat`, `collector` and `storage` import only
`model` (and `storage`, for the collector); the network libraries are used only in `mqtt`, `coap`, `http` and
`client`. So the logic of the thermostat and of the collector can be tested without any network ([ADR-0001](adr/ADR-0001.md),
[ADR-0004](adr/ADR-0004.md)). `process` is the only package that imports all the others.

### 1.2 From Components to Classes

Each program of [ARCH.2](04-architecture.md#2-components) is a class with a `run()` method in the package `process`, which reads the settings and the
command line, builds the other classes and starts them.

| Component | Program class | Main classes | Described in |
|---|---|---|---|
| MQTT thermostat | `MqttThermostatProcess` | `Thermostat`, `MqttThermostatPublisher`, `MqttCommandHandler` | [SWD.3](#3-thermostat-logic), [SWD.5](#5-mqtt-thermostat) |
| CoAP thermostat | `CoapThermostatProcess` | `Thermostat`, `ThermostatCoapSite`, `TemperatureResource`, `ActuatorResource` | [SWD.3](#3-thermostat-logic), [SWD.6](#6-coap-thermostat) |
| Data collector | `DataCollectorProcess` | `DataCollector`, `CsvStorageManager`, the HTTP resources, `MqttCollectorListener`, `CoapObservationManager` | [SWD.4](#4-data-collector), [SWD.5](#5-mqtt-thermostat), [SWD.6](#6-coap-thermostat) |
| MQTT command tool | `MqttCommandToolProcess` | `MqttCommandTool` | [SWD.5](#5-mqtt-thermostat) |
| CoAP command tool | `CoapCommandToolProcess` | `CoapCommandTool` | [SWD.6](#6-coap-thermostat) |

## 2. Shared Parts

### 2.1 Data Classes

The package `model` has one class for each entity of [DM.1](05-data-model.md#1-entities), with the same fields. They are plain, immutable classes,
used everywhere: the codecs turn them into messages and back, the storage keeps them.

```mermaid
classDiagram
    class ActuatorState {
        <<enumeration>>
        OFF
        WARM
        COLD
    }
    class DeviceDescription {
        +device_id: str
        +protocol: str
        +uri: str | None
    }
    class TemperatureMeasurement {
        +device_id: str
        +temperature: float
        +timestamp: float
    }
    class ActuatorStatus {
        +device_id: str
        +state: ActuatorState
        +timestamp: float
    }
    class TemperatureStatistics {
        +device_id: str
        +mean: float
        +std_dev: float
        +sample_count: int
        +timestamp: float
    }
```

| Entity of DM | Class |
|---|---|
| Thermostat | `DeviceDescription` |
| Temperature | `TemperatureMeasurement` |
| Actuator status | `ActuatorStatus`, with an `ActuatorState` |
| Temperature statistics | `TemperatureStatistics` |

A command is not a class: it is an `ActuatorState`.

### 2.2 Codecs

The package `codec` realizes the encodings of [CTR.1](06-contracts.md#1-encoding-of-the-data). A codec raises `ValueError` for every invalid input: the class
that receives a message logs it and discards it.

| Class | Encodes and decodes | Main methods |
|---|---|---|
| `SenmlMessageCodec` | Temperatures, one or many ([CTR.1.1](06-contracts.md#11-temperature)) | `encode(measurements)`, `decode(text)` |
| `JsonMessageCodec` | Actuator statuses, commands, thermostats ([CTR.1.2](06-contracts.md#12-actuator-status), [CTR.1.3](06-contracts.md#13-command), [CTR.1.4](06-contracts.md#14-thermostat)) | `encode_actuator_status`, `decode_actuator_status`, `encode_command`, `decode_command`, `decode_device`, `device_to_dict` |

### 2.3 Configuration

The configuration file of [ADR-0008](adr/ADR-0008.md), `config.json`, read at start-up by every program from the folder where it is
started, or from the file given with `--config`:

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

| Key | Meaning | Used by |
|---|---|---|
| `mqtt.host`, `mqtt.port` | Address of the broker | MQTT programs |
| `mqtt.topic_prefix` | First level of the topics ([CTR.2.1](06-contracts.md#21-rules)) | MQTT programs |
| `periods.sample_s` | Period of the measurements | Thermostats |
| `periods.statistics_s` | Period of the temperature statistics | Collector |
| `periods.history_size` | Values kept in memory for each thermostat | Collector |
| `periods.coap_sync_s` | How often the observations are compared with the registrations ([SWD.6.2](#62-following-the-registrations)) | Collector |
| `periods.coap_retry_s` | Wait before observing again ([SWD.6.5](#65-failures-and-recovery)) | Collector |
| `periods.coap_silence_s` | Silence after which an observation is considered lost ([SWD.6.5](#65-failures-and-recovery)) | Collector |
| `periods.command_timeout_s` | Maximum wait for the confirmation of a command | Command tools |
| `collector.http_host`, `collector.http_port` | Address of the HTTP interface | Collector |
| `collector.data_dir`, `collector.devices_csv`, `collector.telemetry_csv`, `collector.actuator_csv` | Folder and names of the data files ([DM.3](05-data-model.md#3-data-files)) | Collector |

```mermaid
classDiagram
    class SystemConfig {
        +broker_host: str
        +broker_port: int
        +topic_prefix: str
        +sample_period_s: float
        +...
        +load(path: Path)$ SystemConfig
        +load_or_exit(path: Path)$ SystemConfig
    }
```

`SystemConfig` has one attribute for each key. `load` raises `ValueError` for a missing file, a missing key or a
value of the wrong type; `load_or_exit`, used by the programs, stops the program with the reason. No other class
reads the file: the programs pass the values to the constructors. The identity of a thermostat is read from the
command line ([ADR-0009](adr/ADR-0009.md)): `--id` for every thermostat and command tool, `--host` and `--port` for a CoAP thermostat,
`--uri` for the CoAP command tool.

## 3. Thermostat Logic

### 3.1 Classes

The behavior shared by both kinds of thermostats ([ADR-0001](adr/ADR-0001.md)).

```mermaid
classDiagram
    class Thermostat {
        +device_id: str
        +state: ActuatorState
        +measure() TemperatureMeasurement
        +apply_command(command: ActuatorState) bool
        +announce_state() ActuatorStatus
    }
    class TemperatureModel {
        +celsius: float
        +next_temperature(state: ActuatorState) float
    }
    class ThermostatPublisher {
        <<abstract>>
        +publish_telemetry(measurement: TemperatureMeasurement)
        +publish_actuator_status(status: ActuatorStatus)
    }
    Thermostat *-- "1" TemperatureModel : model
    Thermostat --> "1" ThermostatPublisher : publisher
```

`Thermostat` imports no network library: it receives a `ThermostatPublisher`, the abstract output of [ADR-0001](adr/ADR-0001.md). The
MQTT thermostat gives it a publisher that publishes on the broker ([SWD.5](#5-mqtt-thermostat)); the CoAP thermostat
gives it a publisher that updates its resources ([SWD.6](#6-coap-thermostat)). The commands arrive from a thread of
the network library while the thermostat measures: `Thermostat` protects its state with a lock.

### 3.2 Actuator States

```mermaid
stateDiagram-v2
    [*] --> OFF: start
    OFF --> WARM: command WARM
    OFF --> COLD: command COLD
    WARM --> OFF: command OFF
    WARM --> COLD: command COLD
    COLD --> OFF: command OFF
    COLD --> WARM: command WARM
    note right of WARM: every 2 s +0.5 C, at most 35 C
    note right of COLD: every 2 s -0.5 C, at least 5 C
    note right of OFF: every 2 s a random change of at most 0.1 C
```

| State \ Event | command `OFF` | command `WARM` | command `COLD` | invalid command |
|---|---|---|---|---|
| **OFF** | — | WARM, published | COLD, published | —, logged |
| **WARM** | OFF, published | — | COLD, published | —, logged |
| **COLD** | OFF, published | WARM, published | — | —, logged |

The diagonal is the case that the diagram leaves implicit: a command equal to the current state is not a transition,
so nothing is published (FR-04). `apply_command` returns whether the state changed. Every real transition is
published as an `ActuatorStatus`.

## 4. Data Collector

### 4.1 Classes

The core of the collector of [ARCH.2](04-architecture.md#2-components), which knows no protocol.

```mermaid
classDiagram
    class DataCollector {
        +register_device(device: DeviceDescription) bool
        +remove_device(device_id: str) bool
        +add_measurement(measurement, protocol: str)
        +add_actuator_status(status, protocol: str)
        +update_statistics(now: float) list~TemperatureStatistics~
        +devices() list~DeviceDescription~
        +device(device_id: str) DeviceDescription
        +temperature_history(device_id: str) list~TemperatureMeasurement~
        +actuator_history(device_id: str) list~ActuatorStatus~
        +latest_statistics(device_id: str) TemperatureStatistics
    }
    class StorageManager {
        <<abstract>>
    }
    DataCollector --> "1" StorageManager : storage
```

`DataCollector` decides what is accepted: the data of a thermostat that is not registered, or that arrive through
the other protocol, raise `ValueError`, and the input that received them logs and discards them. It also ignores an
actuator status equal to the last one saved ([DM.3.2](05-data-model.md#32-rules)). It keeps no data of its own: everything goes through the
`StorageManager`. The inputs, the HTTP resources ([SWD.4.4](#44-http-resources-in-the-code)) and a timer thread of `DataCollectorProcess`, which calls `update_statistics` every 10 s, only call its methods.

### 4.2 Storage

The storage manager of [ADR-0004](adr/ADR-0004.md).

```mermaid
classDiagram
    class StorageManager {
        <<abstract>>
        +store_device_description(description) bool
        +remove_device_description(device_id) bool
        +get_device_description(device_id) DeviceDescription
        +get_all_device_descriptions() list
        +store_measurement(measurement)
        +get_measurements(device_id, count) list
        +store_actuator_status(status)
        +get_actuator_statuses(device_id, count) list
        +store_statistics(statistics)
        +get_latest_statistics(device_id) TemperatureStatistics
    }
    class InMemoryStorageManager {
        +capacity: int
    }
    class CsvStorageManager
    class CsvFile {
        +path: Path
        +append(row)
        +rewrite(rows)
        +read_rows() list
    }
    StorageManager <|-- InMemoryStorageManager
    StorageManager <|-- CsvStorageManager
    CsvStorageManager *-- "3" CsvFile : devices_file, telemetry_file, actuator_file
    CsvStorageManager *-- "1" InMemoryStorageManager : cache
```

| Class | How it keeps the data |
|---|---|
| `InMemoryStorageManager` | Dictionaries by `device_id`, with the last `capacity` temperatures and actuator statuses of each thermostat; lost when the program stops |
| `CsvStorageManager` | The three files of [DM.3](05-data-model.md#3-data-files), through `CsvFile`, plus an `InMemoryStorageManager` for the last values, filled from the files at start-up |
| `CsvFile` | One CSV file, as rows of strings: `append` for the temperatures and the statuses, `rewrite` for the registered thermostats, through a temporary file and `os.replace` ([ADR-0005](adr/ADR-0005.md)) |

`DataCollectorProcess` is the only class that chooses `CsvStorageManager`. The storage is called by several threads
(MQTT, CoAP, timer, HTTP): every implementation protects its data with a lock and returns copies.

### 4.3 RESTful Resource Modeling

The HTTP interface of [CTR.4](06-contracts.md#4-http-interface-of-the-collector) is designed as a set of **resources**: each one is a thing of the domain, named by a
noun and identified by a URI, and it is handled only through the standard methods of HTTP. The model below does not
depend on how it is implemented.

#### 4.3.1 Resources and URIs

```
/api
└── devices                     the collection of the registered thermostats
    └── <device_id>             one registered thermostat
        ├── temperature
        │   ├── current         its latest temperature
        │   ├── history         its last 10 temperatures
        │   └── statistics      its latest temperature statistics
        └── actuator
            ├── current         its latest actuator status
            └── history         its last 10 actuator statuses
```

#### 4.3.2 Modeling Rules

| Rule | In this interface |
|---|---|
| A URI names a **thing**, never an action | `/api/devices`, not `/api/registerDevice` |
| A **collection** and its **items** | `/api/devices` is the collection: `GET` lists it, `POST` adds an item. `/api/devices/<device_id>` is one item: `GET` reads it, `DELETE` removes it |
| A created item can be read at once | `POST` answers with `Location: /api/devices/<device_id>`, which `GET` can read |
| A **sub-resource** belongs to its parent | The data of a thermostat are under its URI: a thermostat that is not registered has no data, `404` |
| The **method** says what to do | `GET` reads and never changes anything; `POST` creates; `DELETE` removes |
| A method that a resource does not offer is refused | `405 Method Not Allowed` |
| The **representation** depends on the data | Temperatures in SenML+JSON, everything else in JSON ([ADR-0007](adr/ADR-0007.md)) |

#### 4.3.3 Resources and Methods

| Resource | URI | `GET` | `POST` | `DELETE` | Representation |
|---|---|---|---|---|---|
| Thermostats | `/api/devices` | C-07: the list | C-14: register | — | JSON |
| Thermostat | `/api/devices/<device_id>` | C-08: read | — | C-15: remove | JSON |
| Current temperature | `.../temperature/current` | C-09 | — | — | SenML+JSON |
| Temperature history | `.../temperature/history` | C-10 | — | — | SenML+JSON |
| Temperature statistics | `.../temperature/statistics` | C-13 | — | — | JSON |
| Current actuator status | `.../actuator/current` | C-11 | — | — | JSON |
| Actuator history | `.../actuator/history` | C-12 | — | — | JSON |

#### 4.3.4 HTTP and CoAP Resources Compared

The CoAP thermostat is modeled in the same way ([SWD.6.1](#61-classes)): CoAP is REST for constrained devices.

| | HTTP resources of the collector | CoAP resources of a thermostat |
|---|---|---|
| Resources | The collection of the thermostats, and the data of each one | `/temperature`, `/actuator` |
| Reading | `GET` | `GET` |
| Changing a state | `POST` and `DELETE` on the collection of the thermostats | `PUT` on `/actuator`: a command |
| Being told of a change | Not possible: the client asks again | Observe: the server notifies |

### 4.4 HTTP Resources in the Code

Each resource of [SWD.4.3](#43-restful-resource-modeling) is a class of the package `http` that extends `Resource` of
Flask-RESTful (CON-02), with one method for each HTTP method it offers.

| Resource | Class | Methods |
|---|---|---|
| Thermostats | `DeviceListResource` | `get()`, `post()` |
| Thermostat | `DeviceResource` | `get(device_id)`, `delete(device_id)` |
| Current temperature | `CurrentTemperatureResource` | `get(device_id)` |
| Temperature history | `TemperatureHistoryResource` | `get(device_id)` |
| Temperature statistics | `TemperatureStatisticsResource` | `get(device_id)` |
| Current actuator status | `CurrentActuatorResource` | `get(device_id)` |
| Actuator history | `ActuatorHistoryResource` | `get(device_id)` |

```mermaid
classDiagram
    class Api {
        <<external library>>
    }
    class Resource {
        <<external library>>
    }
    class CollectorHttpApi {
        +app: Flask
        +handle_error(error) Response
    }
    class DeviceListResource {
        +get()
        +post()
    }
    class DeviceResource {
        +get(device_id)
        +delete(device_id)
    }
    class TemperatureHistoryResource {
        +get(device_id)
    }
    class DataCollector
    Api <|-- CollectorHttpApi
    Resource <|-- DeviceListResource
    Resource <|-- DeviceResource
    Resource <|-- TemperatureHistoryResource
    DeviceListResource --> "1" DataCollector : collector
    DeviceResource --> "1" DataCollector : collector
    TemperatureHistoryResource --> "1" DataCollector : collector
```

`Api` and `Resource` are the base classes of an external library, in this case Flask-RESTful. Only three resources
are drawn: the others are like `TemperatureHistoryResource`. `CollectorHttpApi` builds the Flask application and
registers every resource on its URI, giving it the `DataCollector` through `resource_class_kwargs`:

```python
self.add_resource(TemperatureHistoryResource, "/api/devices/<string:device_id>/temperature/history",
                 resource_class_kwargs={"collector": collector})
```

A resource only translates between HTTP and the collector: it decodes the request with a codec, calls one method of
`DataCollector`, and encodes the answer. Flask-RESTful turns a returned dictionary or list into JSON; a SenML+JSON
answer is returned as a Flask `Response` with `mimetype="application/senml+json"`.

The framework itself answers `404` for a URI that matches no resource and `405` for a method that a class does not
define. `CollectorHttpApi` redefines `handle_error`, so that these answers are an Error of
[CTR.1.6](06-contracts.md#16-error), like every other error; the `405` also tells the allowed methods in the `Allow`
header.

### 4.5 Start-up

```mermaid
sequenceDiagram
    participant P as DataCollectorProcess
    participant M as CsvStorageManager
    participant L as MqttCollectorListener
    participant O as CoapObservationManager
    participant H as CollectorHttpApi

    P->>M: create: read the three files once
    M->>M: keep the last 10 of each thermostat, rewrite devices.csv with its valid rows
    P->>L: attach to an MQTT client, connect in the background
    P->>O: run_forever(), in a thread with its own event loop
    P->>P: start a thread that calls update_statistics() every 10 s
    P->>H: create the Flask application, register the resources
    P->>H: app.run(), until Ctrl+C
```

The order with respect to the broker and the thermostats does not matter: the MQTT client connects in the background
and reconnects by itself, the observations retry by themselves (QR-03). After a restart the registered thermostats
and their last values are available at once; the temperature statistics after the first computation.

### 4.6 Registration and Removal

```mermaid
sequenceDiagram
    participant U as Other application
    participant H as DeviceListResource
    participant J as JsonMessageCodec
    participant D as DataCollector
    participant M as CsvStorageManager
    participant F as CsvFile devices.csv

    U->>H: POST /api/devices
    H->>J: decode_device(body)
    alt invalid
        J-->>H: ValueError
        H-->>U: 400
    else valid
        J-->>H: DeviceDescription
        H->>D: register_device(device)
        D->>M: store_device_description(device)
        alt already registered
            M-->>D: False
            D-->>H: False
            H-->>U: 409
        else new
            M->>F: rewrite(registered + the new one, sorted)
            M-->>D: True
            D-->>H: True
            H-->>U: 201, Location: /api/devices/thermostat-002
        end
    end
```

A removal follows the same path, in `DeviceResource.delete` with `remove_device`: `404` if the thermostat is not registered, otherwise the file
is rewritten without it and the answer is `204`. If the file cannot be written, `CsvFile` raises `OSError`, nothing
changes in memory, and the answer is `500`.

The HTTP interface does not tell the CoAP input that the registrations changed: the CoAP input reads them by itself
([SWD.6.2](#62-following-the-registrations)). The registered thermostats in the storage are the only thing the two
share.

### 4.7 Temperature Statistics

```mermaid
sequenceDiagram
    participant P as DataCollectorProcess
    participant D as DataCollector
    participant M as StorageManager

    loop every 10 s, in a thread
        P->>D: update_statistics()
        D->>M: get_all_device_descriptions()
        loop for each registered thermostat
            D->>M: get_measurements(device_id, 10)
            alt at least one temperature
                D->>D: mean = fmean(values), std_dev = pstdev(values)
                D->>M: store_statistics(statistics)
            else none
                Note over D: the previous statistics stay
            end
        end
    end
```

The computation is two lines of the Python module `statistics`, so it stays in `DataCollector`: a separate class
would add a name without adding a responsibility. `pstdev` is the population standard deviation of
[ADR-0006](adr/ADR-0006.md): 0.0 with one temperature. Mean and standard deviation are rounded to 3 decimals.

### 4.8 Reading the Data

```mermaid
sequenceDiagram
    participant U as Other application
    participant H as TemperatureHistoryResource
    participant D as DataCollector
    participant M as StorageManager
    participant C as SenmlMessageCodec

    U->>H: GET /api/devices/thermostat-001/temperature/history
    H->>D: temperature_history("thermostat-001")
    alt not registered
        D-->>H: empty, not registered
        H-->>U: 404
    else registered
        D->>M: get_measurements("thermostat-001", 10)
        M-->>D: the last 10, from memory
        D-->>H: list of TemperatureMeasurement
        H->>C: encode(measurements)
        H-->>U: 200, Response with mimetype application/senml+json
    end
```

Every reading answers from memory, never from the files ([ADR-0004](adr/ADR-0004.md)). The other resources of [CTR.4](06-contracts.md#4-http-interface-of-the-collector) follow the same
path; the ones that are not temperatures return a dictionary or a list, which Flask-RESTful turns into JSON.

## 5. MQTT Thermostat

### 5.1 Classes

```mermaid
classDiagram
    class ThermostatPublisher {
        <<abstract>>
    }
    class MqttThermostatPublisher {
        +client: mqtt.Client
    }
    class MqttTopics {
        +prefix: str
    }
    class MqttCommandHandler {
        +attach(client)
    }
    class MqttCollectorListener {
        +attach(client)
    }
    class MqttCommandTool {
        +device_id: str
        +state: ActuatorState
        +send_command(state)
        +confirm(state, timeout_s) float
    }
    ThermostatPublisher <|-- MqttThermostatPublisher
    MqttThermostatPublisher --> "1" MqttTopics : topics
    MqttCommandHandler --> "1" Thermostat : thermostat
    MqttCollectorListener --> "1" DataCollector : collector
```

| Class | Program | Responsibility |
|---|---|---|
| `MqttThermostatPublisher` | MQTT thermostat | Publishes the temperatures (C-01) and the actuator statuses (C-02) |
| `MqttCommandHandler` | MQTT thermostat | Subscribes to the commands (C-03) and applies them to the `Thermostat` |
| `MqttCollectorListener` | Data collector | Subscribes to the temperatures and statuses of all the thermostats, and passes them to `DataCollector` |
| `MqttCommandTool` | MQTT command tool | Sends the commands of one thermostat, and confirms them from its actuator statuses |
| `MqttTopics` | all | Builds and parses the topics of [CTR.2.1](06-contracts.md#21-rules), with the prefix of the settings |

Every MQTT class subscribes in `on_connect`, so the subscriptions are renewed at every reconnection. The Paho
clients run in their own thread; the main thread of `MqttThermostatProcess` asks the `Thermostat` to measure every
2 s, as the CoAP thermostat does in its event loop ([SWD.6](#6-coap-thermostat)).

### 5.2 Data Collection

```mermaid
sequenceDiagram
    participant S as MqttThermostatProcess
    participant T as Thermostat
    participant P as MqttThermostatPublisher
    participant B as MQTT broker
    participant L as MqttCollectorListener
    participant D as DataCollector
    participant M as CsvStorageManager

    loop every 2 s
        S->>T: measure()
        T->>T: model.next_temperature(state)
        T->>P: publish_telemetry(measurement)
        P->>B: thermostats/thermostat-001/telemetry, QoS 0
        B->>L: on_message
        L->>L: decode SenML, check the thermostat against the topic
        alt valid
            L->>D: add_measurement(measurement, "MQTT")
            alt registered as MQTT
                D->>M: store_measurement(measurement)
                M->>M: append to telemetry.csv, then keep in memory
            else not registered
                D-->>L: ValueError: logged, discarded
            end
        else invalid
            L->>L: logged, discarded
        end
    end
```

### 5.3 Actuation

```mermaid
sequenceDiagram
    actor O as Person
    participant A as MqttCommandTool
    participant B as MQTT broker
    participant H as MqttCommandHandler
    participant T as Thermostat
    participant P as MqttThermostatPublisher

    O->>A: warm
    A->>B: send_command(WARM): thermostats/thermostat-001/command
    B->>H: on_message
    H->>T: apply_command(WARM)
    alt the state changes
        T->>P: publish_actuator_status(WARM)
        P->>B: thermostats/thermostat-001/actuator, retained
        B->>A: on_message: state = WARM
        A->>O: [confirmed] thermostat-001 is WARM
    else already WARM
        T-->>H: False, nothing published
        A->>O: [confirmed], the known state is already WARM
    end
```

`confirm` waits until the last state received is the requested one, at most `command_timeout_s`, and returns the time
elapsed since the command; if it does not arrive, the program shows the warning of [CTR.2.5](06-contracts.md#25-c-03---command).

### 5.4 Failures and Recovery

```mermaid
sequenceDiagram
    participant T as MQTT thermostat
    participant B as MQTT broker
    participant D as Data collector

    Note over B: restarted
    T->>B: reconnect by itself
    D->>B: reconnect by itself, subscribe again in on_connect
    T->>B: next temperature
    B->>D: next temperature
    Note over D: the temperatures published while the broker was down are lost
```

The thermostats and the collector connect with `connect_async`: Paho reconnects by itself when the broker comes back
(QR-03). The actuator status is retained, so the collector and the command tools receive it again when they
subscribe.

## 6. CoAP Thermostat

### 6.1 Classes

```mermaid
classDiagram
    class ThermostatPublisher {
        <<abstract>>
    }
    class ThermostatCoapSite {
        +connect(thermostat: Thermostat)
        +build() Site
    }
    class TemperatureResource {
        +update(measurement)
    }
    class ActuatorResource {
        +update(status)
    }
    class CoapThermostatPublisher
    class CoapObservationManager {
        +run_forever()
        +synchronize(context)
    }
    class CoapCollectorObserver {
        +device_id: str
        +base_uri: str
        +observe_forever(context)
    }
    class CoapCommandTool {
        +state: ActuatorState
        +send_command(state) Code
        +confirm(state, timeout_s) float
        +observe_actuator()
    }
    ThermostatPublisher <|-- CoapThermostatPublisher
    ThermostatCoapSite *-- "1" TemperatureResource : temperature_resource
    ThermostatCoapSite *-- "1" ActuatorResource : actuator_resource
    ThermostatCoapSite *-- "1" CoapThermostatPublisher : publisher
    CoapThermostatPublisher --> "1" TemperatureResource : temperature_resource
    CoapThermostatPublisher --> "1" ActuatorResource : actuator_resource
    ActuatorResource --> "1" Thermostat : thermostat
    CoapObservationManager *-- "0..*" CoapCollectorObserver : observers
    CoapCollectorObserver --> "1" DataCollector : collector
```

| Class | Program | Responsibility |
|---|---|---|
| `ThermostatCoapSite` | CoAP thermostat | Builds the resources of the server and connects them to the `Thermostat` |
| `TemperatureResource` | CoAP thermostat | `/temperature`, observable (C-04) |
| `ActuatorResource` | CoAP thermostat | `/actuator`, observable (C-05), and the commands (C-06) |
| `CoapThermostatPublisher` | CoAP thermostat | "Publishes" by updating the two resources, which notify their observers ([ADR-0001](adr/ADR-0001.md)) |
| `CoapObservationManager` | Data collector | Keeps one observer for each registered CoAP thermostat |
| `CoapCollectorObserver` | Data collector | Observes the two resources of one thermostat, and passes the data to `DataCollector` |
| `CoapCommandTool` | CoAP command tool | Sends the commands, observes `/actuator`, and confirms the commands as `MqttCommandTool` |

A CoAP thermostat measures in the event loop of its server, not in a thread: the resources must notify their
observers from that loop. For the same reason the collector runs all its observers in one event loop, in its own
thread. To answer with content format 110, aiocoap needs `ContentFormat.by_media_type("application/senml+json")`:
`ContentFormat.SENML` is 112, SenML in CBOR.

### 6.2 Following the Registrations

The registrations change through the HTTP interface, but the observations live in the CoAP thread: the two never call
each other.

```mermaid
sequenceDiagram
    participant O as CoapObservationManager
    participant D as DataCollector
    participant OB as CoapCollectorObserver

    loop every coap_sync_s, 1 s
        O->>D: devices()
        D-->>O: the registered thermostats
        alt a CoAP thermostat without observer
            O->>OB: create, start observe_forever()
        else an observer of a thermostat no longer registered
            O->>OB: cancel
        end
    end
```

The same comparison starts the observations after a registration, at start-up and after a restart of the collector.
A new thermostat is observed within one second; a removed one may still send a notification, which `DataCollector`
discards.

### 6.3 Data Collection

```mermaid
sequenceDiagram
    participant T as Thermostat
    participant P as CoapThermostatPublisher
    participant R as TemperatureResource
    participant OB as CoapCollectorObserver
    participant D as DataCollector

    OB->>R: GET /temperature, Observe
    R-->>OB: 2.05, the latest temperature
    loop every 2 s, in the event loop of the server
        T->>P: publish_telemetry(measurement)
        P->>R: update(measurement)
        R-->>OB: notification 2.05
        OB->>OB: decode SenML, check the thermostat against the registered one
        OB->>D: add_measurement(measurement, "CoAP")
    end
```

The actuator follows the same path, with `ActuatorResource`, notified only when the state changes.

### 6.4 Actuation

```mermaid
sequenceDiagram
    actor O as Person
    participant A as CoapCommandTool
    participant R as ActuatorResource
    participant T as Thermostat
    participant P as CoapThermostatPublisher

    A->>R: GET /actuator, Observe
    R-->>A: 2.05 OFF
    O->>A: cold
    A->>R: PUT /actuator {"command": "COLD"}
    R->>T: apply_command(COLD)
    R-->>A: 2.04 Changed
    T->>P: publish_actuator_status(COLD)
    P->>R: update(status)
    R-->>A: notification 2.05 COLD
    A->>O: [confirmed] thermostat-002 is COLD
```

An invalid body is answered with `4.00 Bad Request`, and `apply_command` is not called.

### 6.5 Failures and Recovery

A CoAP server that restarts forgets its observers and does not tell them ([ADR-0002](adr/ADR-0002.md)). The collector must notice it by
itself.

```mermaid
sequenceDiagram
    participant OB as CoapCollectorObserver
    participant T as thermostat-002

    OB->>T: GET /temperature, GET /actuator, Observe
    Note over T: not started yet
    OB->>OB: network error: wait coap_retry_s, 5 s
    OB->>T: GET /temperature, GET /actuator, Observe
    T-->>OB: 2.05, 2.05
    loop every 2 s
        T-->>OB: notification of /temperature
    end
    Note over T: restarted: it does not know its observers
    OB->>OB: no /temperature for coap_silence_s, 6 s: wait 5 s
    OB->>T: GET /temperature, GET /actuator, Observe
    T-->>OB: 2.05, 2.05
```

Each observer observes the two resources together: when one observation fails, the other is cancelled too, and both
start again.

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Requesting: thermostat registered
    Requesting --> Observing: 2.05 from both resources
    Requesting --> Waiting: network error
    Observing --> Observing: notification
    Observing --> Waiting: observation ended, or error
    Observing --> Waiting: no /temperature for 6 s
    Waiting --> Requesting: after 5 s
    Requesting --> [*]: thermostat removed
    Observing --> [*]: thermostat removed
    Waiting --> [*]: thermostat removed
```

| State \ Event | 2.05 answer or notification | Network error | Observation ended | No `/temperature` for 6 s | 5 s elapsed | Thermostat removed |
|---|---|---|---|---|---|---|
| **Requesting** | Observing | Waiting, logged | — | — | — | Cancelled |
| **Observing** | Observing, data to `DataCollector` | Waiting, logged | Waiting, logged | Waiting, logged | — | Cancelled |
| **Waiting** | — | — | — | — | Requesting | Cancelled |

The column "no `/temperature` for 6 s" is the one that is easy to forget, and **filling the table is what makes it
appear**: without it, after a restart of the thermostat the observer would stay in *Observing* forever, receiving
nothing. Only `/temperature` is checked, because it is notified every 2 s; `/actuator` is notified only at the
changes, so its silence is normal. With 6 s of silence and 5 s of wait, a restarted thermostat is observed again
within about 11 s, inside the 15 s of QR-03.

The CoAP command tool does not observe again: after a restart of its thermostat, every command ends with the warning
of [CTR.3.5](06-contracts.md#35-c-06---actuator-put), which tells the person to restart the tool.

---

[← 06 - Contracts](06-contracts.md) · [↑ Smart Thermostat](../../README.md) · [08 - Implementation Plan →](08-implementation-plan.md)
