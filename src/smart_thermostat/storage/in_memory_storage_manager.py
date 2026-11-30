""" A StorageManager that keeps the data in memory """

import threading
from collections import deque

from smart_thermostat.model.actuator_change import ActuatorChange
from smart_thermostat.model.device_description import DeviceDescription
from smart_thermostat.model.storage_info import StorageInfo
from smart_thermostat.model.temperature_measurement import TemperatureMeasurement
from smart_thermostat.model.temperature_statistics import TemperatureStatistics
from smart_thermostat.storage.storage_manager import StorageManager


class InMemoryStorageManager(StorageManager):
    """
    Dictionaries indexed by device id. For each device it keeps only the last `capacity` temperatures and actuator
    changes (the oldest are dropped) and the latest statistics. Everything is lost when the process stops.
    """

    def __init__(self, capacity: int = 10) -> None:
        self.capacity: int = capacity
        self._devices: dict[str, DeviceDescription] = {}
        self._measurements: dict[str, deque[TemperatureMeasurement]] = {}
        self._actuator_changes: dict[str, deque[ActuatorChange]] = {}
        self._statistics: dict[str, TemperatureStatistics] = {}
        self._lock: threading.Lock = threading.Lock()

    def store_device_description(self, description: DeviceDescription) -> bool:
        with self._lock:
            if description.device_id in self._devices:
                return False
            self._devices[description.device_id] = description
            return True

    def remove_device_description(self, device_id: str) -> bool:
        with self._lock:
            return self._devices.pop(device_id, None) is not None

    def get_device_description(self, device_id: str) -> DeviceDescription | None:
        with self._lock:
            return self._devices.get(device_id)

    def get_all_device_descriptions(self) -> list[DeviceDescription]:
        with self._lock:
            return [self._devices[device_id] for device_id in sorted(self._devices)]

    def store_measurement(self, measurement: TemperatureMeasurement) -> None:
        with self._lock:
            self._measurements.setdefault(measurement.device_id, deque(maxlen=self.capacity)).append(measurement)

    def get_measurements(self, device_id: str, count: int) -> list[TemperatureMeasurement]:
        with self._lock:
            return list(self._measurements.get(device_id, []))[-count:] if count > 0 else []

    def store_actuator_change(self, change: ActuatorChange) -> None:
        with self._lock:
            self._actuator_changes.setdefault(change.device_id, deque(maxlen=self.capacity)).append(change)

    def get_actuator_changes(self, device_id: str, count: int) -> list[ActuatorChange]:
        with self._lock:
            return list(self._actuator_changes.get(device_id, []))[-count:] if count > 0 else []

    def store_statistics(self, statistics: TemperatureStatistics) -> None:
        with self._lock:
            self._statistics[statistics.device_id] = statistics

    def get_latest_statistics(self, device_id: str) -> TemperatureStatistics | None:
        with self._lock:
            return self._statistics.get(device_id)

    def get_storage_info(self) -> dict[str, StorageInfo]:
        """ Nothing is kept in files """
        return {}
