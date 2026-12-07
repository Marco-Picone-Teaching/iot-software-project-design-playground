""" A StorageManager that saves the data in CSV files (FR-12, QR-02, ADR-0004) """

import logging
import threading
from pathlib import Path

from smart_thermostat.model.actuator_status import ActuatorStatus
from smart_thermostat.model.actuator_state import ActuatorState
from smart_thermostat.model.device_description import DeviceDescription
from smart_thermostat.model.temperature_measurement import TemperatureMeasurement
from smart_thermostat.model.temperature_statistics import TemperatureStatistics
from smart_thermostat.storage.csv_file import CsvFile
from smart_thermostat.storage.in_memory_storage_manager import InMemoryStorageManager
from smart_thermostat.storage.storage_manager import StorageManager

logger: logging.Logger = logging.getLogger(__name__)


class CsvStorageManager(StorageManager):
    """
    Three CSV files (DM.3): `devices.csv`, the registered
    thermostats, rewritten at every registration and removal; `telemetry.csv` and `actuator.csv`, only appended to.

    - Writing: every change is written to its file **first**, then kept in memory, so the files and the memory never
      disagree. If a temperature or an actuator status cannot be written, the error is logged and the item is
      discarded; if a registration or a removal cannot be saved, OSError is raised (the HTTP API answers 500).
    - Reading: the last `capacity` items of each device are kept in an InMemoryStorageManager, so that a read never
      scans a growing file. At start-up the existing files are read once to fill it: after a restart the API returns
      the data saved before (QR-02).
    - Statistics are computed again every 10 s from the saved temperatures: they are kept only in memory.
    """

    DEVICES_HEADER: list[str] = ["device_id", "protocol", "uri"]
    TELEMETRY_HEADER: list[str] = ["timestamp", "device_id", "temperature"]
    ACTUATOR_HEADER: list[str] = ["timestamp", "device_id", "state"]

    def __init__(self, data_dir: Path, devices_csv: str, telemetry_csv: str, actuator_csv: str,
                 capacity: int) -> None:
        self.devices_file: CsvFile = CsvFile(data_dir / devices_csv, self.DEVICES_HEADER)
        self.telemetry_file: CsvFile = CsvFile(data_dir / telemetry_csv, self.TELEMETRY_HEADER)
        self.actuator_file: CsvFile = CsvFile(data_dir / actuator_csv, self.ACTUATOR_HEADER)
        self.cache: InMemoryStorageManager = InMemoryStorageManager(capacity)
        self._lock: threading.Lock = threading.Lock()    # one write at a time: file first, then memory
        self._load()

    # ------------------------------------------------------------------------------------------- devices

    def store_device_description(self, description: DeviceDescription) -> bool:
        with self._lock:
            if self.cache.get_device_description(description.device_id) is not None:
                return False
            devices: list[DeviceDescription] = self.cache.get_all_device_descriptions() + [description]
            self._rewrite_devices(devices)    # OSError goes to the caller
            return self.cache.store_device_description(description)

    def remove_device_description(self, device_id: str) -> bool:
        with self._lock:
            if self.cache.get_device_description(device_id) is None:
                return False
            remaining: list[DeviceDescription] = [device for device in self.cache.get_all_device_descriptions()
                                                  if device.device_id != device_id]
            self._rewrite_devices(remaining)    # OSError goes to the caller
            return self.cache.remove_device_description(device_id)

    def get_device_description(self, device_id: str) -> DeviceDescription | None:
        return self.cache.get_device_description(device_id)

    def get_all_device_descriptions(self) -> list[DeviceDescription]:
        return self.cache.get_all_device_descriptions()

    # --------------------------------------------------------------------------------------------- data

    def store_measurement(self, measurement: TemperatureMeasurement) -> None:
        with self._lock:
            row: list[str] = [str(measurement.timestamp), measurement.device_id, str(measurement.temperature)]
            if self._append(self.telemetry_file, row):
                self.cache.store_measurement(measurement)

    def get_measurements(self, device_id: str, count: int) -> list[TemperatureMeasurement]:
        return self.cache.get_measurements(device_id, count)

    def store_actuator_status(self, status: ActuatorStatus) -> None:
        with self._lock:
            if self._append(self.actuator_file, [str(status.timestamp), status.device_id, status.state.value]):
                self.cache.store_actuator_status(status)

    def get_actuator_statuses(self, device_id: str, count: int) -> list[ActuatorStatus]:
        return self.cache.get_actuator_statuses(device_id, count)

    def store_statistics(self, statistics: TemperatureStatistics) -> None:
        self.cache.store_statistics(statistics)

    def get_latest_statistics(self, device_id: str) -> TemperatureStatistics | None:
        return self.cache.get_latest_statistics(device_id)

    # ------------------------------------------------------------------------------------------- storage

    # ------------------------------------------------------------------------------------------- private

    def _device_row(self, device: DeviceDescription) -> list[str]:
        return [device.device_id, device.protocol, device.uri if device.uri is not None else ""]

    def _rewrite_devices(self, devices: list[DeviceDescription]) -> None:
        """ The registry is always replaced as a whole, through a temporary file (ADR-0005) """
        self.devices_file.rewrite([self._device_row(device) for device in sorted(devices, key=lambda d: d.device_id)])

    def _append(self, csv_file: CsvFile, row: list[str]) -> bool:
        try:
            csv_file.append(row)
            return True
        except OSError as error:
            logger.error("cannot write %s, the data are discarded: %s", csv_file.path, error)
            return False

    def _load(self) -> None:
        """
        Read the files once, at start-up; invalid rows are skipped and counted in the log. The temperatures and the
        actuator statuses of every device are loaded, also of the devices that are no longer registered: their data
        are not deleted, and come back if the same device is registered again.
        """
        skipped: int = 0
        for row in self.devices_file.read_rows():
            try:
                uri: str | None = row[2] if len(row) > 2 and row[2] else None
                self.cache.store_device_description(DeviceDescription(row[0], row[1], uri))
            except (IndexError, ValueError):
                skipped += 1
        self._rewrite_devices(self.cache.get_all_device_descriptions())    # drops the invalid rows
        for row in self.telemetry_file.read_rows():
            try:
                self.cache.store_measurement(TemperatureMeasurement(row[1], float(row[2]), float(row[0])))
            except (IndexError, ValueError):
                skipped += 1
        for row in self.actuator_file.read_rows():
            try:
                self.cache.store_actuator_status(ActuatorStatus(row[1], ActuatorState(row[2]), float(row[0])))
            except (IndexError, ValueError):
                skipped += 1
        devices: int = len(self.cache.get_all_device_descriptions())
        logger.info("storage loaded from %s: %d registered devices", self.devices_file.path.parent, devices)
        if skipped:
            logger.warning("%d invalid rows skipped while loading the CSV files", skipped)
