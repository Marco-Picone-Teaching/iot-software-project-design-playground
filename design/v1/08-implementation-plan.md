# 08 - Implementation Plan

[← 07 - Software Design](07-software-design.md) · [↑ Smart Thermostat](../../README.md)

The system is built in phases, in this order. Each phase ends with programs that run together.

## 1. Phases

| Phase | Component | What is implemented | Depends on |
|---|---|---|---|
| 1 | MQTT thermostat | Temperatures and registration | — |
| 2 | MQTT thermostat | Commands and actuator status | 1 |
| 3 | CoAP thermostat | Temperatures, actuator status and commands | 1, 2 |
| 4 | Data collector | Data of the CoAP thermostats | 1, 3 |
| 5 | Data collector | Temperature statistics | 1 |
| 6 | Data collector | HTTP interface | 2, 4, 5 |
| 7 | Whole system | Robustness and restarts | 6 |

## 2. Description of the Phases

### 2.1 MQTT Thermostat: Temperatures and Registration

- The MQTT thermostat measures and publishes its temperature every 2 s.
- The data collector receives the temperatures of the registered thermostats and saves them in the files.
- A thermostat is registered with `POST /api/devices` and can be read with `GET /api/devices/<id>`.
- The settings are read from `config.json`.

**Folders:** `model`, `config`, `codec`, `thermostat`, `mqtt`, `collector`, `storage`, `http`, `process` ·
**Requirements:** FR-02, FR-03, FR-06, FR-07, FR-08, FR-12, QR-04

### 2.2 MQTT Thermostat: Commands and Actuator Status

- The MQTT thermostat executes the commands and publishes every change of its actuator.
- The MQTT command tool sends the commands and shows the confirmation.
- The data collector saves the actuator statuses.

**Folders:** `mqtt`, `collector`, `storage`, `client`, `process` ·
**Requirements:** FR-01, FR-04, FR-05, FR-20, FR-21, FR-22, QR-01

### 2.3 CoAP Thermostat: Temperatures, Actuator Status and Commands

- The CoAP thermostat offers `/temperature` and `/actuator`, with the same logic as the MQTT thermostat.
- The CoAP command tool sends the commands and shows the confirmation.

**Folders:** `coap`, `client`, `process` ·
**Requirements:** FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-20, FR-21, FR-22

### 2.4 Data Collector: Data of the CoAP Thermostats

- The data collector observes the registered CoAP thermostats and saves their data.
- It follows the registrations and the removals, and observes again a thermostat that was restarted.

**Folders:** `coap`, `process` · **Requirements:** FR-10, FR-11

### 2.5 Data Collector: Temperature Statistics

- Every 10 s the data collector computes the temperature statistics of each registered thermostat.

**Folders:** `collector`, `process` · **Requirements:** FR-14

### 2.6 Data Collector: HTTP Interface

- All the other resources: the list of the thermostats, the removal, the temperatures, the actuator statuses and the
  temperature statistics, with their errors.

**Folders:** `http`, `storage` · **Requirements:** FR-09, FR-15, FR-16, FR-17, FR-18, FR-19

### 2.7 Whole System: Robustness and Restarts

- Invalid messages are logged and discarded.
- The programs can be started in any order, and reconnect by themselves.
- After a restart, the collector has its registered thermostats and their latest data again.
- A run with 10 thermostats, 5 MQTT and 5 CoAP.

**Folders:** all · **Requirements:** FR-13, QR-02, QR-03, QR-05

---

[← 07 - Software Design](07-software-design.md) · [↑ Smart Thermostat](../../README.md)
