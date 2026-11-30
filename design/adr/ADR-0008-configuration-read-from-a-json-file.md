# ADR-0008 - Configuration Read from a JSON File

- Status: Accepted
- Date: 2026-11-30
- Supersedes: [ADR-0007](ADR-0007-configuration-in-one-python-class.md)
- Related: QR-04, [OQ-09](../00-project-specification.md#8-open-questions), ASM-02, ASM-03

## Context
The prototype will move to other computers, where the addresses, the ports and possibly the identifiers change
([Expectations](../00-project-specification.md#5-expectations),
[OQ-09](../00-project-specification.md#8-open-questions)). With the configuration in the code (ADR-0007) every move
requires a change of the code. QR-04 asks that these values are changed without touching the code, and that a wrong
configuration is detected at start-up.

## Alternatives
1. Keep `SystemConfig` as class constants (ADR-0007), and edit the code when the values change.
2. Environment variables, one per value.
3. Command-line arguments for each process.
4. One JSON file, `config.json`, read at start-up by every process; its path can be given as first argument.

## Decision
Option 4. One file describes the whole system and can be read, copied and compared; JSON is already used by the
contracts and needs no extra library. `SystemConfig` keeps its role: `SystemConfig.load(path)` reads and validates
the file and returns an object with one attribute per key; the processes receive it and pass the values to the other
classes. A missing file, a missing key or a value of the wrong type stops the process with the reason. The file and
its keys are described in the [data model](../02-design.md#32-files-read-and-written-by-the-system).

Environment variables (option 2) are hard to see all together and are all strings; command-line arguments (option 3)
would be long and repeated in five commands.

## Consequences
+ Moving the system to another computer means editing `config.json` only (QR-04).
+ A configuration error is found at start-up, not at the first message.
- The processes must be started from the folder that contains `config.json` (or receive its path).
- A change of the file applies only when the processes are restarted.
- All the processes of a system must use the same values: different copies of the file can disagree.

*Note (ADR-0011):* the identity of the thermostats (`thermostats.*`) is no longer in `config.json`, which keeps only
the values shared by the whole system; the path of the file is given with `--config`
([ADR-0011](ADR-0011-thermostat-identity-on-the-command-line.md)).
