# 02 - Code Changes

[← 01 - Changes](01-changes.md) · [↑ Smart Thermostat](../../README.md)

The changes to the code of version 1 that realize [ADR-0010](01-changes.md#42-adr-0010---the-mqtt-input-of-the-collector-follows-the-registrations)
and [SWD.5.5](01-changes.md#74-swd55---following-the-registrations). Like the changes of [CHG](01-changes.md), they
are **not applied** to the code in [`src/smart_thermostat`](../../src/smart_thermostat): they were written and tested
on a copy of the project, with the test of [CODE.3](#3-test).

## 1. Summary

| # | File | Change |
|---|---|---|
| 1 | `mqtt/mqtt_collector_listener.py` | Subscribes to the actuator of each registered MQTT thermostat; new method `synchronize()` |
| 2 | `process/data_collector_process.py` | A thread that calls `synchronize()` every `registry_sync_s` |
| 3 | `config/system_config.py` | The attribute `coap_sync_s` becomes `registry_sync_s` |
| 4 | `config.json` | The key `periods.coap_sync_s` becomes `periods.registry_sync_s` |

No class is added or removed, and no other file changes.

## 2. Changes

### 2.1 MqttCollectorListener

`src/smart_thermostat/mqtt/mqtt_collector_listener.py`. Two imports are added:

```python
import threading
from smart_thermostat.model.device_description import DeviceDescription
```

The constructor keeps the client and the subscribed thermostats:

```python
        self.client: mqtt.Client | None = None
        self.subscribed: set[str] = set()    # the registered MQTT thermostats whose actuator topic is subscribed
        self._lock: threading.Lock = threading.Lock()
```

`attach` remembers the client:

```python
    def attach(self, client: mqtt.Client) -> None:
        self.client = client
        client.on_connect = self.on_connect
        client.on_message = self.on_message
```

`on_connect` no longer subscribes to the actuator of all the thermostats:

```python
    # version 1
    def on_connect(self, client: mqtt.Client, userdata: Any, flags: Any, reason_code: Any, properties: Any) -> None:
        client.subscribe([(self.topics.telemetry(MqttTopics.ANY_DEVICE), self.QOS),
                          (self.topics.actuator(MqttTopics.ANY_DEVICE), self.QOS)])

    # version 2
    def on_connect(self, client: mqtt.Client, userdata: Any, flags: Any, reason_code: Any, properties: Any) -> None:
        """ At every connection: the temperatures of all the thermostats, the actuator of each registered one """
        with self._lock:
            device_ids: list[str] = sorted(self.subscribed)
        client.subscribe([(self.topics.telemetry(MqttTopics.ANY_DEVICE), self.QOS)]
                         + [(self.topics.actuator(device_id), self.QOS) for device_id in device_ids])
```

A new method compares the subscriptions with the registrations:

```python
    def synchronize(self) -> None:
        """
        Subscribe to the actuator of each newly registered MQTT thermostat, and unsubscribe from the removed ones. The
        broker answers a new subscription with the retained status: the current state of a thermostat that was
        already running before its registration (ADR-0010).
        """
        wanted: set[str] = {device.device_id for device in self.collector.devices()
                            if device.protocol == DeviceDescription.MQTT}
        with self._lock:
            added: set[str] = wanted - self.subscribed
            removed: set[str] = self.subscribed - wanted
            self.subscribed = wanted
        if self.client is None:
            return
        for device_id in sorted(removed):
            self.client.unsubscribe(self.topics.actuator(device_id))
        for device_id in sorted(added):
            self.client.subscribe(self.topics.actuator(device_id), self.QOS)
            logger.info("actuator of %s subscribed", device_id)
```

`subscribed` is updated also when the client is not connected: the next `on_connect` subscribes to all of them.
`on_message` does not change: a status still goes to `DataCollector`, which ignores the one equal to the last saved.

### 2.2 DataCollectorProcess

`src/smart_thermostat/process/data_collector_process.py`. The listener is kept in a variable, so that the new
thread can use it:

```python
        # version 1
        MqttCollectorListener(collector, MqttTopics(config.topic_prefix)).attach(client)

        # version 2
        listener: MqttCollectorListener = MqttCollectorListener(collector, MqttTopics(config.topic_prefix))
        listener.attach(client)
```

The CoAP observations use the renamed setting:

```python
        observations: CoapObservationManager = CoapObservationManager(
            collector, config.coap_retry_s, config.coap_silence_s, config.registry_sync_s)
```

After the thread of the statistics, a second thread follows the registrations, with the same `stop` event:

```python
        # MQTT input: the actuator subscriptions follow the registrations (ADR-0010)
        threading.Thread(target=self.follow_registrations, args=(listener, stop), name="mqtt-registrations",
                         daemon=True).start()
```

```python
    def follow_registrations(self, listener: MqttCollectorListener, stop: threading.Event) -> None:
        """ At once, then every registry_sync_s seconds, until stop is set """
        while True:
            listener.synchronize()
            if stop.wait(self.config.registry_sync_s):
                return
```

Unlike the statistics, the first comparison is done at once: after a restart the registered thermostats are
subscribed without waiting.

### 2.3 SystemConfig

`src/smart_thermostat/config/system_config.py`: `coap_sync_s` becomes `registry_sync_s` in the parameters of the
constructor, in the attribute and in `load`:

```python
        self.registry_sync_s: float = registry_sync_s            # the inputs follow the registrations (FR-10, FR-11)
```

```python
            registry_sync_s=cls._value(periods, "periods.registry_sync_s", float),
```

### 2.4 config.json

```json
    "registry_sync_s": 1.0,
```

in place of `"coap_sync_s": 1.0`. A `config.json` that still has the old key stops the collector with
`configuration error`, as every missing key does ([SWD.2.3](../v1/07-software-design.md#23-configuration)).

## 3. Test

The scenario of [PRB.2](00-problem.md#2-how-to-reproduce), extended to a restart of the collector and to a removal
followed by a new registration, run on version 1 and on version 2 with the same broker:

1. start `thermostat-001`, then the collector, then register the thermostat;
2. after 2 s, `GET /api/devices/thermostat-001/actuator/current`;
3. restart the collector, then `GET .../actuator/history`;
4. remove the thermostat, register it again, then `GET .../actuator/history` and count the rows of `actuator.csv`.

| Step | Version 1 | Version 2 |
|---|---|---|
| 2. Current state after the registration | `404 no actuator state available yet` | `200 {"state": "OFF", ...}` |
| 3. History after a restart of the collector | `[OFF]`: the new subscription gives the retained status | `[OFF]`, not repeated |
| 4. History after a new registration | `[OFF]` | `[OFF]`, not repeated |
| 4. Rows of `actuator.csv` | 1 | 1 |

Step 3 also shows why the problem was hard to see: in version 1 a restart of the collector makes the state appear.
The type check (`uv run mypy src`) gives no error with the changes.

---

[← 01 - Changes](01-changes.md) · [↑ Smart Thermostat](../../README.md)
