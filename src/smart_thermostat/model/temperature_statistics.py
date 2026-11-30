""" The statistics computed by the Data Collector & Manager on the last samples of a thermostat """


class TemperatureStatistics:
    """ Mean and standard deviation (degrees Celsius) of the last `sample_count` samples, computed at `timestamp` """

    def __init__(self, device_id: str, mean: float, std_dev: float, sample_count: int, timestamp: float) -> None:
        if sample_count < 1:
            raise ValueError("statistics need at least one sample")
        self.device_id: str = device_id
        self.mean: float = mean
        self.std_dev: float = std_dev
        self.sample_count: int = sample_count
        self.timestamp: float = timestamp

    def __repr__(self) -> str:
        return (f"TemperatureStatistics({self.device_id!r}, mean={self.mean!r}, std_dev={self.std_dev!r}, "
                f"sample_count={self.sample_count!r}, timestamp={self.timestamp!r})")
