# ADR-0001 - One Thermostat Logic, Two Protocol Adapters

- Status: Accepted
- Date: 2026-11-30
- Related: FR-01 ... FR-05, ADR-0003

## Context
The two thermostats must behave in exactly the same way (actuator states, temperature model, commands): only the
protocol is different, MQTT for `thermostat-001` and CoAP for `thermostat-002`. With MQTT the thermostat **pushes**
its data to a broker; with CoAP it is a **server** whose resources are read or observed.

## Alternatives
1. Two independent programs, one per protocol, each with its own copy of the logic.
2. One `Thermostat` class with the logic, which calls an abstract `ThermostatPublisher`; one publisher per protocol
   (`MqttThermostatPublisher`, `CoapThermostatPublisher`) and one command input per protocol (`MqttCommandHandler`,
   `ActuatorResource.render_put`).
3. One thermostat that speaks both protocols at the same time.

## Decision
Option 2. The behavior is written once and does not import any network library; adding a third protocol means adding
a publisher and a command input, without touching the logic. Option 1 would duplicate the logic, and the two copies
would diverge; option 3 does not correspond to the scenario (each thermostat has one protocol).

## Consequences
+ FR-01 ... FR-05 are implemented once, in `Thermostat` and `TemperatureModel`.
+ The logic can be run without a broker or a server, with any `ThermostatPublisher`.
- The "publish" of the CoAP adapter is not a real publish: it updates the resources, which notify their observers.
  It must run in the asyncio event loop of the CoAP server, so `thermostat-002` samples in that loop and not in a
  thread (`PeriodicSampler` is used only by `thermostat-001`).
- Commands arrive from other threads (Paho) or from the server: `Thermostat` needs a lock.
