""" Answers shared by the HTTP resources of the collector: errors and SenML+JSON bodies (CTR.1.7, CTR.4.1) """

from typing import Any

from flask import Response

from smart_thermostat.codec.senml_message_codec import SenmlMessageCodec
from smart_thermostat.collector.data_collector import DataCollector
from smart_thermostat.model.temperature_measurement import TemperatureMeasurement


def error(message: str, status: int) -> tuple[dict[str, Any], int]:
    """ An Error of CTR.1.7: {"error": "..."} """
    return {"error": message}, status


def not_found(collector: DataCollector, device_id: str, what: str) -> tuple[dict[str, Any], int]:
    """ 404 for a thermostat that is not registered, or for data that do not exist yet (FR-19) """
    if not collector.is_registered(device_id):
        return error(f"device {device_id} not found", 404)
    return error(f"no {what} available yet for {device_id}", 404)


def senml(measurements: list[TemperatureMeasurement]) -> Response:
    """ A SenML+JSON pack: Flask-RESTful would turn a dictionary or a list into plain JSON, so a Response is built """
    return Response(SenmlMessageCodec().encode(measurements), status=200, mimetype=SenmlMessageCodec.MEDIA_TYPE)
