""" Receiving the commands of a thermostat over MQTT (C-03) """

import logging
from typing import Any

import paho.mqtt.client as mqtt

from smart_thermostat.codec.json_message_codec import JsonMessageCodec
from smart_thermostat.model.actuator_state import ActuatorState
from smart_thermostat.mqtt.mqtt_topics import MqttTopics
from smart_thermostat.thermostat.thermostat import Thermostat

logger: logging.Logger = logging.getLogger(__name__)


class MqttCommandHandler:
    """
    Subscribes to <prefix>/<device_id>/command (QoS 1) at every connection and applies every valid command to the
    thermostat. Invalid commands are logged and discarded (FR-05).
    """

    COMMAND_QOS: int = 1

    def __init__(self, thermostat: Thermostat, topics: MqttTopics | None = None) -> None:
        self.thermostat: Thermostat = thermostat
        self.topics: MqttTopics = topics if topics is not None else MqttTopics()
        self.codec: JsonMessageCodec = JsonMessageCodec()

    def attach(self, client: mqtt.Client) -> None:
        """ Register the callbacks of this handler on a Paho client """
        client.on_connect = self.on_connect
        client.on_message = self.on_message

    def on_connect(self, client: mqtt.Client, userdata: Any, flags: Any, reason_code: Any, properties: Any) -> None:
        # subscribing in on_connect renews the subscription after every reconnection
        client.subscribe(self.topics.command(self.thermostat.device_id), qos=self.COMMAND_QOS)

    def on_message(self, client: mqtt.Client, userdata: Any, message: mqtt.MQTTMessage) -> None:
        try:
            command: ActuatorState = self.codec.decode_command(message.payload)
        except ValueError as error:
            logger.warning("invalid command on %s discarded: %s", message.topic, error)
            return
        if self.thermostat.apply_command(command):
            logger.info("%s: actuator set to %s", self.thermostat.device_id, command.value)
