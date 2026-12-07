# 03 - ADR Definition

[← 02 - Requirements](02-requirements.md) · [↑ Smart Thermostat](../../README.md) · [ADR-0001 →](adr/ADR-0001.md) · [04 - Architecture →](04-architecture.md)

This document takes the open points of [REQ.7](02-requirements.md#7-open-points-for-the-design), the questions of **how** that the requirements leave open, and
defines for each one the **decision** to take. For each open point it gives the question, the requirements it comes
from, why it needs a decision, and the **ADR** (Architecture Decision Record) that answers it.

An open point needs an ADR when there are **several reasonable ways** to answer it, and the choice is **expensive to
change later**: it affects more than one part of the system, an interface used by others, or the data already saved.
When there is only one reasonable way, or the choice can be changed in one place, a short note in the design is
enough: [REQ.7.9](#11-reconnection-of-the-programs) is such a case.

## 1. Summary

| Open point | Question | ADR |
|---|---|---|
| [REQ.7.1](02-requirements.md#7-open-points-for-the-design) | How do the two kinds of thermostats share the same behavior? | [ADR-0001](adr/ADR-0001.md) |
| [REQ.7.2](02-requirements.md#7-open-points-for-the-design) | How does the collector receive the data of a CoAP thermostat? | [ADR-0002](adr/ADR-0002.md) |
| [REQ.7.3](02-requirements.md#7-open-points-for-the-design) | How does a program started later learn the current state of an MQTT thermostat? | [ADR-0003](adr/ADR-0003.md) |
| [REQ.7.4](02-requirements.md#7-open-points-for-the-design) | How are the data kept, so that they survive a restart? | [ADR-0004](adr/ADR-0004.md) |
| [REQ.7.5](02-requirements.md#7-open-points-for-the-design) | How is the list of the registered thermostats saved, so that a crash never damages it? | [ADR-0005](adr/ADR-0005.md) |
| [REQ.7.6](02-requirements.md#7-open-points-for-the-design) | Who computes the temperature statistics, and where? | [ADR-0006](adr/ADR-0006.md) |
| [REQ.7.7](02-requirements.md#7-open-points-for-the-design) | In which format are the data that are not temperatures exchanged? | [ADR-0007](adr/ADR-0007.md) |
| [REQ.7.8](02-requirements.md#7-open-points-for-the-design) | Where are the settings written, and how is the identity of each thermostat given? | [ADR-0008](adr/ADR-0008.md), [ADR-0009](adr/ADR-0009.md) |
| [REQ.7.9](02-requirements.md#7-open-points-for-the-design) | How do the programs notice that a thermostat, or the broker, is back? | No ADR |

## 2. How an ADR Is Written

Each ADR is a file in the folder [adr](adr/), and has the same four sections. It refers only to the documents written
before it: SPEC, OQ, REQ, this document, and the ADRs with a lower number.

| Section | Content |
|---|---|
| 1. Context | The open point, the requirements involved, and the facts that make the choice difficult |
| 2. Alternatives | Every reasonable way of answering, each with its advantages (+) and its disadvantages (-) |
| 3. Decision | The chosen alternative, and why it is better than the others **for this system** |
| 4. Consequences | What the decision makes easier (+) and what it makes harder (-): the price accepted |

At the top, each ADR gives its **status** (*Accepted* when the decision is in force), the open point it **answers**
and the **requirements** involved. A decision is not deleted when it changes: a new ADR replaces it.

## 3. Shared Thermostat Behavior

**Open point:** [REQ.7.1](02-requirements.md#7-open-points-for-the-design) · **From:** FR-01, FR-02, FR-03, FR-04, FR-05 ([REQ.2.1](02-requirements.md#21-thermostats)), CON-03 ([REQ.4](02-requirements.md#4-constraints))

> How do the two kinds of thermostats share the same behavior, when only the protocol differs?

**Why it needs a decision.** The temperature model, the actuator and the validation of the commands are the same for
both kinds; only the way they talk to the network differs. Writing the behavior twice, or once with the two protocols
mixed in, are both possible, and the choice shapes the structure of every thermostat program.

**Answered by:** [ADR-0001](adr/ADR-0001.md)

## 4. Data of a CoAP Thermostat

**Open point:** [REQ.7.2](02-requirements.md#7-open-points-for-the-design) · **From:** FR-11 ([REQ.2.3](02-requirements.md#23-data-collection)), CON-03 ([REQ.4](02-requirements.md#4-constraints))

> How does the collector receive the data of a CoAP thermostat, which is a server and does not send anything by itself?

**Why it needs a decision.** The collector can ask for the data at regular intervals, or ask to be notified of every
change. The two ways differ in traffic, delay, and in what happens when the thermostat restarts.

**Answered by:** [ADR-0002](adr/ADR-0002.md)

## 5. Current State of an MQTT Thermostat

**Open point:** [REQ.7.3](02-requirements.md#7-open-points-for-the-design) · **From:** FR-21 ([REQ.2.5](02-requirements.md#25-command-tools)), QR-03 ([REQ.3](02-requirements.md#3-quality-requirements))

> How does a command tool, or the collector, started later, learn the current state of an MQTT thermostat?

**Why it needs a decision.** With MQTT the thermostat publishes and does not know who listens: a program that
subscribes after the last change has missed it. The broker can keep the last message, or the thermostat can publish
its state again; the choice also fixes the delivery guarantees of every message.

**Answered by:** [ADR-0003](adr/ADR-0003.md)

## 6. Keeping the Collected Data

**Open point:** [REQ.7.4](02-requirements.md#7-open-points-for-the-design) · **From:** FR-12 ([REQ.2.3](02-requirements.md#23-data-collection)), QR-02 ([REQ.3](02-requirements.md#3-quality-requirements)), CON-06 ([REQ.4](02-requirements.md#4-constraints))

> How are the data kept, so that they survive a restart and the latest values are shown at once?

**Why it needs a decision.** The data must be in CSV files, but the collector also needs them in memory to answer
quickly. Where the files are read and written, and whether the rest of the collector knows about them, decides how
easy it is to change the storage later.

**Answered by:** [ADR-0004](adr/ADR-0004.md)

## 7. Saving the Registered Thermostats

**Open point:** [REQ.7.5](02-requirements.md#7-open-points-for-the-design) · **From:** FR-07 ([REQ.2.2](02-requirements.md#22-registration-of-the-thermostats)), QR-02 ([REQ.3](02-requirements.md#3-quality-requirements))

> How is the list of the registered thermostats saved, so that a crash never damages it?

**Why it needs a decision.** Registrations and removals change the list while the collector runs. The list can be
kept as a log of the changes, or rewritten as a whole at every change: the two ways differ in what a crash in the
middle of a write leaves in the file.

**Answered by:** [ADR-0005](adr/ADR-0005.md)

## 8. Computing the Temperature Statistics

**Open point:** [REQ.7.6](02-requirements.md#7-open-points-for-the-design) · **From:** FR-14 ([REQ.2.3](02-requirements.md#23-data-collection)), FR-18 ([REQ.2.4](02-requirements.md#24-data-offered-to-other-applications))

> Who computes the temperature statistics, and where?

**Why it needs a decision.** The statistics can be computed by each thermostat, by the collector, or when it is asked
for. The choice decides which temperatures are used, how often the work is done, and what the other applications see.

**Answered by:** [ADR-0006](adr/ADR-0006.md)

## 9. Format of the Exchanged Data

**Open point:** [REQ.7.7](02-requirements.md#7-open-points-for-the-design) · **From:** FR-15, FR-16, FR-17, FR-18, FR-19 ([REQ.2.4](02-requirements.md#24-data-offered-to-other-applications)), CON-04, CON-05 ([REQ.4](02-requirements.md#4-constraints)) ·
left to the team in [OQ.6](01-open-questions-and-answers.md#6-data-offered-to-other-applications)

> In which format are the data that are not temperatures exchanged?

**Why it needs a decision.** The temperatures must be in SenML+JSON; for the commands, the actuator states, the
registrations and the temperature statistics the format is free. Using SenML everywhere, or plain JSON for the rest, changes every
message and the interface used by the other applications.

**Answered by:** [ADR-0007](adr/ADR-0007.md)

## 10. Settings and Identity of the Thermostats

**Open point:** [REQ.7.8](02-requirements.md#7-open-points-for-the-design) · **From:** FR-06 ([REQ.2.1](02-requirements.md#21-thermostats)), QR-04 ([REQ.3](02-requirements.md#3-quality-requirements)) · left to the team in [OQ.9](01-open-questions-and-answers.md#9-addresses-ports-and-identifiers)

> Where and in which form are the settings written, and how is the identity of each thermostat given?

**Why it needs a decision.** It contains two decisions. The settings shared by all the programs can be written in the
code, in environment variables or in a file. The identity of a thermostat is different for every running copy of the
same program, so it cannot be a shared setting.

**Answered by:** [ADR-0008](adr/ADR-0008.md) (settings), [ADR-0009](adr/ADR-0009.md) (identity of a thermostat)

## 11. Reconnection of the Programs

**Open point:** [REQ.7.9](02-requirements.md#7-open-points-for-the-design) · **From:** QR-03 ([REQ.3](02-requirements.md#3-quality-requirements)) · left to the team in [OQ.5](01-open-questions-and-answers.md#5-start-order-and-restarts)

> How do the programs notice that a thermostat, or the broker, is back, and reconnect?

**No ADR.** There is no real choice to make: the MQTT library already reconnects to the broker by itself, and a CoAP
observation that stays silent for too long is simply started again. How this is done is described in the design.

---

[← 02 - Requirements](02-requirements.md) · [↑ Smart Thermostat](../../README.md) · [ADR-0001 →](adr/ADR-0001.md) · [04 - Architecture →](04-architecture.md)
