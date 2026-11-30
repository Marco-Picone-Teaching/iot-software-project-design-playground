# ADR-0005 - Statistics Computed by the Collector

- Status: Accepted
- Date: 2026-11-30
- Related: FR-08, FR-11, C-12, ADR-0009

## Context
The system must offer, for each thermostat, the mean and the standard deviation of its recent temperatures (FR-08,
FR-11). The computation could be done by the thermostats, which have the data first, or by the collector.

## Alternatives
1. Each thermostat computes its statistics and publishes them as another message.
2. The collector computes the statistics of every thermostat, every 10 s, over the last 10 samples it received.
3. The collector computes the statistics at every HTTP request.

## Decision
Option 2. The thermostats stay simple and identical (they only measure and execute commands); the statistics are
computed in one place, in the same way for every thermostat and every protocol. A fixed period (10 s) gives values
that change at a known rhythm and does not depend on how many requests arrive (option 3).

Rules: the last 10 samples (fewer if fewer are available, none if there are no samples: in that case the previous
statistics stay); mean with `statistics.fmean`, standard deviation with `statistics.pstdev`, i.e. computed over
exactly the samples taken (0.0 with one sample).

## Consequences
+ No new message type for the thermostats; adding a thermostat adds its statistics automatically.
+ The answer of the API reports how many samples were used and when.
- The statistics can be up to 10 s old.
- If a thermostat stops, its statistics keep being recomputed on its last 10 samples (they do not change).
