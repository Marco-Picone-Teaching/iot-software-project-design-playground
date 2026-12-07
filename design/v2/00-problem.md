# 00 - Problem

[↑ Smart Thermostat](../../README.md) · [01 - Changes →](01-changes.md)

Version 2 starts from a problem found while running the implementation of [version 1](../v1/00-project-specification.md):
what happened, how to reproduce it, and why the design of version 1 did not foresee it.

## 1. What Happened

An MQTT thermostat was started **before** it was registered in the collector. After the registration its
temperatures were saved, but the collector did not know the state of its actuator:

```
$ curl http://localhost:7070/api/devices/thermostat-001/actuator/current
404 {"error": "no actuator state available yet for thermostat-001"}
```

The thermostat had published its state when it started, and the broker had given it to the collector at once. The
log of the collector shows that the state arrived, but too early:

```
WARNING invalid message on thermostats/thermostat-001/actuator discarded: thermostat thermostat-001 is not registered
```

The thermostat was not registered yet, so the status was discarded, as [FR-13](../v1/02-requirements.md#23-data-collection)
requires. The broker never sends it again: it gives the retained status only once, when a program subscribes.

## 2. How to Reproduce

With the broker running, from the folder of the project:

```bash
# 1. the thermostat first: it publishes its state OFF, retained
uv run python -m smart_thermostat.process.mqtt_thermostat_process --id thermostat-001

# 2. then the collector: it subscribes, receives the state OFF and discards it
uv run python -m smart_thermostat.process.data_collector_process

# 3. then the registration
curl -X POST http://localhost:7070/api/devices -d '{"id": "thermostat-001", "protocol": "MQTT"}'

# 4. the temperatures arrive, the state does not
curl http://localhost:7070/api/devices/thermostat-001/actuator/current
```

## 3. When the Problem Appears

| Case | Current state shown after the registration |
|---|---|
| MQTT thermostat started **after** its registration | Yes: the collector accepts the state it publishes when it starts |
| MQTT thermostat started **before** its registration | **No**, until the first command or the next restart of the collector |
| Restart of the collector, with the thermostat already registered | Yes: the collector subscribes again and receives the retained state |
| CoAP thermostat, in any order | Yes: the observation starts at the registration, and its first answer is the current state |

The problem is hidden by two facts. A command makes the state appear, because the thermostat publishes a new status.
A restart of the collector also makes it appear, because the collector subscribes again and the broker sends the
retained status to the new subscription. So the problem is seen only when nobody sends a command and the collector
is not restarted.

## 4. Why Version 1 Did Not Foresee It

- The open point [REQ.7.3](../v1/02-requirements.md#7-open-points-for-the-design) asked how a program **started
  later** learns the current state of an MQTT thermostat. Nobody asked about a thermostat **registered later**.
- [ADR-0003](../v1/adr/ADR-0003.md) answered that question with the retained status, which the broker gives to every
  new subscription. The answer is right for a program that starts later. It does not cover a thermostat registered
  later: the subscription of the collector does not change when a thermostat is registered.
- [ARCH.3.1](../v1/04-architecture.md#31-mqtt-thermostat) states it explicitly: the collector subscribes **once**, for
  all the thermostats, and *"a registration only changes what the collector accepts"*. The registration and the
  subscription are independent.
- The CoAP input does not have the problem: its observations follow the registrations
  ([SWD.6.2](../v1/07-software-design.md#62-following-the-registrations)), so a new registration starts a new
  observation, whose first answer is the current state. The two inputs were designed differently.

## 5. Impact

| Requirement | Not met |
|---|---|
| [FR-11](../v1/02-requirements.md#23-data-collection) | The collector does not receive the actuator status that the thermostat published before its registration |
| [FR-17](../v1/02-requirements.md#24-data-offered-to-other-applications) | The current state of the actuator is not returned (`404`) until the first command |
| [FR-12](../v1/02-requirements.md#23-data-collection) | The initial state is missing from the saved actuator statuses: the history starts with the first command |

The temperatures are not affected: a new one arrives every 2 s, and the first one after the registration is
accepted.

---

[↑ Smart Thermostat](../../README.md) · [01 - Changes →](01-changes.md)
