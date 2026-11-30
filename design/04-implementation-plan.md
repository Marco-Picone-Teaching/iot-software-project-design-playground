# 04 - Implementation Plan

[← ADRs](adr/README.md) · [↑ Smart Thermostat](../README.md)

The work is organized in **increments that cross all the involved components**: each one ends with processes running
together and a behavior that can be observed (in the logs, with the actuation clients, with `curl` or in the CSV
files). The model, the codecs and `SystemConfig` are written in the first increment and extended when needed.

| Increment | Work | Requirements | Contracts / ADRs | Dependencies | Owner | Completion criterion | Status |
|---|---|---|---|---|---|---|---|
| 1 - MQTT telemetry | `TemperatureModel`, `Thermostat`, `PeriodicSampler`, `MqttThermostatPublisher` (telemetry), `MqttCollectorListener`, `DataCollector`, `CsvStore` (telemetry) | FR-02, FR-03, FR-06 | C-01, [Files Read and Written by the System](02-design.md#32-files-read-and-written-by-the-system), ADR-0001, ADR-0006, ADR-0007 | - | Alice, Bob | With the broker, `thermostat-001` and the collector running, `data/telemetry.csv` gains one row every 2 s | Done |
| 2 - MQTT actuation | Commands and actuator changes: `MqttCommandHandler`, actuator changes in `MqttThermostatPublisher`, `MqttActuationClient` and its process, `actuator.csv` | FR-01, FR-04, FR-05, FR-14 | C-02, C-03, ADR-0002 | 1 | Bob | Typing `warm` in the client shows the change; the temperatures rise by 0.5 °C every 2 s; `actuator.csv` gains one row | Done |
| 3 - CoAP thermostat | `ThermostatCoapSite`, `TemperatureResource`, `ActuatorResource`, `CoapThermostatPublisher`, `CoapThermostatProcess`, `CoapActuationClient` and its process | FR-01 ... FR-05, FR-14 | C-04, C-05, C-06 | 1, 2 (same `Thermostat`) | Carol | `aiocoap-client --observe` shows a notification every 2 s; a PUT `COLD` gives `2.04` and a notification | Done |
| 4 - CoAP input of the collector | `CoapCollectorObserver`, started by `DataCollectorProcess` | FR-02, FR-06 | C-04, C-05, ADR-0003 | 1, 3 | Carol, Alice | The rows of `thermostat-002` appear in both CSV files, next to those of `thermostat-001` | Done |
| 5 - Statistics | `StatisticsCalculator`, `StatisticsScheduler`, `DeviceHistory` | FR-08 | ADR-0005 | 1, 4 | Alice | Every 10 s the collector logs mean, standard deviation and number of samples of each thermostat | Done |
| 6 - HTTP API | `CollectorHttpApi`, history and storage information in `DataCollector` | FR-09 ... FR-13 | C-07 ... C-13, ADR-0004 | 1, 2, 4, 5 | Bob | Every endpoint of C-07 ... C-13 answers as in the contract examples, `404` included | Done |
| 7 - Robustness | Invalid messages, automatic reconnection (`connect_async`), retry of the CoAP observation, restart of the collector | FR-07, QR-02, QR-03 | ADR-0002, ADR-0003, ADR-0004 | 1 ... 6 | All | An invalid message is logged and ignored; starting the processes in any order gives the same result; after a restart of the collector the CSV files continue | Done |
| 8 - Configuration and confirmations | `config.json` and `SystemConfig.load` in every process; `confirm` in the actuation clients; silence detection in `CoapCollectorObserver` | FR-15, QR-01, QR-03, QR-04 | C-03, C-06, [Files Read and Written by the System](02-design.md#32-files-read-and-written-by-the-system), [The Observation of a Registered CoAP Thermostat](02-design.md#72-the-observation-of-a-registered-coap-thermostat), ADR-0008 | 1 ... 7 | All | Changing `http_port` in `config.json` moves the API with no change of code; a process without `config.json` exits with `configuration error`; each command prints `[confirmed]` with its time, or `[warning]` with the thermostat stopped; after a restart of `thermostat-002` its temperatures reach the collector again | Done |
| 9 - Storage manager | `StorageManager` and its two subclasses, `InMemoryStorageManager` and `CsvStorageManager` (with `CsvFile` and `devices.csv`), replace `DeviceHistory` and `CsvStore`; `DataCollector` receives a `StorageManager`; duplicate actuator changes ignored | FR-06, FR-09 ... FR-13, QR-02 | C-02, C-13, [Files Read and Written by the System](02-design.md#32-files-read-and-written-by-the-system), [Storage](02-design.md#43-storage), ADR-0009 | 1 ... 8 | Alice | The same `DataCollector` runs with both storages; with the thermostats stopped, after a restart of the collector `/api/devices` and `.../temperature/history` return the data saved before; a restart adds no row to `actuator.csv` | Done |
| 10 - Many thermostats and their registry | Device id (and CoAP address) on the command line of the thermostats and of the clients; `thermostats` removed from `config.json`; `POST` and `DELETE /api/devices`, `DeviceDescription.uri`, `remove_device_description`, `devices.csv` rewritten; `DataCollector` accepts only registered thermostats; `CoapObservationManager` with one observer per registered CoAP thermostat | FR-02, FR-07, FR-13, FR-14, FR-16 ... FR-18, QR-04, QR-05 | C-07, C-14, C-15, [Registration and CoAP Observation in the Collector](02-design.md#7-registration-and-coap-observation-in-the-collector), ADR-0010, ADR-0011 | 9 | Bob, Carol | With two MQTT and two CoAP thermostats running, registering them gives `201` (`409` the second time, `400` for a CoAP thermostat without `uri`) and their data are saved; an unregistered thermostat is logged and discarded; after `DELETE` its data give `404` and no new row is saved; after a restart of the collector the registry is the same; QR-05 with 5 + 5 thermostats | Done |

```mermaid
flowchart LR
    I1["1 - MQTT telemetry"] --> I2["2 - MQTT actuation"]
    I1 --> I3["3 - CoAP thermostat"]
    I2 --> I3
    I3 --> I4["4 - CoAP input<br/>of the collector"]
    I1 --> I4
    I4 --> I5["5 - Statistics"]
    I5 --> I6["6 - HTTP API"]
    I2 --> I6
    I6 --> I7["7 - Robustness"]
    I7 --> I8["8 - Configuration<br/>and confirmations"]
    I8 --> I9["9 - Storage manager"]
    I9 --> I10["10 - Many thermostats<br/>and their registry"]
```

**Early integration.** Increment 1 already connects a real thermostat, the real broker and the real collector:
problems in the topics or in the SenML format appear in the first days, when they are cheap to fix. Increments 2
and 3 can proceed in parallel once the contracts C-02 ... C-06 are agreed: they share `Thermostat` and the codecs.

**Feedback on the documents.** Increment 8 came from the documents, not from the plan: the open question OQ-09
(addresses that change) superseded ADR-0007 with ADR-0008; the rule "transmission is not execution" of the contracts
asked how a client knows that a command was executed (FR-15); and filling the transition table in
[The Observation of a Registered CoAP Thermostat](02-design.md#72-the-observation-of-a-registered-coap-thermostat)
showed that a restarted CoAP thermostat was never observed again. Each change was written in the documents first, then
in the code.

Increment 9 is a refactoring: the behavior seen by the other components does not change, except that the saved data
are available again after a restart (QR-02). It is recorded by ADR-0009, which supersedes ADR-0004; the increments 1,
5 and 6 still name the classes of that time (`CsvStore`, `DeviceHistory`), as a plan records what was done.

Increment 10 corrects the specification itself: "two thermostats" meant two **kinds** of thermostats, not two
devices. Version 1.1 of the [specification](00-project-specification.md) asks for any number of thermostats,
registered through the API; the requirements, the contracts, the design and the code followed, in this order
(ADR-0010, ADR-0011). The earlier increments name `thermostat-001` and `thermostat-002`: they were the only two
thermostats at that time.

**Status.** All the increments are completed; the code is in [`src/smart_thermostat`](../src/smart_thermostat).
