""" The thermostat: actuator state, temperature samples and commands (the same logic for MQTT and CoAP) """

import threading
import time

from smart_thermostat.model.actuator_status import ActuatorStatus
from smart_thermostat.model.actuator_state import ActuatorState
from smart_thermostat.model.temperature_measurement import TemperatureMeasurement
from smart_thermostat.thermostat.temperature_model import TemperatureModel
from smart_thermostat.thermostat.thermostat_publisher import ThermostatPublisher


class Thermostat:
    """
    - measure(): one temperature sample, computed by the model from the current actuator state and published (FR-02);
    - apply_command(): changes the actuator state; a real change is published, a repeated command is not (FR-04);
    - announce_state(): publishes the current state (at start-up, so that the others know it).
    Measurements and commands may arrive from different threads: a lock keeps the state consistent.
    """

    def __init__(self, device_id: str, model: TemperatureModel, publisher: ThermostatPublisher) -> None:
        self.device_id: str = device_id
        self.model: TemperatureModel = model
        self.publisher: ThermostatPublisher = publisher
        self._state: ActuatorState = ActuatorState.OFF    # FR-01
        self._state_since: float = time.time()
        self._lock: threading.Lock = threading.Lock()

    @property
    def state(self) -> ActuatorState:
        with self._lock:
            return self._state

    def measure(self) -> TemperatureMeasurement:
        with self._lock:
            temperature: float = self.model.next_temperature(self._state)
        measurement: TemperatureMeasurement = TemperatureMeasurement(self.device_id, temperature, time.time())
        self.publisher.publish_telemetry(measurement)
        return measurement

    def apply_command(self, command: ActuatorState) -> bool:
        """ Set the actuator state. Returns True (and publishes the status) only if the state really changed """
        with self._lock:
            if command == self._state:
                return False
            self._state = command
            self._state_since = time.time()
            status: ActuatorStatus = ActuatorStatus(self.device_id, self._state, self._state_since)
        self.publisher.publish_actuator_status(status)
        return True

    def announce_state(self) -> ActuatorStatus:
        """ Publish the current state with the time it was entered """
        with self._lock:
            status: ActuatorStatus = ActuatorStatus(self.device_id, self._state, self._state_since)
        self.publisher.publish_actuator_status(status)
        return status
