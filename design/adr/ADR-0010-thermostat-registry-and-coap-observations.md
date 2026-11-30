# ADR-0010 - A Registry of Thermostats, with One CoAP Observation per Registered Thermostat

- Status: Accepted
- Date: 2026-11-30
- Related: FR-07, FR-13, FR-16, FR-17, FR-18, CON-07, [OQ-07](../00-project-specification.md#8-open-questions),
  [OQ-10](../00-project-specification.md#8-open-questions), C-07, C-14, C-15, ADR-0003, ADR-0009

## Context
The specification asks that the thermostats in use are registered and removed through the HTTP API, without restarting
anything, that the registrations survive a restart, and that the data of thermostats that are not registered are ignored
([What the System Must Do](../00-project-specification.md#3-what-the-system-must-do), CON-07). Several thermostats of
each kind can be in use. Three things are not said: how the registry is kept, how the collector starts and stops
receiving the data of a CoAP thermostat (it must observe it,
[ADR-0003](ADR-0003-collector-observes-the-coap-thermostat.md)), and what happens to the data of a removed thermostat
([OQ-10](../00-project-specification.md#8-open-questions)).

## Alternatives
**How the registry is kept**
1. In `devices.csv`, only appended to, with one row per registration and one per removal (a log of events).
2. In `devices.csv`, one row per registered thermostat, rewritten at every registration and removal.

**How the CoAP observations follow the registry**
3. The HTTP API, after a registration or a removal, asks the CoAP thread to start or stop an observation (a call
   from the Flask thread into the asyncio loop of the CoAP thread).
4. A `CoapObservationManager`, in the CoAP thread, compares the registered CoAP thermostats with the running
   observations every second, and starts or stops what differs.
5. All the observations are stopped and started again at every change.

**What happens to the data of a removed thermostat**
6. They are deleted from the CSV files.
7. They are kept; the thermostat is no longer accepted nor shown.

## Decision
Options 2, 4 and 7.

- `devices.csv` is the registry: small (a row per thermostat) and read by people, so it shows the current
  thermostats, not their history. It is rewritten through a temporary file, so that a crash leaves either the old or
  the new file. The `StorageManager` gets `remove_device_description`, next to `store_device_description` (as in the
  *Python OOP* laboratory).
- `CoapObservationManager` only reads the registry: the HTTP API and the CoAP thread do not call each other, and the
  same comparison starts the observations at start-up, after a registration and after a restart of the collector.
  A new thermostat is observed within one second (`periods.coap_sync_s`). Option 3 needs a thread-safe call into the
  event loop and a separate path for the start-up; option 5 interrupts the observations of all the other
  thermostats.
- The specification does not ask to delete data (OUT-09): the rows stay in the files, and the data come back if the
  same device id is registered again. Deleting rows from an append-only file (option 6) would mean rewriting it.

A message of a thermostat that is not registered, or that arrives through the other protocol, is rejected by the
`DataCollector` with `ValueError`, like any other invalid message (FR-07).

## Consequences
+ Any number of thermostats of each kind; registration and removal take effect without restarts.
+ One place decides what is accepted (`DataCollector`), whatever the protocol.
- A registered CoAP thermostat is observed up to one second after its registration, and its last notifications may
  arrive after its removal (they are discarded).
- A running thermostat that is not registered fills the log with one warning per message.
- The data of a removed thermostat stay in the files and in memory (at most 10 items per kind).
