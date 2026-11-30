# 00 - Project Specification

[↑ Smart Thermostat](../README.md) · [01 - Requirements →](01-requirements.md)

This page plays the role of the **project specification**: the document that describes the need and starts the
project, before any requirement or design has been written. Like most real specifications, it is written from the
point of view of who asks for the system: it is clear on the goals, partly informal, and it leaves some points open.
The [requirements](01-requirements.md) turn each statement into a requirement, a constraint, an assumption or an
exclusion, and link to the section of this page it comes from; each open question is cited as **OQ-xx**.

---

## Smart Thermostat Data Collection - Project Specification

**Version:** 1.1 · **Scope:** laboratory prototype

### 1. Goal

A laboratory is evaluating two **kinds** of room thermostats, which differ in how they are connected: **MQTT
thermostats** publish their data through a broker, **CoAP thermostats** are servers that are queried. Before buying
real devices, it wants a prototype with **emulated** thermostats of both kinds, in any number, whose data are
collected in one place and made available to other applications.

### 2. Context: What Already Exists and What Is to Be Developed

| Part | Role in the system | To be developed? |
|---|---|---|
| Thermostats, of two kinds (MQTT and CoAP) | Measure the temperature of a room and drive an actuator that heats or cools it; several thermostats of each kind can be in use at the same time | **Yes**, emulated in software |
| Data collector | Keeps the list of the thermostats in use; collects, saves and summarizes their data; offers them to other applications | **Yes** |
| Command tools | Let a person command one thermostat and see what happens | **Yes** |
| MQTT broker | Routes the MQTT messages | No: Mosquitto, as in the laboratories |
| Other applications | Register the thermostats in use and read the collected data | No: they will use the interface offered by the collector |

### 3. What the System Must Do

- Each thermostat measures the temperature of its room **every 2 seconds**.
- Each thermostat has an **actuator** with three states: off, heating, cooling. The actuator changes the temperature
  of the room: it rises while heating, it falls while cooling, it stays almost constant when off.
- A person must be able to **command** each thermostat and **see the result** of the command.
- The thermostats in use are **registered** in the collector through its HTTP API, by an operator or by another
  application, and **removed** when they are no longer in use, **without restarting anything**. The collector works
  only with the registered thermostats: data coming from a thermostat that is not registered must be **ignored**.
- The registered thermostats must still be valid **after a restart** of the collector, without registering them
  again.
- All the temperatures and all the changes of the actuators must be **collected in one place** and **saved to files**
  that can be opened with a spreadsheet.
- The collector must keep a **summary of the recent temperatures** of each thermostat (average and variability).
- The collected data (registered thermostats, latest values, recent values, summary, how much data has been saved)
  must be **available to other applications** through the same **HTTP API**.

### 4. Interfaces and Constraints

- The two kinds of thermostats use **MQTT** and **CoAP**: comparing them is the reason of the prototype. To register
  a CoAP thermostat, its **address** must be given, since the collector has to reach it.
- Temperatures are exchanged in **SenML+JSON** (RFC 8428), the format of the devices under evaluation.
- The software is written in **Python 3.12**, as a [uv](https://docs.astral.sh/uv/) project, with the libraries and
  the conventions of the laboratories (Paho, aiocoap, Flask; `src/` layout, type hints, plain classes).
- The data are saved in **CSV files**: no database is available on the laboratory computers.

### 5. Expectations

- Commands must feel **immediate** to the person who sends them.
- Up to about **10 thermostats** in total, of both kinds, run on **one laptop** (or on the laboratory network),
  started by hand from several terminals.
- The collector may be **restarted** (e.g., after an update): the data saved before must not be lost.
- The programs are started **by hand, in any order**; the broker may also be restarted.
- Addresses and ports will change when the prototype moves to other computers.

### 6. Out of Scope for the Prototype

- Automatic control of the temperature (setpoints, schedules) and alarms.
- A user interface or a dashboard.
- Authentication and encryption.
- A database, and queries on the old data through the API.
- Automatic discovery of the thermostats: they are registered explicitly (Section 3).
- Commands sent through the HTTP API.

### 7. Expected Deliverables

- Working software, demonstrated with several thermostats of both kinds, the command tools and HTTP calls (e.g.,
  `curl`), including the registration and the removal of thermostats.
- The documentation of the system and of its interfaces.
- The instructions to install, configure and run it.

### 8. Open Questions

| ID | Open question | Why it is still open |
|---|---|---|
| OQ-01 | What is a *"summary of the recent temperatures"*: which values, how many, how often is it updated? | "Average and variability" is clear, "recent" is not |
| OQ-02 | How much does the actuator change the temperature, and within which limits? | The thermostats are emulated: their behavior must be defined to be checked |
| OQ-03 | What does *"see the result of a command"* mean, and how fast is *"immediate"*? | A command can be sent without being executed (thermostat stopped, invalid command) |
| OQ-04 | What happens to the saved data, and to the data in memory, when the collector restarts? | The specification asks not to lose data, but not which ones |
| OQ-05 | What happens if a thermostat starts after the collector, or the broker restarts? | The programs are started by hand, in any order |
| OQ-06 | Which data does the API return, in which format, and how many recent values? | "Available to other applications" does not define the interface |
| OQ-07 | Which information is needed to register a thermostat, and what happens if it is registered twice, or with wrong data? | The specification asks for a registration, not for its content |
| OQ-08 | What is a *"wrong"* message or command, and what happens to it? | Every input from the network can be malformed |
| OQ-09 | Where are addresses, ports and identifiers set? | They change when the prototype moves ([Expectations](#5-expectations)), and the number of thermostats is not fixed |
| OQ-10 | What happens when a thermostat is removed, and to the messages it may still send? | A removed thermostat can still be running |

---

[↑ Smart Thermostat](../README.md) · [01 - Requirements →](01-requirements.md)
