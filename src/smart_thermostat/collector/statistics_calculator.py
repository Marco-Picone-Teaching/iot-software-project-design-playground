""" Mean and standard deviation of the last samples of a thermostat """

import statistics

from smart_thermostat.model.temperature_measurement import TemperatureMeasurement
from smart_thermostat.model.temperature_statistics import TemperatureStatistics


class StatisticsCalculator:
    """
    Computes the mean and the standard deviation of the given samples (FR-08). The standard deviation is computed
    with statistics.pstdev, over exactly the samples received: with one sample it is 0.0. With no samples there are no
    statistics (None).
    """

    def compute(self, device_id: str, samples: list[TemperatureMeasurement],
                timestamp: float) -> TemperatureStatistics | None:
        if not samples:
            return None
        values: list[float] = [sample.temperature for sample in samples]
        return TemperatureStatistics(device_id, round(statistics.fmean(values), 3), round(statistics.pstdev(values), 3),
                                     len(values), timestamp)
