# ADR-0002 - MQTT Delivery Guarantees

- Status: Accepted
- Date: 2026-11-30
- Related: FR-02, FR-04, FR-14, C-01, C-02, C-03

## Context
`thermostat-001` publishes three kinds of messages with different meanings: a periodic measurement (every 2 s), a
state (the actuator) and a command. The collector and the actuation client can start or restart at any moment and
must know the current actuator state (FR-14: the client shows the current state when it starts).

## Alternatives
1. QoS 1 and no retained flag for everything.
2. QoS 0 for telemetry; QoS 1 and **retained** for the actuator changes; QoS 1, not retained, for the commands.
3. As option 2, but the client and the collector ask the thermostat for its state with a request/response exchange.

## Decision
Option 2.
- Telemetry, QoS 0, not retained: a lost sample is replaced by the next one 2 s later; a retained measurement would
  give an old value to a new subscriber.
- Actuator change, QoS 1, retained: it is a **state**. The broker keeps the last one and gives it at once to every new
  subscriber, so no request/response exchange is needed (option 3 adds a protocol on top of MQTT).
- Command, QoS 1, not retained: it must not be lost, but a retained command would be executed again by a thermostat
  that reconnects, maybe hours later.

## Consequences
+ A collector or a client started later knows the actuator state immediately.
+ Fewer messages for the telemetry (no acknowledgements).
- With QoS 1 a message can arrive twice: a repeated command changes nothing (FR-04), a repeated actuator change is
  saved twice in `actuator.csv`.
- At every restart the collector receives the retained actuator change again, and saves it again: an accepted
  duplicate in the CSV file.

  *Note (ADR-0009):* since the collector keeps its last actuator change across restarts, both kinds of duplicate are
  recognized (same state, same timestamp) and stored only once.
- No Last Will is used: a thermostat that stops leaves its last actuator state on the broker (OUT-08). An
  actuation client may therefore "confirm" a command from the retained state of a stopped thermostat (FR-15).
