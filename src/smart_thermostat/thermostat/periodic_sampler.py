""" Samples a thermostat periodically in a background thread (MQTT thermostat) """

import logging
import threading

from smart_thermostat.model.temperature_measurement import TemperatureMeasurement
from smart_thermostat.thermostat.thermostat import Thermostat

logger: logging.Logger = logging.getLogger(__name__)


class PeriodicSampler:
    """ Calls thermostat.measure() every `period_s` seconds in a background thread, until stop() is called """

    def __init__(self, thermostat: Thermostat, period_s: float) -> None:
        if period_s <= 0:
            raise ValueError("period_s must be greater than 0")
        self.thermostat: Thermostat = thermostat
        self.period_s: float = period_s
        self._stop_event: threading.Event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread is not None:
            raise RuntimeError("sampler already started")
        self._thread = threading.Thread(target=self._run, name=f"{self.thermostat.device_id}-sampler", daemon=True)
        self._thread.start()

    def stop(self, timeout_s: float = 2.0) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=timeout_s)

    def _run(self) -> None:
        while not self._stop_event.is_set():
            measurement: TemperatureMeasurement = self.thermostat.measure()
            logger.info("%s: %.2f C (%s)", measurement.device_id, measurement.temperature, self.thermostat.state.value)
            self._stop_event.wait(self.period_s)    # returns at once when stop() is called
