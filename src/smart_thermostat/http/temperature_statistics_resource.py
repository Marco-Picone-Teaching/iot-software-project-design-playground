""" The latest temperature statistics of a thermostat: /api/devices/<device_id>/temperature/statistics (C-13) """

from typing import Any

from flask_restful import Resource

from smart_thermostat.codec.senml_message_codec import SenmlMessageCodec
from smart_thermostat.collector.data_collector import DataCollector
from smart_thermostat.http.responses import not_found
from smart_thermostat.model.temperature_statistics import TemperatureStatistics


class TemperatureStatisticsResource(Resource):
    """ GET  200 {"mean": ..., "std_dev": ..., "unit": "Cel", "samples": ..., "timestamp": ...}; 404 """

    def __init__(self, **kwargs: Any) -> None:
        self.collector: DataCollector = kwargs["collector"]

    def get(self, device_id: str) -> tuple[dict[str, Any], int]:
        result: TemperatureStatistics | None = self.collector.latest_statistics(device_id)
        if result is None:
            return not_found(self.collector, device_id, "statistics")
        return {"mean": result.mean, "std_dev": result.std_dev, "unit": SenmlMessageCodec.UNIT,
                "samples": result.sample_count, "timestamp": result.timestamp}, 200
