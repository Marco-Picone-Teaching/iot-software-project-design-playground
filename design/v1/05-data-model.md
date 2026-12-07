# 05 - Data Model

[← 04 - Architecture](04-architecture.md) · [↑ Smart Thermostat](../../README.md) · [06 - Contracts →](06-contracts.md)

Which data exist in the system, what they mean, who creates them, where they are kept and for how long. The data model
does not say how the data are encoded in a message, nor which classes hold them: it is the common ground on which
both are built.

## 1. Entities

### 1.1 Entities and Relations

```mermaid
erDiagram
    THERMOSTAT ||--o{ TEMPERATURE : measures
    THERMOSTAT ||--o{ ACTUATOR_STATUS : notifies
    THERMOSTAT ||--o| TEMPERATURE_STATISTICS : "has (latest)"

    THERMOSTAT {
        string device_id PK
        string protocol
        string uri
    }
    TEMPERATURE {
        string device_id FK
        float temperature
        float timestamp
    }
    ACTUATOR_STATUS {
        string device_id FK
        string state
        float timestamp
    }
    TEMPERATURE_STATISTICS {
        string device_id FK
        float mean
        float std_dev
        int sample_count
        float timestamp
    }
```

A **thermostat** is the registered description of a device, not the device itself: it exists in the collector from
its registration to its removal. A thermostat measures many **temperatures** and notifies many **actuator statuses**;
the collector keeps for it only its **latest temperature statistics**.

### 1.2 Data Dictionary

All the times are Unix time in seconds, UTC; all the temperatures are in degrees Celsius.

**Thermostat**

| Field | Type | Values | Constraints |
|---|---|---|---|
| `device_id` | string | e.g., `thermostat-001` | 1 to 64 letters, digits, `-` or `_`; unique in the system (ASM-02) |
| `protocol` | string | `MQTT`, `CoAP` | |
| `uri` | string or none | `coap://<host>:<port>` | Required for `CoAP`, none for `MQTT` |

**Temperature**

| Field | Type | Values | Constraints |
|---|---|---|---|
| `device_id` | string | | The thermostat that measured it |
| `temperature` | float | °C, 2 decimals | Between 5.0 and 35.0 (FR-03) |
| `timestamp` | float | s | Time of the measurement, given by the thermostat |

**Actuator status**

| Field | Type | Values | Constraints |
|---|---|---|---|
| `device_id` | string | | The thermostat whose actuator changed |
| `state` | string | `OFF`, `WARM`, `COLD` | The new state (FR-01) |
| `timestamp` | float | s | Time of the change, given by the thermostat |

A **command** is not an entity: it is a request for a state, and is not kept. Its only value is one of the states.

**Temperature statistics**

| Field | Type | Values | Constraints |
|---|---|---|---|
| `device_id` | string | | The thermostat |
| `mean` | float | °C, 3 decimals | Mean of the temperatures used |
| `std_dev` | float | °C, 3 decimals | Population standard deviation of the temperatures used, ≥ 0 ([ADR-0006](adr/ADR-0006.md)) |
| `sample_count` | int | | From 1 to 10: how many temperatures were used (FR-14) |
| `timestamp` | float | s | Time of the computation, given by the collector |

## 2. Ownership and Lifetime

### 2.1 Who Creates and Who Keeps Each Datum

| Entity | Created by | Kept by | Decisions |
|---|---|---|---|
| Thermostat | Who registers it: an operator or another application | The collector, in memory and in a file | [ADR-0005](adr/ADR-0005.md) |
| Temperature | The thermostat, with its own clock | The collector: every one in a file, the last 10 of each thermostat in memory | [ADR-0004](adr/ADR-0004.md) |
| Actuator status | The thermostat, with its own clock | The collector: every one in a file, the last 10 of each thermostat in memory | [ADR-0004](adr/ADR-0004.md) |
| Temperature statistics | The collector, every 10 s | The collector, in memory only: they can always be computed again | [ADR-0006](adr/ADR-0006.md) |

The thermostats keep nothing: a restarted thermostat starts again from `OFF` (FR-01). The collector keeps **copies**
of what the thermostats measure, and is the only part that keeps data across a restart ([ARCH.1](04-architecture.md#1-context)).

### 2.2 Life of a Thermostat in the Collector

```mermaid
stateDiagram-v2
    direction LR
    [*] --> NotRegistered
    NotRegistered --> Registered: registration
    Registered --> NotRegistered: removal
    note right of Registered
        its data are accepted,
        saved and shown
    end note
    note left of NotRegistered
        its data are discarded,
        the saved ones are kept
    end note
```

| State \ Event | Registration | Removal | Data of the thermostat | Restart of the collector |
|---|---|---|---|---|
| **Not registered** | Registered | Error, nothing changes | Discarded and logged (FR-13) | Not registered |
| **Registered** | Error: already registered (FR-08) | Not registered | Accepted and saved | Registered (QR-02) |

A removal does not delete anything: the temperatures and the actuator statuses already saved stay in the files, and
are shown again if the same `device_id` is registered again (FR-09).

### 2.3 Where the Data Live

| Data | In memory | In the files | After a restart of the collector |
|---|---|---|---|
| Registered thermostats | All | All, one row each | All, read from the file |
| Temperatures | The last 10 of each thermostat | All | The last 10 of each thermostat, read from the file |
| Actuator statuses | The last 10 of each thermostat | All | The last 10 of each thermostat, read from the file |
| Temperature statistics | The latest of each thermostat | None | None, until the next computation |

## 3. Data Files

The files are an interface too: people open them with a spreadsheet (FR-12). Only the collector writes them
([ADR-0004](adr/ADR-0004.md)).

### 3.1 Format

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

| File | Content | Columns | Written |
|---|---|---|---|
| `devices.csv` | One row for each registered thermostat, sorted by `device_id` | `device_id`, `protocol`, `uri` (empty for MQTT) | Rewritten as a whole at every registration and removal, through a temporary file ([ADR-0005](adr/ADR-0005.md)) |
| `telemetry.csv` | One row for each temperature | `timestamp`, `device_id`, `temperature` | Only appended to |
| `actuator.csv` | One row for each actuator status | `timestamp`, `device_id`, `state` | Only appended to |

All the files are CSV, comma separated, UTF-8, with one header row, in a folder given by the settings. The rows are
in the order of arrival, which is not always the order of the times: several thermostats, two protocols.

### 3.2 Rules

| Rule | Reason |
|---|---|
| A registration or a removal is written to the file **before** the collector confirms it; if it cannot be written, nothing changes | The confirmation always tells the truth about what is saved (FR-07) |
| `devices.csv` is never written in place: the new content goes to a temporary file, which then replaces it in one operation | Whenever the collector is interrupted, the file is the old list or the new one, never half of one ([ADR-0005](adr/ADR-0005.md)) |
| A temperature or an actuator status is written to its file **before** it is kept in memory; if it cannot be written, it is logged and discarded | The files and the memory never disagree ([ADR-0004](adr/ADR-0004.md)) |
| An actuator status equal to the last one of the same thermostat (same state and time) is not written | It is a repetition of the same change ([ADR-0003](adr/ADR-0003.md)) |
| At start-up the files are read once; invalid rows are skipped and counted in the log, and `devices.csv` is rewritten with its valid rows | The collector shows the saved data at once (QR-02), and a damaged row does not stop it |
| The rows of a removed thermostat are kept | The company asked not to delete data (FR-09) |

---

[← 04 - Architecture](04-architecture.md) · [↑ Smart Thermostat](../../README.md) · [06 - Contracts →](06-contracts.md)
