""" How the Data Collector & Manager stores and retrieves its data, without knowing where they are kept """

from smart_thermostat.model.actuator_status import ActuatorStatus
from smart_thermostat.model.device_description import DeviceDescription
from smart_thermostat.model.temperature_measurement import TemperatureMeasurement
from smart_thermostat.model.temperature_statistics import TemperatureStatistics


class StorageManager:
    """
    The storage of the Data Collector & Manager (ADR-0004). It centralizes the methods to store and retrieve the data
    and hides how and where they are kept: the collector works with the data classes of `model` and never sees a file.

    Two implementations:
    - InMemoryStorageManager: dictionaries in memory, lost when the process stops;
    - CsvStorageManager: CSV files that survive the restarts (FR-12, QR-02).

    Implementations are called by several threads at once (MQTT, CoAP, scheduler, HTTP): they must be thread-safe,
    and the read methods return copies.
    """

    # ------------------------------------------------------------------------------------------- devices

    def store_device_description(self, description: DeviceDescription) -> bool:
        """
        Store a new device (it becomes registered); return False, and change nothing, if the device is already
        registered. Raises OSError if the device cannot be saved.
        """
        raise NotImplementedError

    def remove_device_description(self, device_id: str) -> bool:
        """
        Remove a device (it is no longer registered); return False if it was not registered. Its temperatures,
        actuator statuses and statistics are not removed. Raises OSError if the change cannot be saved.
        """
        raise NotImplementedError

    def get_device_description(self, device_id: str) -> DeviceDescription | None:
        """ The description of a device, or None if it is not registered """
        raise NotImplementedError

    def get_all_device_descriptions(self) -> list[DeviceDescription]:
        """ All the registered devices, sorted by device id """
        raise NotImplementedError

    # --------------------------------------------------------------------------------------------- data

    def store_measurement(self, measurement: TemperatureMeasurement) -> None:
        """ Store a temperature of a device """
        raise NotImplementedError

    def get_measurements(self, device_id: str, count: int) -> list[TemperatureMeasurement]:
        """ The last `count` temperatures of a device, oldest first (empty if there are none) """
        raise NotImplementedError

    def store_actuator_status(self, status: ActuatorStatus) -> None:
        """ Store an actuator status of a device """
        raise NotImplementedError

    def get_actuator_statuses(self, device_id: str, count: int) -> list[ActuatorStatus]:
        """ The last `count` actuator statuses of a device, oldest first (empty if there are none) """
        raise NotImplementedError

    def store_statistics(self, statistics: TemperatureStatistics) -> None:
        """ Store the latest statistics of a device, replacing the previous ones """
        raise NotImplementedError

    def get_latest_statistics(self, device_id: str) -> TemperatureStatistics | None:
        """ The latest statistics of a device, or None if none have been computed yet """
        raise NotImplementedError
