# ADR-0007 - Configuration in One Python Class

- Status: Superseded by [ADR-0008](ADR-0008-configuration-read-from-a-json-file.md)
- Date: 2026-11-30
- Related: ASM-02, C-01 ... C-06

## Context
All the processes need the same addresses, identifiers and periods: the broker, the topic prefix, the two device ids,
the address of the CoAP thermostat, the sample and statistics periods, the HTTP port, the CSV files. If each process
wrote its own values, the two sides of a contract could disagree (e.g., a different topic prefix).

## Alternatives
1. Values written where they are used, in each process.
2. One class, `SystemConfig`, with all the values as class constants, imported by every process.
3. A configuration file read at start-up.

## Decision
Option 2. One place for all the values, checked by the type checker, with no file to read and no format to validate:
enough for a first version that runs on one laptop. Option 1 would spread the values; option 3 was postponed.

## Consequences
+ Every process uses the same values; a value is changed in one place.
- Changing an address or a port means changing the code: not acceptable once the prototype moves to other computers
  ([Expectations](../00-project-specification.md#5-expectations),
  [OQ-09](../00-project-specification.md#8-open-questions)). This led to
  [ADR-0008](ADR-0008-configuration-read-from-a-json-file.md).
