""" Command tool of the MQTT thermostat: sends commands (C-03) and shows the actuator statuses (C-02) """

import threading
import time
from typing import Any, Callable

import paho.mqtt.client as mqtt

from smart_thermostat.codec.json_message_codec import JsonMessageCodec
from smart_thermostat.model.actuator_status import ActuatorStatus
from smart_thermostat.model.actuator_state import ActuatorState
from smart_thermostat.mqtt.mqtt_topics import MqttTopics


class MqttCommandTool:
    """
    Publishes commands for one thermostat and calls `on_status` for every actuator status it publishes.

    A command has no answer: the client knows that it was executed only when the thermostat publishes the requested
    state on C-02. confirm() waits for that state (FR-22, QR-01).
    """

    COMMAND_QOS: int = 1

    def __init__(self, client: mqtt.Client, device_id: str, on_status: Callable[[ActuatorStatus], None],
                 topics: MqttTopics) -> None:
        self.client: mqtt.Client = client
        self.device_id: str = device_id
        self.on_status: Callable[[ActuatorStatus], None] = on_status
        self.topics: MqttTopics = topics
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
            status: ActuatorStatus = self.codec.decode_actuator_status(self.device_id, message.payload)
        except ValueError:
            return    # not a valid actuator status: nothing to show
        with self._changed:
            self.state = status.state
            self._changed.notify_all()
        self.on_status(status)
