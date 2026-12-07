# 04 - Architecture

[← 03 - ADR Definition](03-adr-definition.md) · [↑ Smart Thermostat](../../README.md) · [05 - Data Model →](05-data-model.md)

Which parts make the system, and who talks to whom. The format of the messages and the inside of each part are
not fixed here. Requirement IDs refer to [REQ](02-requirements.md), decisions to the ADRs of
[ADRD.1](03-adr-definition.md#1-summary).

## 1. Context

```mermaid
flowchart LR
    U["Operator /<br/>other application<br/><i>external</i>"]
    P["Person"]
    B[("MQTT broker<br/><i>external</i>")]

    subgraph SYS["Smart Thermostat system"]
        direction LR
        MT["MQTT thermostats<br/><i>0..N</i>"]
        CT["CoAP thermostats<br/><i>0..N</i>"]
        MCT["MQTT command tool<br/><i>one per thermostat commanded</i>"]
        CCT["CoAP command tool<br/><i>one per thermostat commanded</i>"]
        DC["Data collector<br/><i>1</i>"]
        F[("Data files<br/>CSV")]
        CFG[/"Configuration file<br/><i>read by every program</i>"/]
    end

    MT -- "temperatures,<br/>actuator statuses" --> B
    B -- "temperatures,<br/>actuator statuses" --> DC
    B -- "actuator statuses" --> MCT
    MCT -- "commands" --> B
    B -- "commands" --> MT
    CT -- "temperatures,<br/>actuator statuses" --> DC
    CT -- "actuator statuses" --> CCT
    CCT -- "commands" --> CT
    U -- "registrations, removals,<br/>reading the data" --> DC
    DC -- "save, load" --> F
    CFG -.-> DC
    P --- MCT
    P --- CCT
```

Three facts shape the whole picture:

- **The thermostats do not know the collector.** An MQTT thermostat publishes on the broker, whoever listens; a CoAP
  thermostat is a server, observed by whoever asks ([ADR-0002](adr/ADR-0002.md), [ADR-0003](adr/ADR-0003.md)).
- **The collector never commands.** A command goes from a command tool **directly** to its thermostat (OUT-06).
- **The collector is the only part with a memory.** It owns the registered thermostats and all the saved data.

## 2. Components

| Component | Responsibility | Requirements | Decisions |
|---|---|---|---|
| MQTT thermostat (0..N) | Emulate a thermostat; publish its temperatures and actuator statuses; execute the commands | FR-01, FR-02, FR-03, FR-04, FR-05, FR-06 | [ADR-0001](adr/ADR-0001.md), [ADR-0003](adr/ADR-0003.md), [ADR-0009](adr/ADR-0009.md) |
| CoAP thermostat (0..N) | Emulate a thermostat; offer its temperature and its actuator as observable resources; execute the commands | FR-01, FR-02, FR-03, FR-04, FR-05, FR-06 | [ADR-0001](adr/ADR-0001.md), [ADR-0002](adr/ADR-0002.md), [ADR-0009](adr/ADR-0009.md) |
| Data collector (1) | Keep the registered thermostats; receive and save their data, compute their statistics; offer them to the other applications | FR-07, FR-08, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-15, FR-16, FR-17, FR-18, FR-19, QR-02, QR-03, QR-05 | [ADR-0002](adr/ADR-0002.md), [ADR-0003](adr/ADR-0003.md), [ADR-0004](adr/ADR-0004.md), [ADR-0005](adr/ADR-0005.md), [ADR-0006](adr/ADR-0006.md), [ADR-0007](adr/ADR-0007.md) |
| MQTT command tool | Command one MQTT thermostat; show its state; confirm every command | FR-20, FR-21, FR-22, QR-01 | [ADR-0003](adr/ADR-0003.md), [ADR-0009](adr/ADR-0009.md) |
| CoAP command tool | Command one CoAP thermostat; show its state; confirm every command | FR-20, FR-21, FR-22, QR-01 | [ADR-0002](adr/ADR-0002.md), [ADR-0009](adr/ADR-0009.md) |
| Data files | Keep the registered thermostats, the temperatures and the actuator statuses across the restarts | FR-12, QR-02, CON-06 | [ADR-0004](adr/ADR-0004.md), [ADR-0005](adr/ADR-0005.md) |
| Configuration file | Keep the settings shared by all the programs | QR-04 | [ADR-0008](adr/ADR-0008.md) |
| MQTT broker (external) | Route the MQTT messages; keep the last actuator state of each MQTT thermostat | CON-02, ASM-03 | [ADR-0003](adr/ADR-0003.md) |

## 3. Main Scenarios

The same story for the two kinds of thermostats: registration, data collection, a command, removal. The arrows say
**what** passes between the components, not in which format.

### 3.1 MQTT Thermostat

```mermaid
sequenceDiagram
    participant U as Other application
    participant DC as Data collector
    participant B as MQTT broker
    participant T as MQTT thermostat
    participant CT as MQTT command tool

    DC->>B: subscribe to the data of all the thermostats
    T->>B: temperature
    B->>DC: temperature
    Note over DC: not registered: discarded

    U->>DC: register thermostat-001, MQTT
    Note over DC: saved, then confirmed
    DC-->>U: registered

    loop every 2 s
        T->>B: temperature
        B->>DC: temperature
        Note over DC: saved
    end

    CT->>B: subscribe to the state of thermostat-001
    B-->>CT: current state: OFF (kept by the broker)
    CT->>B: command WARM
    B->>T: command WARM
    T->>B: actuator status: WARM
    B->>DC: actuator status: WARM
    B->>CT: actuator status: WARM
    Note over CT: confirmed within 1 s

    U->>DC: remove thermostat-001
    DC-->>U: removed
    T->>B: temperature
    B->>DC: temperature
    Note over DC: not registered any more: discarded
```

The collector subscribes **once**, for all the thermostats, and filters by itself: the broker does not know the
registrations. A registration only changes what the collector accepts.

### 3.2 CoAP Thermostat

```mermaid
sequenceDiagram
    participant U as Other application
    participant DC as Data collector
    participant T as CoAP thermostat
    participant CT as CoAP command tool

    Note over T: measures every 2 s, nobody observes it

    U->>DC: register thermostat-002, CoAP, at its address
    Note over DC: saved, then confirmed
    DC-->>U: registered

    DC->>T: observe the temperature and the actuator
    T-->>DC: current temperature and state

    loop every 2 s
        T-->>DC: temperature
        Note over DC: saved
    end

    CT->>T: observe the actuator
    T-->>CT: current state: OFF
    CT->>T: command WARM
    T-->>CT: done
    T-->>DC: actuator status: WARM
    T-->>CT: actuator status: WARM
    Note over CT: confirmed within 1 s

    U->>DC: remove thermostat-002
    DC-->>U: removed
    DC->>T: stop observing
```

Here the registration **starts** the collection: the collector must reach the thermostat at the address given in
the registration and observe it ([ADR-0002](adr/ADR-0002.md)); the removal stops the observation. There is no broker: the current
state comes from the thermostat itself.

### 3.3 Reading the Data

```mermaid
sequenceDiagram
    participant U as Other application
    participant DC as Data collector

    U->>DC: registered thermostats?
    DC-->>U: thermostat-001 (MQTT), thermostat-002 (CoAP, address)
    U->>DC: recent temperatures of thermostat-001?
    DC-->>U: last 10 temperatures, oldest first
    U->>DC: temperature statistics of thermostat-001?
    DC-->>U: mean, standard deviation, temperatures used, time
    U->>DC: current temperature of thermostat-999?
    DC-->>U: error: thermostat-999 is not registered
```

The collector answers from its memory, the same for both kinds of thermostats ([ADR-0004](adr/ADR-0004.md)).

---

[← 03 - ADR Definition](03-adr-definition.md) · [↑ Smart Thermostat](../../README.md) · [05 - Data Model →](05-data-model.md)
