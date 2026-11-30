""" Publishing the telemetry and the actuator changes of a thermostat over MQTT (C-01, C-02) """

import paho.mqtt.client as mqtt

from smart_thermostat.codec.json_message_codec import JsonMessageCodec
from smart_thermostat.codec.senml_temperature_codec import SenmlTemperatureCodec
from smart_thermostat.model.actuator_change import ActuatorChange
from smart_thermostat.model.temperature_measurement import TemperatureMeasurement
from smart_thermostat.mqtt.mqtt_topics import MqttTopics
from smart_thermostat.thermostat.thermostat_publisher import ThermostatPublisher


class MqttThermostatPublisher(ThermostatPublisher):
    """
    Telemetry: SenML+JSON, QoS 0, not retained (a lost sample is replaced by the next one, 2 s later).
    Actuator change: JSON, QoS 1, retained (it is a state: who subscribes later receives the current one).
    """

    TELEMETRY_QOS: int = 0
    ACTUATOR_QOS: int = 1

    def __init__(self, client: mqtt.Client, topics: MqttTopics | None = None) -> None:
        self.client: mqtt.Client = client
        self.topics: MqttTopics = topics if topics is not None else MqttTopics()
        self.senml_codec: SenmlTemperatureCodec = SenmlTemperatureCodec()
        self.json_codec: JsonMessageCodec = JsonMessageCodec()

    def publish_telemetry(self, measurement: TemperatureMeasurement) -> None:
        self.client.publish(self.topics.telemetry(measurement.device_id), self.senml_codec.encode([measurement]),
                            qos=self.TELEMETRY_QOS, retain=False)

    def publish_actuator_change(self, change: ActuatorChange) -> None:
        self.client.publish(self.topics.actuator(change.device_id), self.json_codec.encode_actuator_change(change),
                            qos=self.ACTUATOR_QOS, retain=True)
