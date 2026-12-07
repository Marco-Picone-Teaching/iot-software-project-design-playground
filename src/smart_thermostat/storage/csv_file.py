""" One CSV file, used by CsvStorageManager (DM.3) """

import csv
import threading
from pathlib import Path


class CsvFile:
    """
    Appends rows to a CSV file (the header is written only when the file is created), or rewrites it completely. It
    reads the existing rows (at start-up). It knows rows of strings, not data classes.
    """

    def __init__(self, path: Path, header: list[str]) -> None:
        self.path: Path = path
        self.header: list[str] = header
        self._lock: threading.Lock = threading.Lock()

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

    def rewrite(self, rows: list[list[str]]) -> None:
        """
        Replace the whole content of the file with the header and `rows`. The new content is written to a temporary
        file that then replaces the old one in one operation (os.replace): a crash leaves either the old file or the
        new one, never half of it. Opening the file itself for writing would empty it at once, and a crash would leave
        it empty or half written. Raises OSError if the file cannot be written.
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

    def read_rows(self) -> list[list[str]]:
        """ All the data rows, in the order of the file (the header is not returned); empty if there is no file """
        with self._lock:
            if not self.path.exists():
                return []
            with self.path.open(newline="", encoding="utf-8") as file:
                rows: list[list[str]] = list(csv.reader(file))
            return rows[1:]
