# 02 - Requirements

[← 01 - Open Questions and Answers](01-open-questions-and-answers.md) · [↑ Smart Thermostat](../../README.md) · [03 - ADR Definition →](03-adr-definition.md)

## 1. Overview

### 1.1 Context and Goals

A company is evaluating two kinds of room thermostats, **MQTT** and **CoAP**, before buying real devices
([SPEC.1](00-project-specification.md#1-goal)). The system to build is a prototype with **emulated** thermostats of both kinds, in any number, a **data
collector** that registers them and collects and saves their data and computes their statistics, and **command tools** that let a person
command one thermostat and see the result. Other applications register the thermostats and read the collected data.

### 1.2 Users and External Systems

| Who or what | Role | Source |
|---|---|---|
| Operator | Starts the thermostats, registers and removes them, commands a thermostat with a command tool, reads the collected data | [SPEC.2](00-project-specification.md#2-context-what-already-exists-and-what-is-to-be-developed), [SPEC.3](00-project-specification.md#3-what-the-system-must-do) |
| Other applications | Register and remove thermostats, read the collected data | [SPEC.2](00-project-specification.md#2-context-what-already-exists-and-what-is-to-be-developed) |
| MQTT broker | External system that routes the MQTT messages: Mosquitto, already used by the company | [SPEC.2](00-project-specification.md#2-context-what-already-exists-and-what-is-to-be-developed) |

### 1.3 Scope

In scope: thermostats of the two kinds, in any number; one data collector with the list of the registered thermostats;
one command tool for each kind of thermostat; the saving of the data in files; the interface for the other
applications; the settings needed to move the prototype to other computers. What is excluded is listed in
[REQ.6](#6-exclusions).

### 1.4 How to Read the Requirements

| Item | Meaning |
|---|---|
| ID | `FR-xx` functional, `QR-xx` quality, `CON-xx` constraint, `ASM-xx` assumption, `OUT-xx` exclusion. An ID is never reused nor renumbered |
| Source | Where the requirement comes from: a section of the specification (e.g., `SPEC.3`), an answer of the company (e.g., `OQ.3`), or **Team** when the team raised it |
| Document references | `SPEC` [Project Specification](00-project-specification.md), `OQ` [Open Questions and Answers](01-open-questions-and-answers.md), `REQ` this document; the number after the dot is the section (e.g., `SPEC.3`) |
| Acceptance criterion | An observation that tells whether the requirement is met, without saying how it is built |

The requirements say **what** the system must do. **How** it does it is decided later, in the design: what the
requirements leave open is listed in [REQ.7](#7-open-points-for-the-design).

## 2. Functional Requirements

### 2.1 Thermostats

| ID | Requirement | Source | Acceptance criterion |
|---|---|---|---|
| FR-01 | Each thermostat has an actuator with three states, `OFF`, `WARM` (heating) and `COLD` (cooling); it starts in `OFF`. | [SPEC.3](00-project-specification.md#3-what-the-system-must-do), [OQ.2](01-open-questions-and-answers.md#2-effect-of-the-actuator) | Right after the start, the state shown by a command tool is `OFF`. |
| FR-02 | Each thermostat measures the temperature of its room every 2 s and makes it available to the collector. | [SPEC.3](00-project-specification.md#3-what-the-system-must-do) | Consecutive measurements of a thermostat are 2 s ± 0.5 s apart. |
| FR-03 | At every measurement the temperature changes according to the actuator: `WARM` +0.5 °C, `COLD` -0.5 °C, `OFF` a random change between -0.1 and +0.1 °C. It always stays between 5 °C and 35 °C. | [SPEC.3](00-project-specification.md#3-what-the-system-must-do), [OQ.2](01-open-questions-and-answers.md#2-effect-of-the-actuator) | With `WARM`, 10 consecutive measurements increase by 5.0 °C, unless 35 °C is reached. |
| FR-04 | Each thermostat accepts the commands `OFF`, `WARM` and `COLD`, and notifies every **real** change of its actuator, with the new state and its time. A command equal to the current state changes nothing and is not notified. | [SPEC.3](00-project-specification.md#3-what-the-system-must-do), [OQ.3](01-open-questions-and-answers.md#3-result-of-a-command) | Sending `WARM` to a thermostat in `OFF` produces exactly one change; sending `WARM` again produces none. |
| FR-05 | A thermostat discards and logs an invalid command; its state does not change. A CoAP thermostat answers an invalid command with an error. | [OQ.8](01-open-questions-and-answers.md#8-wrong-messages-and-commands) | The command `HOT` produces a log line and no change; a CoAP thermostat answers it with an error. |
| FR-06 | Each thermostat is started with its own identifier and, for a CoAP thermostat, its own address. Several thermostats of each kind can run at the same time, also on one computer. | [SPEC.2](00-project-specification.md#2-context-what-already-exists-and-what-is-to-be-developed), [OQ.9](01-open-questions-and-answers.md#9-addresses-ports-and-identifiers) | Two MQTT and two CoAP thermostats run at the same time on one computer. |

### 2.2 Registration of the Thermostats

| ID | Requirement | Source | Acceptance criterion |
|---|---|---|---|
| FR-07 | A thermostat is registered in the collector with its identifier, its kind (MQTT or CoAP) and, for a CoAP thermostat, its address. The registration is saved before the collector confirms it. | [SPEC.3](00-project-specification.md#3-what-the-system-must-do), [SPEC.4](00-project-specification.md#4-interfaces-and-constraints), [OQ.7](01-open-questions-and-answers.md#7-registration-of-a-thermostat) | A valid registration is confirmed, and the thermostat appears in the list of the registered thermostats. |
| FR-08 | A registration is refused with an error if the identifier is already registered, or if data are missing or wrong (e.g., a CoAP thermostat without address). | [OQ.7](01-open-questions-and-answers.md#7-registration-of-a-thermostat) | Registering the same identifier twice gives an error the second time; the list of the registered thermostats does not change. |
| FR-09 | A registered thermostat can be removed. From then on its data are ignored and no longer shown; the data already saved are kept, and are shown again if the same identifier is registered again. | [SPEC.3](00-project-specification.md#3-what-the-system-must-do), [OQ.10](01-open-questions-and-answers.md#10-removal-of-a-thermostat) | After the removal, asking for the data of the thermostat gives an error and no new data of it are saved; its old data are still in the files. |
| FR-10 | Registrations and removals take effect while the system runs, without restarting any program. | [SPEC.3](00-project-specification.md#3-what-the-system-must-do) | A thermostat registered while the collector runs has its first temperature saved within 5 s. |

### 2.3 Data Collection

| ID | Requirement | Source | Acceptance criterion |
|---|---|---|---|
| FR-11 | The collector receives every temperature and every actuator status of each registered thermostat, of both kinds. | [SPEC.3](00-project-specification.md#3-what-the-system-must-do) | With one registered thermostat of each kind, the temperatures and the actuator statuses of both are saved. |
| FR-12 | The collector saves every temperature (time, thermostat, value) and every actuator status (time, thermostat, state) in files that can be opened with a spreadsheet. The saved data are never modified. | [SPEC.3](00-project-specification.md#3-what-the-system-must-do), [SPEC.4](00-project-specification.md#4-interfaces-and-constraints) | After one minute with two registered thermostats, about 60 new temperatures are saved (30 per thermostat), and the file opens in a spreadsheet. |
| FR-13 | The collector discards and logs an invalid message: not in the expected format, a temperature with another unit, a thermostat in the content different from the one that sent it, an unknown state, or a thermostat that is not registered. | [SPEC.3](00-project-specification.md#3-what-the-system-must-do), [OQ.8](01-open-questions-and-answers.md#8-wrong-messages-and-commands) | A temperature with unit `C` instead of `Cel` produces a log line and is not saved; so does every message of a running thermostat that is not registered. |
| FR-14 | Every 10 s the collector computes the **temperature statistics** of each registered thermostat: the mean and the standard deviation of its **last 10** temperatures. With fewer than 10 it uses the available ones; with none it computes nothing. | [SPEC.3](00-project-specification.md#3-what-the-system-must-do), [OQ.1](01-open-questions-and-answers.md#1-summary-of-the-recent-temperatures) | 10 s after the registration, the temperature statistics of a thermostat report the number of temperatures actually used (e.g., 5). |

### 2.4 Data Offered to Other Applications

| ID | Requirement | Source | Acceptance criterion |
|---|---|---|---|
| FR-15 | The interface returns the list of the registered thermostats, and each one of them, with its kind and, for CoAP, its address. | [SPEC.3](00-project-specification.md#3-what-the-system-must-do), [OQ.6](01-open-questions-and-answers.md#6-data-offered-to-other-applications) | After two registrations the list contains exactly the two thermostats, and each one can be read alone. |
| FR-16 | The interface returns the current temperature and the last 10 temperatures of a thermostat, oldest first. | [SPEC.3](00-project-specification.md#3-what-the-system-must-do), [OQ.6](01-open-questions-and-answers.md#6-data-offered-to-other-applications) | The recent temperatures are at most 10, the oldest first. |
| FR-17 | The interface returns the current state of the actuator and the last 10 actuator statuses of a thermostat. | [SPEC.3](00-project-specification.md#3-what-the-system-must-do), [OQ.6](01-open-questions-and-answers.md#6-data-offered-to-other-applications) | After the commands `WARM` and `COLD`, the recent changes end with `WARM`, `COLD`. |
| FR-18 | The interface returns the latest temperature statistics of a thermostat: mean, standard deviation, unit, number of temperatures used, time of the computation. | [SPEC.3](00-project-specification.md#3-what-the-system-must-do), [OQ.1](01-open-questions-and-answers.md#1-summary-of-the-recent-temperatures), [OQ.6](01-open-questions-and-answers.md#6-data-offered-to-other-applications) | The temperature statistics report at most 10 temperatures used and the unit `Cel`. |
| FR-19 | Asking for a thermostat that is not registered, or for data that do not exist yet, gives a clear error. | [OQ.6](01-open-questions-and-answers.md#6-data-offered-to-other-applications) | Asking for the current temperature of an identifier never registered gives an error that names it. |

### 2.5 Command Tools

| ID | Requirement | Source | Acceptance criterion |
|---|---|---|---|
| FR-20 | A command tool for each kind of thermostat lets a person send `OFF`, `WARM` or `COLD` to one thermostat, chosen when the tool starts (identifier and, for CoAP, address). | [SPEC.2](00-project-specification.md#2-context-what-already-exists-and-what-is-to-be-developed), [SPEC.3](00-project-specification.md#3-what-the-system-must-do) | Typing `warm` in the tool of a thermostat in `OFF` changes its state to `WARM`. |
| FR-21 | The command tool shows the current state of its thermostat when it starts, and every change of the state, also when it is caused by someone else. | [OQ.3](01-open-questions-and-answers.md#3-result-of-a-command) | With two tools on the same thermostat, a command sent by one is shown by both. |
| FR-22 | After each command, the tool waits until the thermostat is in the requested state: it shows the confirmation with the time elapsed since the command, or a warning if the state is not confirmed within 1 s. | [OQ.3](01-open-questions-and-answers.md#3-result-of-a-command) | With the thermostat stopped, a command that changes the state shows a warning after 1 s. |

## 3. Quality Requirements

The characteristic is the one of ISO/IEC 25010; the verification says how the criterion is checked: **Test**
(automatic), **Demonstration** (by running the system), **Inspection** (by reading the code or the documents),
**Analysis** (by measuring).

| ID | Characteristic | Requirement | Source | Verification | Acceptance criterion |
|---|---|---|---|---|---|
| QR-01 | Performance efficiency (time behavior) | On one computer, the change requested by a command is confirmed to the command tool within 1 s. | [SPEC.5](00-project-specification.md#5-expectations), [OQ.3](01-open-questions-and-answers.md#3-result-of-a-command) | Analysis | On 10 commands to an MQTT and to a CoAP thermostat, the time shown with each confirmation is below 1 s, and no warning appears. |
| QR-02 | Reliability (recoverability) | After a restart of the collector the registered thermostats are still registered, all the saved data are kept, and the latest values are shown at once, without waiting for new data. | [SPEC.3](00-project-specification.md#3-what-the-system-must-do), [SPEC.5](00-project-specification.md#5-expectations), [OQ.4](01-open-questions-and-answers.md#4-restart-of-the-collector) | Demonstration | With the thermostats stopped, after a restart of the collector the list of the registered thermostats, the number of saved records and the recent temperatures are the same as before. |
| QR-03 | Reliability (fault tolerance) | The order in which the programs are started does not matter: a registered thermostat started or restarted after the collector, or a broker restarted, reaches the collector by itself within 15 s. | [SPEC.5](00-project-specification.md#5-expectations), [OQ.5](01-open-questions-and-answers.md#5-start-order-and-restarts) | Demonstration | A CoAP thermostat registered and started 30 s later has its first temperature saved within 15 s; after it is stopped and started again, its temperatures are saved again within 15 s. |
| QR-04 | Maintainability (modifiability) | The prototype is moved to another computer without changing the code: addresses, ports, periods and file names are settings. A missing or wrong setting stops the program at start-up, with the reason. | [SPEC.5](00-project-specification.md#5-expectations), [OQ.9](01-open-questions-and-answers.md#9-addresses-ports-and-identifiers) | Inspection, Demonstration | Changing the port of the interface requires no change of the code; a program started with a wrong setting stops at once and names it. |
| QR-05 | Performance efficiency (capacity) | With 10 registered thermostats (5 MQTT, 5 CoAP) running on one computer, every temperature is saved. | [SPEC.5](00-project-specification.md#5-expectations) | Demonstration | In one minute, 300 ± 10 temperatures are saved (30 per thermostat), and no message of a registered thermostat is discarded. |

## 4. Constraints

Imposed by the specification: the team has no choice on them.

| ID | Constraint | Source |
|---|---|---|
| CON-01 | Python 3.12, one [uv](https://docs.astral.sh/uv/) project, `src/` layout, type hints, plain classes. | [SPEC.4](00-project-specification.md#4-interfaces-and-constraints) |
| CON-02 | MQTT with Paho and the Mosquitto broker; CoAP with aiocoap; HTTP with Flask and Flask-RESTful. | [SPEC.2](00-project-specification.md#2-context-what-already-exists-and-what-is-to-be-developed), [SPEC.4](00-project-specification.md#4-interfaces-and-constraints) |
| CON-03 | The thermostats are of two kinds: MQTT thermostats publish through the broker, CoAP thermostats are servers. | [SPEC.1](00-project-specification.md#1-goal), [SPEC.4](00-project-specification.md#4-interfaces-and-constraints) |
| CON-04 | The temperatures are exchanged in SenML+JSON (RFC 8428). | [SPEC.4](00-project-specification.md#4-interfaces-and-constraints) |
| CON-05 | The other applications use an HTTP interface offered by the collector. | [SPEC.4](00-project-specification.md#4-interfaces-and-constraints) |
| CON-06 | The data are saved in CSV files; no database. | [SPEC.4](00-project-specification.md#4-interfaces-and-constraints) |
| CON-07 | The thermostats are emulated, with the temperature model of FR-03. | [SPEC.1](00-project-specification.md#1-goal), [SPEC.2](00-project-specification.md#2-context-what-already-exists-and-what-is-to-be-developed) |

## 5. Assumptions

Facts taken as true without checking them; each one says what changes if it turns out to be false.

| ID | Assumption | Source | If it is false |
|---|---|---|---|
| ASM-01 | All the programs run on one computer or on an isolated company network, and their clocks are synchronized. | [SPEC.5](00-project-specification.md#5-expectations) | The times of different thermostats cannot be compared; without isolation, authentication (OUT-03) becomes necessary. |
| ASM-02 | Each thermostat is started with an identifier that is unique in the system, and is registered with the same identifier and, for CoAP, the same address. | [OQ.7](01-open-questions-and-answers.md#7-registration-of-a-thermostat), [OQ.9](01-open-questions-and-answers.md#9-addresses-ports-and-identifiers) | The data of two thermostats with the same identifier are mixed; a CoAP thermostat registered with a wrong address is never reached. |
| ASM-03 | The Mosquitto broker is reachable without authentication at an address known to the programs. | [SPEC.2](00-project-specification.md#2-context-what-already-exists-and-what-is-to-be-developed) | The MQTT programs cannot start; with authentication, the credentials become a setting. |

## 6. Exclusions

| ID | Excluded from the prototype | Source |
|---|---|---|
| OUT-01 | Automatic control of the temperature (setpoints, schedules) and alarms | [SPEC.6](00-project-specification.md#6-out-of-scope-for-the-prototype) |
| OUT-02 | A user interface or a dashboard: the data are read through the interface for the other applications | [SPEC.6](00-project-specification.md#6-out-of-scope-for-the-prototype) |
| OUT-03 | Authentication and encryption (valid only under ASM-01) | [SPEC.6](00-project-specification.md#6-out-of-scope-for-the-prototype) |
| OUT-04 | A database, and queries on the old data through the interface | [SPEC.6](00-project-specification.md#6-out-of-scope-for-the-prototype) |
| OUT-05 | Automatic discovery of the thermostats: they are registered explicitly (FR-07) | [SPEC.6](00-project-specification.md#6-out-of-scope-for-the-prototype) |
| OUT-06 | Commands sent through the interface for the other applications: they are sent with the command tools | [SPEC.6](00-project-specification.md#6-out-of-scope-for-the-prototype) |
| OUT-07 | Detection of a thermostat that has stopped | Team: not asked by the specification |

## 7. Open Points for the Design

The requirements fix **what** must happen; in several places they can be met in more than one way. These are the
questions of **how** that the design must answer, with the requirements they come from. Some were explicitly left to
the team by the company.

| # | How? | From |
|---|---|---|
| 7.1 | How do the two kinds of thermostats share the same behavior, when only the protocol differs? | FR-01, FR-02, FR-03, FR-04, FR-05, CON-03 |
| 7.2 | How does the collector receive the data of a CoAP thermostat, which is a server and does not send anything by itself? | FR-11, CON-03 |
| 7.3 | How does a command tool, or the collector, started later, learn the current state of an MQTT thermostat? | FR-21, QR-03 |
| 7.4 | How are the data kept, so that they survive a restart and the latest values are shown at once? | FR-12, QR-02, CON-06 |
| 7.5 | How is the list of the registered thermostats saved, so that a crash never damages it? | FR-07, QR-02 |
| 7.6 | Who computes the temperature statistics, and where? | FR-14, FR-18 |
| 7.7 | In which format are the data that are not temperatures exchanged, and which are the addresses of the interface? | FR-15, FR-16, FR-17, FR-18, FR-19, CON-04, CON-05 ([OQ.6](01-open-questions-and-answers.md#6-data-offered-to-other-applications): left to the team) |
| 7.8 | Where and in which form are the settings written, and how is the identity of each thermostat given? | FR-06, QR-04 ([OQ.9](01-open-questions-and-answers.md#9-addresses-ports-and-identifiers): left to the team) |
| 7.9 | How do the programs notice that a thermostat, or the broker, is back, and reconnect? | QR-03 ([OQ.5](01-open-questions-and-answers.md#5-start-order-and-restarts): left to the team) |

---

[← 01 - Open Questions and Answers](01-open-questions-and-answers.md) · [↑ Smart Thermostat](../../README.md) · [03 - ADR Definition →](03-adr-definition.md)
