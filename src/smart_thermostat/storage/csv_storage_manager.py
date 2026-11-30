""" A StorageManager that saves the data in CSV files (FR-06, QR-02, ADR-0009) """

import logging
import threading
from pathlib import Path

from smart_thermostat.model.actuator_change import ActuatorChange
from smart_thermostat.model.actuator_state import ActuatorState
from smart_thermostat.model.device_description import DeviceDescription
from smart_thermostat.model.storage_info import StorageInfo
from smart_thermostat.model.temperature_measurement import TemperatureMeasurement
from smart_thermostat.model.temperature_statistics import TemperatureStatistics
from smart_thermostat.storage.csv_file import CsvFile
from smart_thermostat.storage.in_memory_storage_manager import InMemoryStorageManager
from smart_thermostat.storage.storage_manager import StorageManager

logger: logging.Logger = logging.getLogger(__name__)


class CsvStorageManager(StorageManager):
    """
    Three CSV files (see design/02-design.md, "Files Read and Written by the System"): `devices.csv`, the registered
    thermostats, rewritten at every registration and removal; `telemetry.csv` and `actuator.csv`, only appended to.

    - Writing: every change is written to its file **first**, then kept in memory, so the files and the memory never
      disagree. If a temperature or an actuator change cannot be written, the error is logged and the item is
      discarded; if a registration or a removal cannot be saved, OSError is raised (the HTTP API answers 500).
    - Reading: the last `capacity` items of each device are kept in an InMemoryStorageManager, so that a read never
      scans a growing file. At start-up the existing files are read once to fill it: after a restart the API returns
      the data saved before (QR-02).
    - Statistics are computed again every 10 s from the saved temperatures: they are kept only in memory.
    """

    DEVICES_HEADER: list[str] = ["device_id", "protocol", "uri"]
    TELEMETRY_HEADER: list[str] = ["timestamp", "device_id", "temperature"]
    ACTUATOR_HEADER: list[str] = ["timestamp", "device_id", "state"]

    def __init__(self, data_dir: Path, devices_csv: str = "devices.csv", telemetry_csv: str = "telemetry.csv",
                 actuator_csv: str = "actuator.csv", capacity: int = 10) -> None:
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
            self.devices_file.append(self._device_row(description))    # OSError goes to the caller
            return self.cache.store_device_description(description)

    def remove_device_description(self, device_id: str) -> bool:
        with self._lock:
            if self.cache.get_device_description(device_id) is None:
                return False
            remaining: list[DeviceDescription] = [device for device in self.cache.get_all_device_descriptions()
                                                  if device.device_id != device_id]
            self.devices_file.rewrite([self._device_row(device) for device in remaining])    # OSError to the caller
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

    def store_actuator_change(self, change: ActuatorChange) -> None:
        with self._lock:
            if self._append(self.actuator_file, [str(change.timestamp), change.device_id, change.state.value]):
                self.cache.store_actuator_change(change)

    def get_actuator_changes(self, device_id: str, count: int) -> list[ActuatorChange]:
        return self.cache.get_actuator_changes(device_id, count)

    def store_statistics(self, statistics: TemperatureStatistics) -> None:
        self.cache.store_statistics(statistics)

    def get_latest_statistics(self, device_id: str) -> TemperatureStatistics | None:
        return self.cache.get_latest_statistics(device_id)

    # ------------------------------------------------------------------------------------------- storage

    def get_storage_info(self) -> dict[str, StorageInfo]:
        return {"devices": self.devices_file.info(), "telemetry": self.telemetry_file.info(),
                "actuator": self.actuator_file.info()}

    # ------------------------------------------------------------------------------------------- private

    def _device_row(self, device: DeviceDescription) -> list[str]:
        return [device.device_id, device.protocol, device.uri if device.uri is not None else ""]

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
        actuator changes of every device are loaded, also of the devices that are no longer registered: their data
        are not deleted, and come back if the same device is registered again.
        """
        skipped: int = 0
        for row in self.devices_file.read_rows():
            try:
                uri: str | None = row[2] if len(row) > 2 and row[2] else None
                self.cache.store_device_description(DeviceDescription(row[0], row[1], uri))
            except (IndexError, ValueError):
                skipped += 1
        # rewrite the registry: it drops the invalid rows and updates a file written by an older version
        self.devices_file.rewrite([self._device_row(device) for device in self.cache.get_all_device_descriptions()])
        for row in self.telemetry_file.read_rows():
            try:
                self.cache.store_measurement(TemperatureMeasurement(row[1], float(row[2]), float(row[0])))
            except (IndexError, ValueError):
                skipped += 1
        for row in self.actuator_file.read_rows():
            try:
                self.cache.store_actuator_change(ActuatorChange(row[1], ActuatorState(row[2]), float(row[0])))
            except (IndexError, ValueError):
                skipped += 1
        devices: int = len(self.cache.get_all_device_descriptions())
        logger.info("storage loaded from %s: %d registered devices", self.devices_file.path.parent, devices)
        if skipped:
            logger.warning("%d invalid rows skipped while loading the CSV files", skipped)
