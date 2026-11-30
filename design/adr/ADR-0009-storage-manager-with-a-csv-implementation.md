# ADR-0009 - A StorageManager with a CSV Implementation

- Status: Accepted
- Date: 2026-11-30
- Supersedes: [ADR-0004](ADR-0004-csv-files-and-in-memory-history.md)
- Related: FR-06, FR-09 ... FR-13, QR-02, CON-06, OUT-05, C-02, C-07 ... C-13

## Context
With [ADR-0004](ADR-0004-csv-files-and-in-memory-history.md) the `DataCollector` did three jobs at once: the logic
(devices, statistics), the in-memory histories (`DeviceHistory`) and the CSV files (`CsvStore`, CSV rows and headers).
Consequences:
- the logic of the collector could not be used without CSV files, and storing the data elsewhere meant rewriting it;
- after a restart the histories were empty: the API showed nothing (and no known thermostat) until new messages
  arrived, although the files contained everything (QR-02 asked only that the files were kept);
- the retained actuator change received at every restart was written again (ADR-0002).

## Alternatives
1. Keep ADR-0004 as it is.
2. Read the CSV files at every API request, with no data in memory.
3. A `StorageManager` class that centralizes the methods to store and retrieve the data and hides how they are kept
   (as in the *Python OOP* laboratory), with two implementations: `InMemoryStorageManager` (dictionaries) and
   `CsvStorageManager` (CSV files). The `DataCollector` receives a `StorageManager` and only uses its methods.

## Decision
Option 3. `StorageManager` speaks the language of the domain (`store_measurement`, `get_measurements`,
`store_device_description`, ...) with the DTOs of `model`; no class outside the package `storage` knows that the data
are in CSV files. `DataCollectorProcess` is the only place that chooses the implementation.

`CsvStorageManager`:
- adds a third file, `devices.csv`, so that the known thermostats and their protocol survive the restarts;
- writes every item to its file **first**, then keeps it in memory; if the file cannot be written, the item is
  discarded and logged, so the files and the memory never disagree;
- keeps the last 10 items of each thermostat in an `InMemoryStorageManager` (composition), filled at start-up by
  reading the files once: the API never scans a growing file (option 2 would);
- keeps the statistics only in memory: they are recomputed from the saved temperatures every 10 s.

With the last actuator change available after a restart, the `DataCollector` also ignores an actuator change equal to
the last one stored (same state and timestamp): a QoS 1 duplicate or the retained state received again.

## Consequences
+ The logic of the collector is independent of the storage: the same `DataCollector` runs with
  `InMemoryStorageManager` (e.g., to try it without files) or `CsvStorageManager`; a database would be a third
  implementation, with no change to the collector.
+ After a restart the API returns the known thermostats and their last values at once (QR-02).
+ Duplicate actuator changes are no longer stored.
- One more file (`devices.csv`) and a start-up that reads all the files once: it grows with the files (a few seconds
  only after weeks of data).
- After a restart the statistics are missing for up to 10 s, until the next computation.
- The temperatures of a thermostat that is not in `devices.csv` (files written before this decision) are loaded,
  but the thermostat is listed only after its next message.
