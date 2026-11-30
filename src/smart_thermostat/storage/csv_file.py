""" One CSV file, used by CsvStorageManager (see design/02-design.md, "Files Read and Written by the System") """

import csv
import threading
from pathlib import Path

from smart_thermostat.model.storage_info import StorageInfo


class CsvFile:
    """
    Appends rows to a CSV file (the header is written only when the file is created), or rewrites it completely. It
    reads the existing rows (at start-up) and tells how many records the file contains and how big it is. It knows
    rows of strings, not DTOs.
    """

    def __init__(self, path: Path, header: list[str]) -> None:
        self.path: Path = path
        self.header: list[str] = header
        self._lock: threading.Lock = threading.Lock()
        self._record_count: int = len(self.read_rows())

    def append(self, row: list[str]) -> None:
        """ Raises OSError if the file cannot be written """
        if len(row) != len(self.header):
            raise ValueError(f"expected {len(self.header)} values, got {len(row)}")
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            is_new_file: bool = not self.path.exists()
            with self.path.open("a", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                if is_new_file:
                    writer.writerow(self.header)
                writer.writerow(row)
            self._record_count += 1

    def rewrite(self, rows: list[list[str]]) -> None:
        """
        Replace the whole content of the file with the header and `rows`. The new content is written to a temporary
        file that then replaces the old one: a crash leaves either the old file or the new one, never half of it.
        Raises OSError if the file cannot be written.
        """
        if any(len(row) != len(self.header) for row in rows):
            raise ValueError(f"every row must have {len(self.header)} values")
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary: Path = self.path.with_name(self.path.name + ".tmp")
            with temporary.open("w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(self.header)
                writer.writerows(rows)
            temporary.replace(self.path)
            self._record_count = len(rows)

    def read_rows(self) -> list[list[str]]:
        """ All the data rows, in the order of the file (the header is not returned); empty if there is no file """
        with self._lock:
            if not self.path.exists():
                return []
            with self.path.open(newline="", encoding="utf-8") as file:
                rows: list[list[str]] = list(csv.reader(file))
            return rows[1:]

    def info(self) -> StorageInfo:
        with self._lock:
            size: int = self.path.stat().st_size if self.path.exists() else 0
            return StorageInfo(self.path.name, size, self._record_count)
