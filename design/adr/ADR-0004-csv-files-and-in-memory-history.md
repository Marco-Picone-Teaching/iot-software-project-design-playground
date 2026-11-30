# ADR-0004 - Two Append-Only CSV Files and an In-Memory History

- Status: Superseded by [ADR-0009](ADR-0009-storage-manager-with-a-csv-implementation.md)
- Date: 2026-11-30
- Related: FR-06, FR-09, FR-10, FR-12, QR-02, C-08 ... C-13, CON-06

## Context
The collector must save all the temperatures and the actuator changes (FR-06), answer quickly with the last 10
values of each thermostat (FR-09, FR-10) and report the size and the number of records of the storage (FR-12). The
data are few (one row every 2 s per thermostat) and must be readable without special tools.

## Alternatives
1. A database (e.g., SQLite) with two tables.
2. One CSV file with both kinds of data.
3. Two CSV files (`telemetry.csv`, `actuator.csv`), only appended to, plus an in-memory history of the last 10
   values of each thermostat for the API.

## Decision
Option 3. Two files with fixed columns are simple to write, to read with a spreadsheet and to count; appending never
rewrites old data, so a crash loses at most the row being written. The API reads the last values from memory, not from
the files: reading a growing file at every request would become slow. A database (option 1) is excluded (CON-06,
OUT-05); one file (option 2) would mix rows with different columns.

## Consequences
+ The files survive the restarts of the collector, and the record count continues from the existing rows (QR-02):
  `CsvStore` counts the rows once at start-up and then keeps the count in memory.
+ The API answers in constant time.
- After a restart the in-memory history is empty: the API shows only the values received after the restart (the
  files still contain everything).
- No query on the old data through the API (OUT-05).
