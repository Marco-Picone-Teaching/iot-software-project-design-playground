""" A temperature measurement of a thermostat """


class TemperatureMeasurement:
    """ One temperature value (degrees Celsius) measured by a thermostat at a given time (Unix time, seconds) """

    def __init__(self, device_id: str, temperature: float, timestamp: float) -> None:
        if not device_id:
            raise ValueError("device_id must not be empty")
        self.device_id: str = device_id
        self.temperature: float = temperature
        self.timestamp: float = timestamp

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, TemperatureMeasurement):
            return NotImplemented
        return ((self.device_id, self.temperature, self.timestamp)
                == (other.device_id, other.temperature, other.timestamp))

    def __repr__(self) -> str:
        return f"TemperatureMeasurement({self.device_id!r}, {self.temperature!r}, {self.timestamp!r})"
