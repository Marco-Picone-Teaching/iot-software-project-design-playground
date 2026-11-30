""" How much data a storage keeps in one of its files """


class StorageInfo:
    """ The file `file` contains `records` records and is `size_bytes` bytes long """

    def __init__(self, file: str, size_bytes: int, records: int) -> None:
        self.file: str = file
        self.size_bytes: int = size_bytes
        self.records: int = records

    def __repr__(self) -> str:
        return f"StorageInfo({self.file!r}, size_bytes={self.size_bytes!r}, records={self.records!r})"
