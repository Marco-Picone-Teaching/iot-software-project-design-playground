""" Actuation client of the MQTT thermostat: sends commands (C-03) and shows the actuator changes (C-02) """

import threading
import time
from typing import Any, Callable

import paho.mqtt.client as mqtt

from smart_thermostat.codec.json_message_codec import JsonMessageCodec
from smart_thermostat.model.actuator_change import ActuatorChange
from smart_thermostat.model.actuator_state import ActuatorState
from smart_thermostat.mqtt.mqtt_topics import MqttTopics


class MqttActuationClient:
    """
    Publishes commands for one thermostat and calls `on_change` for every actuator change it publishes.

    A command has no answer: the client knows that it was executed only when the thermostat publishes the requested
    state on C-02. confirm() waits for that state (FR-15, QR-01).
    """

    COMMAND_QOS: int = 1

    def __init__(self, client: mqtt.Client, device_id: str, on_change: Callable[[ActuatorChange], None],
                 topics: MqttTopics | None = None) -> None:
        self.client: mqtt.Client = client
        self.device_id: str = device_id
        self.on_change: Callable[[ActuatorChange], None] = on_change
        self.topics: MqttTopics = topics if topics is not None else MqttTopics()
        self.codec: JsonMessageCodec = JsonMessageCodec()
        self.state: ActuatorState | None = None    # the last state published by the thermostat, None if unknown
        self._sent_at: float = 0.0
        self._changed: threading.Condition = threading.Condition()
        client.on_connect = self.on_connect
        client.on_message = self.on_message

    def send_command(self, state: ActuatorState) -> None:
        self._sent_at = time.monotonic()
        self.client.publish(self.topics.command(self.device_id), self.codec.encode_command(state),
                            qos=self.COMMAND_QOS)

    def confirm(self, state: ActuatorState, timeout_s: float) -> float | None:
        """
        Waits until the thermostat is in `state`, at most `timeout_s` seconds. Returns the seconds elapsed since the
        last send_command(), or None if the state was not confirmed in time.
        """
        with self._changed:
            if not self._changed.wait_for(lambda: self.state == state, timeout=timeout_s):
                return None
        return time.monotonic() - self._sent_at

    def on_connect(self, client: mqtt.Client, userdata: Any, flags: Any, reason_code: Any, properties: Any) -> None:
        client.subscribe(self.topics.actuator(self.device_id), qos=1)

    def on_message(self, client: mqtt.Client, userdata: Any, message: mqtt.MQTTMessage) -> None:
        try:
            change: ActuatorChange = self.codec.decode_actuator_change(self.device_id, message.payload)
        except ValueError:
            return    # not a valid actuator change: nothing to show
        with self._changed:
            self.state = change.state
            self._changed.notify_all()
        self.on_change(change)
