""" The Data Collector & Manager: registers the thermostats, receives, saves and summarizes their data """

import statistics
import time

from smart_thermostat.model.actuator_status import ActuatorStatus
from smart_thermostat.model.device_description import DeviceDescription
from smart_thermostat.model.temperature_measurement import TemperatureMeasurement
from smart_thermostat.model.temperature_statistics import TemperatureStatistics
from smart_thermostat.storage.storage_manager import StorageManager


class DataCollector:
    """
    The logic of the collector. It does not know how the data are kept: it receives a StorageManager (ADR-0004).

    - register_device / remove_device: called by the HTTP API (FR-07, FR-09); the registered thermostats are the only
      ones whose data are accepted and shown;
    - add_measurement / add_actuator_status: called by the MQTT listener and by the CoAP observers; data of a
      thermostat that is not registered, or that arrive through another protocol, raise ValueError and are discarded
      by the caller (FR-13); an actuator status equal to the last one stored is a duplicate and is ignored (FR-12);
    - update_statistics: called every 10 s; for every registered thermostat with at least one sample, computes mean
      and standard deviation of its last `history_size` samples (FR-14);
    - the read methods are used by the HTTP API (FR-16, FR-17, FR-18, FR-15).
    The storage is thread-safe, so the collector needs no lock of its own.
    """

    def __init__(self, storage: StorageManager, history_size: int) -> None:
        self.storage: StorageManager = storage
        self.history_size: int = history_size

    # -------------------------------------------------------------------------------------- registration

    def register_device(self, device: DeviceDescription) -> bool:
        """ False if a thermostat with the same id is already registered; OSError if it cannot be saved """
        return self.storage.store_device_description(device)

    def remove_device(self, device_id: str) -> bool:
        """ False if the thermostat is not registered; OSError if the change cannot be saved """
        return self.storage.remove_device_description(device_id)

    # ------------------------------------------------------------------------------------------- inputs

    def add_measurement(self, measurement: TemperatureMeasurement, protocol: str) -> None:
        self._check_registered(measurement.device_id, protocol)
        self.storage.store_measurement(measurement)

    def add_actuator_status(self, status: ActuatorStatus, protocol: str) -> None:
        self._check_registered(status.device_id, protocol)
        last: list[ActuatorStatus] = self.storage.get_actuator_statuses(status.device_id, 1)
        if last and last[0] == status:
            return    # same state and same time: a QoS 1 duplicate, or the retained state received again (ADR-0003)
        self.storage.store_actuator_status(status)

    def update_statistics(self, now: float | None = None) -> list[TemperatureStatistics]:
        """ Compute the statistics of every registered thermostat that has samples; return the new statistics """
        timestamp: float = now if now is not None else time.time()
        updated: list[TemperatureStatistics] = []
        for device in self.storage.get_all_device_descriptions():
            samples: list[TemperatureMeasurement] = self.storage.get_measurements(device.device_id, self.history_size)
            if not samples:
                continue    # no temperature yet: the previous statistics, if any, stay
            values: list[float] = [sample.temperature for sample in samples]
            # population standard deviation (ADR-0006): 0.0 with a single temperature
            result: TemperatureStatistics = TemperatureStatistics(
                device.device_id, round(statistics.fmean(values), 3), round(statistics.pstdev(values), 3),
                len(values), timestamp)
            self.storage.store_statistics(result)
            updated.append(result)
        return updated

    # -------------------------------------------------------------------------------------------- reads

    def devices(self) -> list[DeviceDescription]:
        """ Every registered thermostat, sorted by id """
        return self.storage.get_all_device_descriptions()

    def device(self, device_id: str) -> DeviceDescription | None:
        return self.storage.get_device_description(device_id)

    def is_registered(self, device_id: str) -> bool:
        return self.storage.get_device_description(device_id) is not None

    def temperature_history(self, device_id: str) -> list[TemperatureMeasurement]:
        """ The last measurements, oldest first (empty if the thermostat is not registered) """
        if not self.is_registered(device_id):
            return []
        return self.storage.get_measurements(device_id, self.history_size)

    def actuator_history(self, device_id: str) -> list[ActuatorStatus]:
        """ The last actuator statuses, oldest first (empty if the thermostat is not registered) """
        if not self.is_registered(device_id):
            return []
        return self.storage.get_actuator_statuses(device_id, self.history_size)

    def latest_statistics(self, device_id: str) -> TemperatureStatistics | None:
        if not self.is_registered(device_id):
            return None
        return self.storage.get_latest_statistics(device_id)

    # ------------------------------------------------------------------------------------------ private

    def _check_registered(self, device_id: str, protocol: str) -> None:
        device: DeviceDescription | None = self.storage.get_device_description(device_id)
        if device is None:
            raise ValueError(f"thermostat {device_id} is not registered")
        if device.protocol != protocol:
            raise ValueError(f"thermostat {device_id} is registered as {device.protocol}, not {protocol}")
