""" Publisher of the CoAP thermostat: updates the observable resources """

from smart_thermostat.coap.actuator_resource import ActuatorResource
from smart_thermostat.coap.temperature_resource import TemperatureResource
from smart_thermostat.model.actuator_status import ActuatorStatus
from smart_thermostat.model.temperature_measurement import TemperatureMeasurement
from smart_thermostat.thermostat.thermostat_publisher import ThermostatPublisher


class CoapThermostatPublisher(ThermostatPublisher):
    """
    In CoAP the thermostat is a server: "publishing" means updating the resources, which notify their observers.
    It must be called in the asyncio event loop of the server.
    """

    def __init__(self, temperature_resource: TemperatureResource, actuator_resource: ActuatorResource) -> None:
        self.temperature_resource: TemperatureResource = temperature_resource
        self.actuator_resource: ActuatorResource = actuator_resource

    def publish_telemetry(self, measurement: TemperatureMeasurement) -> None:
        self.temperature_resource.update(measurement)

    def publish_actuator_status(self, status: ActuatorStatus) -> None:
        self.actuator_resource.update(status)
