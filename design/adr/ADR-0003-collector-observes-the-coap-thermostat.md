# ADR-0003 - The Collector Observes the CoAP Thermostat

- Status: Accepted
- Date: 2026-11-30
- Related: FR-02, FR-06, FR-18, QR-03, C-04, C-05, ADR-0001, ADR-0008, ADR-0010

## Context
`thermostat-002` is a CoAP server: it does not send anything by itself. The collector must still receive every
temperature (every 2 s) and every actuator change, as it does over MQTT.

## Alternatives
1. **Polling**: the collector sends `GET /temperature` and `GET /actuator` every 2 s.
2. **Observe** (RFC 7641): the collector registers once as an observer of `/temperature` and `/actuator`; the server
   sends a notification at every change.
3. The CoAP thermostat sends its data to a CoAP resource of the collector (the collector becomes a server too).

## Decision
Option 2. Observe gives every measurement and every actuator change exactly when it happens, with one request instead
of a request every 2 s, and it is the standard CoAP mechanism for this case. Polling would miss actuator changes that
happen between two requests, or would need a faster polling; option 3 would make the thermostat depend on the
collector, unlike the MQTT thermostat.

The address of `thermostat-002` is **configured** (`thermostats.coap_host` and `coap_port` in `config.json`): there
is only one CoAP thermostat (ASM-02) and discovery is out of scope (OUT-06). When the thermostat is not reachable, or
an observation ends, the collector tries again after 5 s (`periods.coap_retry_s`), so the start order does not matter
(QR-03).

## Consequences
+ Same data and same timing as the MQTT thermostat.
+ The CoAP actuation client uses the same mechanism to show the actuator changes (FR-14).
- The collector needs a CoAP client running its own asyncio event loop, in a background thread.
- A new CoAP thermostat requires a configuration change (one observer per thermostat).
- A restarted thermostat does not know its old observers and does not tell them. The collector detects it from the
  silence of `/temperature` (6 s, `periods.coap_silence_s`, three sample periods) and observes again: up to about 11 s
  of temperatures are lost (see
  [The Observation of a Registered CoAP Thermostat](../02-design.md#72-the-observation-of-a-registered-coap-thermostat)
  in the design).

*Note (ADR-0010, ADR-0011):* the decision to observe is unchanged, but the address is no longer configured and there
is no longer a single CoAP thermostat: each CoAP thermostat is registered with its address through the HTTP API, and
`CoapObservationManager` keeps one observation for each registered CoAP thermostat
([ADR-0010](ADR-0010-thermostat-registry-and-coap-observations.md)).
