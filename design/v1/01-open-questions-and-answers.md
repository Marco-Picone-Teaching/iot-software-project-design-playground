# 01 - Open Questions and Answers

[← 00 - Project Specification](00-project-specification.md) · [↑ Smart Thermostat](../../README.md) · [02 - Requirements →](02-requirements.md)

The questions that the team wrote while reading the [project specification](00-project-specification.md), and the
answers given by the company in a meeting. A statement of the specification becomes a question when it cannot be
checked as it is written, or when it does not say what happens if something goes wrong. Some answers leave the choice
to the team: they are marked **Left to the team**.

| Section | Question | From | Importance |
|---|---|---|---|
| [OQ.1](#1-summary-of-the-recent-temperatures) | What is a *"summary of the recent temperatures"*? | [SPEC.3](00-project-specification.md#3-what-the-system-must-do) | Medium |
| [OQ.2](#2-effect-of-the-actuator) | How much does the actuator change the temperature? | [SPEC.3](00-project-specification.md#3-what-the-system-must-do) | Medium |
| [OQ.3](#3-result-of-a-command) | What does *"see the result of a command"* mean, and how fast is *"immediate"*? | [SPEC.3](00-project-specification.md#3-what-the-system-must-do), [SPEC.5](00-project-specification.md#5-expectations) | High |
| [OQ.4](#4-restart-of-the-collector) | What must survive a restart of the collector? | [SPEC.5](00-project-specification.md#5-expectations) | High |
| [OQ.5](#5-start-order-and-restarts) | What happens if a program starts late, or the broker restarts? | [SPEC.5](00-project-specification.md#5-expectations) | High |
| [OQ.6](#6-data-offered-to-other-applications) | Which data does the API return, and in which format? | [SPEC.3](00-project-specification.md#3-what-the-system-must-do), [SPEC.4](00-project-specification.md#4-interfaces-and-constraints) | High |
| [OQ.7](#7-registration-of-a-thermostat) | Which information registers a thermostat, and what if it is wrong or repeated? | [SPEC.3](00-project-specification.md#3-what-the-system-must-do), [SPEC.4](00-project-specification.md#4-interfaces-and-constraints) | High |
| [OQ.8](#8-wrong-messages-and-commands) | What is a *"wrong"* message or command, and what happens to it? | [SPEC.3](00-project-specification.md#3-what-the-system-must-do) | Medium |
| [OQ.9](#9-addresses-ports-and-identifiers) | Where are addresses, ports and identifiers set? | [SPEC.5](00-project-specification.md#5-expectations) | Medium |
| [OQ.10](#10-removal-of-a-thermostat) | What happens when a thermostat is removed? | [SPEC.3](00-project-specification.md#3-what-the-system-must-do) | Medium |

**Importance**: *High* when a wrong guess would change the interfaces or lose data, and would be expensive to fix
later; *Medium* when it changes a behavior that can be corrected locally.

## 1. Summary of the Recent Temperatures

**Question.** Which values make the *"summary"*, how many temperatures are *"recent"*, and how often is the summary
updated?

**Why it matters.** "Average and variability" is clear, "recent" is not: without a number nobody can check that the
summary is right.

**Answer.**
> The mean and the standard deviation of the **last 10 temperatures** of each thermostat, updated **every 10 seconds**.
> If a thermostat has fewer than 10 temperatures, use the ones available, and tell us how many were used. If it has
> none, there is no summary yet.

## 2. Effect of the Actuator

**Question.** How much does the actuator change the temperature at each measurement, and within which limits?

**Why it matters.** The thermostats are emulated: their behavior must be defined, otherwise it cannot be checked.

**Answer.**
> At every measurement: **+0.5 °C** while heating, **-0.5 °C** while cooling, a random change between **-0.1 and
> +0.1 °C** when off. The temperature always stays between **5 °C and 35 °C**. A thermostat starts with the actuator
> off.

## 3. Result of a Command

**Question.** What must the person see after a command, and how fast is *"immediate"*? What if the command is not
executed?

**Why it matters.** A command can be sent without being executed (thermostat stopped, invalid command): if the person
sees only that the command was sent, they may believe that it was executed.

**Answer.**
> The person must see the **new state of the actuator**, confirmed by the thermostat, within **1 second** when
> everything runs on one computer. If the confirmation does not arrive, the tool must say so. The tool must also show
> the current state as soon as it starts, and every change of the state, also when it is caused by someone else.
> A command equal to the current state changes nothing.

## 4. Restart of the Collector

**Question.** When the collector restarts, which data must still be there: the files only, or also what the
collector shows to the other applications?

**Why it matters.** "The data saved before must not be lost" can mean only that the files are kept, or also that the
collector shows the same data as before the restart: the second one changes how the data are kept.

**Answer.**
> The files must keep everything. After a restart the collector must show the **same registered thermostats** and their
> **latest values**, as before, without waiting for new data. The summary can be computed again.

## 5. Start Order and Restarts

**Question.** What happens if a thermostat starts after the collector, a thermostat is restarted, or the broker is
restarted?

**Why it matters.** The programs are started by hand, in any order: if the order matters, a demonstration fails
because of how the terminals were opened.

**Answer.**
> The order must not matter: a thermostat started later, or restarted, must reach the collector **by itself**, within
> **15 seconds**, and the same after a restart of the broker. Nobody must restart the other programs.

**Left to the team:** how the programs notice the problem and reconnect.

## 6. Data Offered to Other Applications

**Question.** Which data does the HTTP API return, in which format, and how many *"recent values"*?

**Why it matters.** The API is the interface used by other applications, written by other people: once they use it,
changing it is expensive.

**Answer.**
> For each registered thermostat: its kind and address, the current temperature and the last **10** temperatures, the
> current state of the actuator and its last **10** changes, the latest summary (mean, standard deviation, unit, number
> of temperatures used, time of the computation).
> Temperatures in **SenML+JSON**, as everywhere else. Asking for a thermostat that is not registered, or for data that
> do not exist yet, must give a clear error.

**Left to the team:** the format of everything that is not a temperature, and the addresses of the API.

## 7. Registration of a Thermostat

**Question.** Which information is needed to register a thermostat? What happens if it is registered twice, or with
wrong data?

**Why it matters.** The specification asks for a registration, not for its content: the collector must know enough to
recognize the data of the thermostat and, for CoAP, to reach it.

**Answer.**
> Its **identifier**, its **kind** (MQTT or CoAP) and, for a CoAP thermostat, its **address**. Registering an
> identifier that is already registered is an error, and so is a registration with missing or wrong data. When the
> collector says that a thermostat is registered, the registration must already be saved.

## 8. Wrong Messages and Commands

**Question.** What is a *"wrong"* message or command, and what must happen to it?

**Why it matters.** Every input from the network can be malformed, or come from a thermostat that should not send it:
a wrong message must not stop a program, nor change its data.

**Answer.**
> A message that is not in the expected format, a temperature with another unit, data whose thermostat does not match,
> an unknown command or state, data of a thermostat that is not registered. It must be **discarded** and **written in
> the log**; nothing must change and nothing must stop. A command for a CoAP thermostat that is wrong must be refused
> with an error.

## 9. Addresses, Ports and Identifiers

**Question.** Where are the addresses, the ports and the identifiers of the thermostats set?

**Why it matters.** They change when the prototype moves to other computers, and the number of thermostats is not
fixed: if they are written in the code, every move is a change of the code.

**Answer.**
> We must be able to move the prototype to another computer **without changing the code**. A wrong setting must be
> reported when a program starts, not later. Each thermostat is started by hand, so it is fine to give its identifier
> (and, for CoAP, its address) when it is started.

**Left to the team:** where and in which form the settings are written.

## 10. Removal of a Thermostat

**Question.** What happens when a thermostat is removed: to its data, and to the messages that it may still send?

**Why it matters.** A removed thermostat can still be running and sending data.

**Answer.**
> From the removal on, its messages are ignored and its data are no longer shown. **Do not delete** the data already
> saved: we may need them. If the same thermostat is registered again, its old data can be shown again.

---

[← 00 - Project Specification](00-project-specification.md) · [↑ Smart Thermostat](../../README.md) · [02 - Requirements →](02-requirements.md)
