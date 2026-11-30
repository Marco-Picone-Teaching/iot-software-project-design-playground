""" The Data Collector & Manager: registers the thermostats, receives, saves and summarizes their data """

import time

from smart_thermostat.collector.statistics_calculator import StatisticsCalculator
from smart_thermostat.model.actuator_change import ActuatorChange
from smart_thermostat.model.device_description import DeviceDescription
from smart_thermostat.model.storage_info import StorageInfo
from smart_thermostat.model.temperature_measurement import TemperatureMeasurement
from smart_thermostat.model.temperature_statistics import TemperatureStatistics
from smart_thermostat.storage.storage_manager import StorageManager


class DataCollector:
    """
    The logic of the collector. It does not know how the data are kept: it receives a StorageManager (ADR-0009).

    - register_device / remove_device: called by the HTTP API (FR-16, FR-17); the registered thermostats are the only
      ones whose data are accepted and shown;
    - add_measurement / add_actuator_change: called by the MQTT listener and by the CoAP observers; data of a
      thermostat that is not registered, or that arrive through another protocol, raise ValueError and are discarded
      by the caller (FR-07); an actuator change equal to the last one stored is a duplicate and is ignored (FR-06);
    - update_statistics: called every 10 s; for every registered thermostat with at least one sample, computes mean
      and standard deviation of its last `history_size` samples (FR-08);
    - the read methods are used by the HTTP API (FR-09 ... FR-13).
    The storage is thread-safe, so the collector needs no lock of its own.
    """

    def __init__(self, storage: StorageManager, history_size: int = 10) -> None:
        self.storage: StorageManager = storage
        self.history_size: int = history_size
        self.calculator: StatisticsCalculator = StatisticsCalculator()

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

    def add_actuator_change(self, change: ActuatorChange, protocol: str) -> None:
        self._check_registered(change.device_id, protocol)
        last: list[ActuatorChange] = self.storage.get_actuator_changes(change.device_id, 1)
        if last and last[0] == change:
            return    # same state and same time: a QoS 1 duplicate, or the retained state received again (ADR-0002)
        self.storage.store_actuator_change(change)

    def update_statistics(self, now: float | None = None) -> list[TemperatureStatistics]:
        """ Compute the statistics of every registered thermostat that has samples; return the new statistics """
        timestamp: float = now if now is not None else time.time()
        updated: list[TemperatureStatistics] = []
        for device in self.storage.get_all_device_descriptions():
            samples: list[TemperatureMeasurement] = self.storage.get_measurements(device.device_id, self.history_size)
            result: TemperatureStatistics | None = self.calculator.compute(device.device_id, samples, timestamp)
            if result is not None:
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

    def actuator_history(self, device_id: str) -> list[ActuatorChange]:
        """ The last actuator changes, oldest first (empty if the thermostat is not registered) """
        if not self.is_registered(device_id):
            return []
        return self.storage.get_actuator_changes(device_id, self.history_size)

    def latest_statistics(self, device_id: str) -> TemperatureStatistics | None:
        if not self.is_registered(device_id):
            return None
        return self.storage.get_latest_statistics(device_id)

    def storage_info(self) -> dict[str, StorageInfo]:
        """ Name, size and number of records of each file of the storage """
        return self.storage.get_storage_info()

    # ------------------------------------------------------------------------------------------ private

    def _check_registered(self, device_id: str, protocol: str) -> None:
        device: DeviceDescription | None = self.storage.get_device_description(device_id)
        if device is None:
            raise ValueError(f"thermostat {device_id} is not registered")
        if device.protocol != protocol:
            raise ValueError(f"thermostat {device_id} is registered as {device.protocol}, not {protocol}")
