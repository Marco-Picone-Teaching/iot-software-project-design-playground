""" Where a thermostat sends its telemetry and its actuator changes """

from smart_thermostat.model.actuator_change import ActuatorChange
from smart_thermostat.model.temperature_measurement import TemperatureMeasurement


class ThermostatPublisher:
    """
    The thermostat does not know the protocol: it calls a publisher. MqttThermostatPublisher publishes on the broker,
    CoapThermostatPublisher updates the observable CoAP resources.
    """

    def publish_telemetry(self, measurement: TemperatureMeasurement) -> None:
        raise NotImplementedError

    def publish_actuator_change(self, change: ActuatorChange) -> None:
        raise NotImplementedError
