# 01 - Changes

[← 00 - Problem](00-problem.md) · [↑ Smart Thermostat](../../README.md) · [02 - Code Changes →](02-code-changes.md)

The changes to the documents of version 1 that solve the problem of [PRB](00-problem.md). They are **not applied**
to the documents of [version 1](../v1/00-project-specification.md): copying nine documents to change a few sections
would fill the repository with duplicated files. Each change names the document and the section of version 1 where
it would be applied, and gives the new text; version 2 is version 1 read with these changes.

## 1. Summary

| # | Where, in version 1 | Change | Kind |
|---|---|---|---|
| 1 | [REQ.2.2](../v1/02-requirements.md#22-registration-of-the-thermostats), FR-10 | The acceptance criterion also covers the state of the actuator | Changed |
| 2 | [REQ.7](../v1/02-requirements.md#7-open-points-for-the-design) | Open point 7.10: the state of a thermostat registered later | New |
| 3 | [ADRD.1](../v1/03-adr-definition.md#1-summary), ADRD.12 | The new open point and its ADR | New |
| 4 | [ADR-0003](../v1/adr/ADR-0003.md) | Status: completed by ADR-0010 | Changed |
| 5 | ADR-0010 | The MQTT input of the collector follows the registrations | New |
| 6 | [ARCH.3.1](../v1/04-architecture.md#31-mqtt-thermostat) | The collector subscribes to the state of each registered thermostat | Changed |
| 7 | [CTR.2.1](../v1/06-contracts.md#21-rules), [CTR.2.2](../v1/06-contracts.md#22-exchanges) | The subscriptions of the collector | Changed |
| 8 | [SWD.2.3](../v1/07-software-design.md#23-configuration) | The setting `coap_sync_s` becomes `registry_sync_s` | Changed |
| 9 | [SWD.4.5](../v1/07-software-design.md#45-start-up) | One more thread at start-up | Changed |
| 10 | [SWD.5.1](../v1/07-software-design.md#51-classes) | `MqttCollectorListener` follows the registrations | Changed |
| 11 | SWD.5.5 | Following the Registrations, for MQTT | New |

SPEC, OQ, DM and PLAN do not change: the company asked for nothing new, the data are the same, and the phases of the
plan stay as they are.

## 2. Requirements

### 2.1 FR-10, Acceptance Criterion

In [REQ.2.2](../v1/02-requirements.md#22-registration-of-the-thermostats). The requirement does not change: a
registration must take effect while the system runs. Its acceptance criterion did not check the actuator, and so it
did not find the problem.

| | Acceptance criterion of FR-10 |
|---|---|
| Version 1 | A thermostat registered while the collector runs has its first temperature saved within 5 s. |
| Version 2 | A thermostat registered while the collector runs has its first temperature saved within 5 s and, **if it was already running, its current actuator state within 2 s**. |

### 2.2 Open Point 7.10

A new row in the table of [REQ.7](../v1/02-requirements.md#7-open-points-for-the-design). Open point 7.3 stays as it
is: it was answered, but it asked only about a program started later.

| # | How? | From |
|---|---|---|
| 7.10 | How does the collector learn the current state of an MQTT thermostat that was already running when it was registered? | FR-10, FR-11, FR-17 |

## 3. ADR Definition

### 3.1 Summary

A new row in the table of [ADRD.1](../v1/03-adr-definition.md#1-summary):

| Open point | Question | ADR |
|---|---|---|
| REQ.7.10 | How does the collector learn the current state of an MQTT thermostat registered later? | ADR-0010 |

### 3.2 ADRD.12 - State of an MQTT Thermostat Registered Later

A new section after [ADRD.11](../v1/03-adr-definition.md#11-reconnection-of-the-programs):

> **Open point:** REQ.7.10 · **From:** FR-10, FR-11 (REQ.2.2, REQ.2.3), FR-17 (REQ.2.4)
>
> How does the collector learn the current state of an MQTT thermostat that was already running when it was
> registered?
>
> **Why it needs a decision.** The broker gives the retained status only to a new subscription, and the collector
> subscribed long before the registration: the status arrived when the thermostat was not registered, and was
> discarded. The answer changes how the collector subscribes, and how its MQTT input knows the registrations.
>
> **Answered by:** ADR-0010

## 4. ADRs

### 4.1 ADR-0003, Status

An ADR is not modified when a later decision changes it ([ADRD.2](../v1/03-adr-definition.md#2-how-an-adr-is-written)):
only its status line changes. The decision of [ADR-0003](../v1/adr/ADR-0003.md) stays valid, but its first
consequence holds only for the thermostats registered when the collector subscribes.

| | Status of ADR-0003 |
|---|---|
| Version 1 | Accepted |
| Version 2 | Accepted · Completed by ADR-0010 |

### 4.2 ADR-0010 - The MQTT Input of the Collector Follows the Registrations

The file `adr/ADR-0010.md`, after [ADR-0009](../v1/adr/ADR-0009.md).

**Status:** Accepted · **Answers:** ADRD.12 ([CHG.3.2](#32-adrd12---state-of-an-mqtt-thermostat-registered-later)) ·
**Requirements:** FR-10, FR-11, FR-12, FR-17 · **Completes:** [ADR-0003](../v1/adr/ADR-0003.md)

#### 1. Context

The collector subscribes once, at start-up, to the actuator statuses of all the thermostats, with the wildcard `+`
([ARCH.3.1](../v1/04-architecture.md#31-mqtt-thermostat)), and accepts only the ones of the registered thermostats
(FR-13). The status is retained ([ADR-0003](../v1/adr/ADR-0003.md)), but the broker gives it only once, to a new
subscription. A thermostat that was running before its registration has already given its status, and the collector
has discarded it: the current state is unknown until the first command ([PRB](00-problem.md)).

The CoAP input does not have the problem: it starts an observation at each registration
([ADR-0002](../v1/adr/ADR-0002.md), [SWD.6.2](../v1/07-software-design.md#62-following-the-registrations)), and the
first answer of an observation is the current state.

#### 2. Alternatives

##### 2.1 Keep the Last Discarded Status

The collector keeps in memory the last status of every thermostat that is not registered, and saves it at the
registration.

- \+ No new subscription.
- \- The collector keeps data of thermostats that are not registered, which must be ignored (FR-13).
- \- A status is kept for every thermostat on the broker, also for the ones that will never be registered.

##### 2.2 Subscribe Again to All the Statuses at Every Registration

At every registration the collector unsubscribes from `thermostats/+/actuator` and subscribes again.

- \+ A few lines of code.
- \- Every registration makes the broker send again the status of **every** thermostat: the cost grows with the number
  of thermostats, and all the repeated statuses must be recognized and ignored.
- \- A status published between the unsubscription and the new subscription is lost.

##### 2.3 The Thermostat Publishes Its State Periodically

Every thermostat publishes its status again, for example every 10 s, also when it does not change.

- \+ The collector does not change.
- \- Every thermostat changes, for a problem of the collector.
- \- More messages, and the state arrives up to one period after the registration.
- \- It repeats a message that the broker already keeps.

##### 2.4 One Subscription for Each Registered Thermostat

The collector subscribes to `thermostats/+/telemetry` once, as before, and to `thermostats/<id>/actuator` for each
registered MQTT thermostat: it subscribes when the thermostat is registered, and unsubscribes when it is removed.

- \+ The broker answers each new subscription with the retained status of that thermostat, and of that one only.
- \+ The two inputs of the collector work in the same way: both follow the registrations.
- \+ The retained status is used as [ADR-0003](../v1/adr/ADR-0003.md) intended: given to whoever subscribes.
- \- One subscription for each registered thermostat.
- \- The subscriptions must follow the registrations, which change through the HTTP interface.

#### 3. Decision

**Alternative 2.4.** The temperatures keep the wildcard: they are not retained, and a new one arrives every 2 s, so
the first one after the registration is enough. The subscriptions to the actuator follow the registrations with the
same mechanism as the CoAP observations: every second the MQTT input compares its subscriptions with the registered
MQTT thermostats. The setting of that period, used by both inputs, becomes `registry_sync_s`.

The principle is general: **when what a program must receive depends on a state, here the registrations, the
subscriptions must follow that state**; filtering the messages after they arrive is not enough, because a retained
message arrives only once.

#### 4. Consequences

- \+ The current state of a thermostat already running is saved about one second after its registration (FR-10,
  FR-17).
- \+ The statuses of the thermostats that are not registered are not even received: fewer messages to discard.
- \+ After a reconnection to the broker the collector subscribes again to the actuator of every registered
  thermostat, and receives its retained status; the repeated ones are recognized, as before.
- \- One more thread in the collector, which compares the subscriptions with the registrations every second.
- \- After a removal, the status of the thermostat can still arrive for up to one second; the collector discards it,
  as before.
- \- The setting `coap_sync_s` is renamed: every `config.json` must be updated.

## 5. Architecture

### 5.1 ARCH.3.1 - MQTT Thermostat

The sequence diagram of [ARCH.3.1](../v1/04-architecture.md#31-mqtt-thermostat) becomes:

```mermaid
sequenceDiagram
    participant U as Other application
    participant DC as Data collector
    participant B as MQTT broker
    participant T as MQTT thermostat
    participant CT as MQTT command tool

    DC->>B: subscribe to the temperatures of all the thermostats
    T->>B: actuator status: OFF (kept by the broker)
    T->>B: temperature
    B->>DC: temperature
    Note over DC: not registered: discarded

    U->>DC: register thermostat-001, MQTT
    Note over DC: saved, then confirmed
    DC-->>U: registered
    DC->>B: subscribe to the state of thermostat-001
    B-->>DC: current state: OFF (kept by the broker)
    Note over DC: saved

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
    DC->>B: unsubscribe from the state of thermostat-001
    T->>B: temperature
    B->>DC: temperature
    Note over DC: not registered any more: discarded
```

The text under the diagram becomes:

> The collector subscribes **once** to the temperatures of all the thermostats, and filters them by itself. It
> subscribes to the **state** of each thermostat when the thermostat is registered: the broker answers with the state
> it keeps, so the collector knows it also when the thermostat started long before. A registration changes what the
> collector accepts, and what it subscribes to.

## 6. Contracts

### 6.1 CTR.2.1 - Rules

Two rows of the table of [CTR.2.1](../v1/06-contracts.md#21-rules) change:

| Item | Value in version 2 |
|---|---|
| Topics | `thermostats/<id>/<kind>`, with `<kind>` = `telemetry`, `actuator` or `command`. The collector subscribes to the temperatures of all the thermostats with the wildcard `+`, and to `thermostats/<id>/actuator` of each registered MQTT thermostat, from its registration to its removal (ADR-0010) |
| Registration | The collector accepts only the messages of the thermostats registered as `MQTT` (C-14); the others are logged and discarded (FR-13). The registration of a running thermostat makes the broker give its retained status to the collector |

### 6.2 CTR.2.2 - Exchanges

The beginning of the sequence diagram of [CTR.2.2](../v1/06-contracts.md#22-exchanges), up to the first temperature,
becomes:

```mermaid
sequenceDiagram
    participant DC as Data collector
    participant B as MQTT broker
    participant T as thermostat-001

    DC->>B: SUBSCRIBE thermostats/+/telemetry
    T->>B: PUBLISH thermostats/thermostat-001/actuator, QoS 1, retained<br/>{"state": "OFF", "timestamp": 1764410000.0}
    Note over DC: thermostat-001 registered (C-14)
    DC->>B: SUBSCRIBE thermostats/thermostat-001/actuator, QoS 1
    B-->>DC: {"state": "OFF", "timestamp": 1764410000.0} (retained)
    loop every 2 s
        T->>B: PUBLISH thermostats/thermostat-001/telemetry, QoS 0<br/>[{"bn": "urn:dev:thermostat-001:", ..., "v": 21.5}]
        B->>DC: temperature
    end
```

The rest of the diagram, with the command tool, does not change.

## 7. Software Design

### 7.1 SWD.2.3 - Configuration

In `config.json` the key `periods.coap_sync_s` becomes `periods.registry_sync_s`, with the same value, `1.0`. Its row
in the table of [SWD.2.3](../v1/07-software-design.md#23-configuration) becomes:

| Key | Meaning | Used by |
|---|---|---|
| `periods.registry_sync_s` | How often the MQTT subscriptions and the CoAP observations are compared with the registrations (SWD.5.5, [SWD.6.2](../v1/07-software-design.md#62-following-the-registrations)) | Collector |

### 7.2 SWD.4.5 - Start-up

One line is added to the diagram of [SWD.4.5](../v1/07-software-design.md#45-start-up), after the connection of the
MQTT input:

```
P->>P: start a thread that calls synchronize() of the MQTT input every second
```

### 7.3 SWD.5.1 - Classes

In the class diagram of [SWD.5.1](../v1/07-software-design.md#51-classes), `MqttCollectorListener` becomes:

```mermaid
classDiagram
    class MqttCollectorListener {
        +subscribed: set~str~
        +attach(client)
        +synchronize()
    }
    MqttCollectorListener --> "1" DataCollector : collector
```

Its row in the table becomes:

| Class | Program | Responsibility |
|---|---|---|
| `MqttCollectorListener` | Data collector | Subscribes to the temperatures of all the thermostats and to the actuator of each registered one (SWD.5.5), and passes them to `DataCollector` |

### 7.4 SWD.5.5 - Following the Registrations

A new section after [SWD.5.4](../v1/07-software-design.md#54-failures-and-recovery):

```mermaid
sequenceDiagram
    participant P as DataCollectorProcess
    participant L as MqttCollectorListener
    participant D as DataCollector
    participant B as MQTT broker

    loop every registry_sync_s, 1 s
        P->>L: synchronize()
        L->>D: devices()
        D-->>L: the registered thermostats
        alt an MQTT thermostat without subscription
            L->>B: SUBSCRIBE thermostats/<id>/actuator, QoS 1
            B-->>L: its retained status
            L->>D: add_actuator_status(status, "MQTT")
        else a subscription of a thermostat no longer registered
            L->>B: UNSUBSCRIBE thermostats/<id>/actuator
        end
    end
```

> The same comparison as the CoAP input ([SWD.6.2](../v1/07-software-design.md#62-following-the-registrations)), in
> a thread of `DataCollectorProcess`. `MqttCollectorListener` keeps in `subscribed` the thermostats whose actuator it
> has subscribed to, and in `on_connect` subscribes again to all of them: after a reconnection the broker gives their
> retained statuses again, and `DataCollector` ignores the ones equal to the last saved
> ([SWD.4.1](../v1/07-software-design.md#41-classes)). `synchronize` runs in its own thread and `on_connect` in the
> thread of Paho: a lock protects `subscribed`.

---

[← 00 - Problem](00-problem.md) · [↑ Smart Thermostat](../../README.md) · [02 - Code Changes →](02-code-changes.md)
