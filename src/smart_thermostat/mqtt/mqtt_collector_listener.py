""" The MQTT input of the Data Collector & Manager: telemetry and actuator statuses of every thermostat (C-01, C-02) """

import logging
from typing import Any

import paho.mqtt.client as mqtt

from smart_thermostat.codec.json_message_codec import JsonMessageCodec
from smart_thermostat.codec.senml_message_codec import SenmlMessageCodec
from smart_thermostat.collector.data_collector import DataCollector
from smart_thermostat.model.actuator_status import ActuatorStatus
from smart_thermostat.model.temperature_measurement import TemperatureMeasurement
from smart_thermostat.mqtt.mqtt_topics import MqttTopics

logger: logging.Logger = logging.getLogger(__name__)


class MqttCollectorListener:
    """
    Subscribes to <prefix>/+/telemetry and <prefix>/+/actuator and passes every valid message to the collector.
    Invalid messages (not SenML, wrong unit, device in the payload different from the topic, ...) are logged and
    discarded (FR-13).
    """

    PROTOCOL: str = "MQTT"
    QOS: int = 1

    def __init__(self, collector: DataCollector, topics: MqttTopics) -> None:
        self.collector: DataCollector = collector
        self.topics: MqttTopics = topics
        self.senml_codec: SenmlMessageCodec = SenmlMessageCodec()
        self.json_codec: JsonMessageCodec = JsonMessageCodec()

    def attach(self, client: mqtt.Client) -> None:
        client.on_connect = self.on_connect
        client.on_message = self.on_message

    def on_connect(self, client: mqtt.Client, userdata: Any, flags: Any, reason_code: Any, properties: Any) -> None:
        client.subscribe([(self.topics.telemetry(MqttTopics.ANY_DEVICE), self.QOS),
                          (self.topics.actuator(MqttTopics.ANY_DEVICE), self.QOS)])

    def on_message(self, client: mqtt.Client, userdata: Any, message: mqtt.MQTTMessage) -> None:
        parsed: tuple[str, str] | None = self.topics.parse(message.topic)
        if parsed is None:
            logger.warning("message on unexpected topic %s discarded", message.topic)
            return
        device_id, kind = parsed
        try:
            if kind == MqttTopics.TELEMETRY:
                for measurement in self.senml_codec.decode(message.payload):
                    self._check_device(measurement, device_id)
                    self.collector.add_measurement(measurement, self.PROTOCOL)
            elif kind == MqttTopics.ACTUATOR:
                status: ActuatorStatus = self.json_codec.decode_actuator_status(device_id, message.payload)
                self.collector.add_actuator_status(status, self.PROTOCOL)
        except ValueError as error:
            logger.warning("invalid message on %s discarded: %s", message.topic, error)

    def _check_device(self, measurement: TemperatureMeasurement, device_id: str) -> None:
        if measurement.device_id != device_id:
            raise ValueError(f"SenML device {measurement.device_id} does not match the topic device {device_id}")
