""" The latest temperature of a thermostat: /api/devices/<device_id>/temperature/current (C-09) """

from typing import Any

from flask import Response
from flask_restful import Resource

from smart_thermostat.collector.data_collector import DataCollector
from smart_thermostat.http.responses import not_found, senml
from smart_thermostat.model.temperature_measurement import TemperatureMeasurement


class CurrentTemperatureResource(Resource):
    """ GET  200 SenML+JSON, one record; 404 """

    def __init__(self, **kwargs: Any) -> None:
        self.collector: DataCollector = kwargs["collector"]

    def get(self, device_id: str) -> Response | tuple[dict[str, Any], int]:
        history: list[TemperatureMeasurement] = self.collector.temperature_history(device_id)
        if not history:
            return not_found(self.collector, device_id, "temperature")
        return senml(history[-1:])
