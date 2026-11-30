""" HTTP API (Flask) of the Data Collector & Manager (C-07 ... C-15) """

import logging
from typing import Any

from flask import Flask, Response, jsonify, request

from smart_thermostat.codec.json_message_codec import JsonMessageCodec
from smart_thermostat.codec.senml_temperature_codec import SenmlTemperatureCodec
from smart_thermostat.collector.data_collector import DataCollector
from smart_thermostat.model.actuator_change import ActuatorChange
from smart_thermostat.model.device_description import DeviceDescription
from smart_thermostat.model.temperature_measurement import TemperatureMeasurement
from smart_thermostat.model.temperature_statistics import TemperatureStatistics

logger: logging.Logger = logging.getLogger(__name__)


class CollectorHttpApi:
    """
    C-07  GET /api/devices                               200 [{"id": ..., "protocol": "MQTT" | "CoAP", "uri": ...}, ...]
    C-08  GET /api/devices/<id>/temperature/current      200 SenML+JSON, one record
    C-09  GET /api/devices/<id>/temperature/history      200 SenML+JSON, the last 10 records, oldest first
    C-10  GET /api/devices/<id>/actuator/current         200 {"state": ..., "timestamp": ...}
    C-11  GET /api/devices/<id>/actuator/history         200 [{"state": ..., "timestamp": ...}, ...] (last 10)
    C-12  GET /api/devices/<id>/statistics/latest        200 {"mean": ..., "std_dev": ..., "unit": "Cel", ...}
    C-13  GET /api/storage                               200 {"devices": {...}, "telemetry": {...}, "actuator": {...}}
    C-14  POST /api/devices                              201 the registered thermostat; 400 invalid; 409 already there
    C-15  DELETE /api/devices/<id>                       204; 404 not registered

    404 {"error": "..."} for a thermostat that is not registered, or when the requested data do not exist yet;
    500 {"error": "..."} when a registration or a removal cannot be saved.
    """

    def __init__(self, collector: DataCollector) -> None:
        self.collector: DataCollector = collector
        self.senml_codec: SenmlTemperatureCodec = SenmlTemperatureCodec()
        self.json_codec: JsonMessageCodec = JsonMessageCodec()
        self.app: Flask = Flask(__name__)
        rules: list[tuple[str, Any]] = [
            ("/api/devices", self.get_devices),
            ("/api/devices/<device_id>/temperature/current", self.get_current_temperature),
            ("/api/devices/<device_id>/temperature/history", self.get_temperature_history),
            ("/api/devices/<device_id>/actuator/current", self.get_current_actuator),
            ("/api/devices/<device_id>/actuator/history", self.get_actuator_history),
            ("/api/devices/<device_id>/statistics/latest", self.get_latest_statistics),
            ("/api/storage", self.get_storage),
        ]
        for rule, view in rules:
            self.app.add_url_rule(rule, view_func=view, methods=["GET"])
        self.app.add_url_rule("/api/devices", view_func=self.post_device, methods=["POST"])
        self.app.add_url_rule("/api/devices/<device_id>", view_func=self.delete_device, methods=["DELETE"])

    def get_devices(self) -> tuple[Response, int]:
        return jsonify([self.json_codec.device_to_dict(device) for device in self.collector.devices()]), 200

    def post_device(self) -> tuple[Response, int]:
        try:
            device: DeviceDescription = self.json_codec.decode_device(request.get_data())
        except ValueError as error:
            return jsonify({"error": f"invalid thermostat: {error}"}), 400
        try:
            registered: bool = self.collector.register_device(device)
        except OSError as error:
            logger.error("registration of %s not saved: %s", device.device_id, error)
            return jsonify({"error": f"the registration of {device.device_id} could not be saved"}), 500
        if not registered:
            return jsonify({"error": f"thermostat {device.device_id} is already registered"}), 409
        logger.info("thermostat %s registered (%s)", device.device_id, device.protocol)
        response: Response = jsonify(self.json_codec.device_to_dict(device))
        response.headers["Location"] = f"/api/devices/{device.device_id}"
        return response, 201

    def delete_device(self, device_id: str) -> tuple[Response, int]:
        try:
            removed: bool = self.collector.remove_device(device_id)
        except OSError as error:
            logger.error("removal of %s not saved: %s", device_id, error)
            return jsonify({"error": f"the removal of {device_id} could not be saved"}), 500
        if not removed:
            return jsonify({"error": f"device {device_id} not found"}), 404
        logger.info("thermostat %s removed", device_id)
        return Response(status=204), 204

    def get_current_temperature(self, device_id: str) -> tuple[Response, int]:
        history: list[TemperatureMeasurement] = self.collector.temperature_history(device_id)
        if not history:
            return self._not_found(device_id, "temperature")
        return self._senml(history[-1:]), 200

    def get_temperature_history(self, device_id: str) -> tuple[Response, int]:
        history: list[TemperatureMeasurement] = self.collector.temperature_history(device_id)
        if not history:
            return self._not_found(device_id, "temperature")
        return self._senml(history), 200

    def get_current_actuator(self, device_id: str) -> tuple[Response, int]:
        history: list[ActuatorChange] = self.collector.actuator_history(device_id)
        if not history:
            return self._not_found(device_id, "actuator state")
        return jsonify(self.json_codec.actuator_change_to_dict(history[-1])), 200

    def get_actuator_history(self, device_id: str) -> tuple[Response, int]:
        history: list[ActuatorChange] = self.collector.actuator_history(device_id)
        if not history:
            return self._not_found(device_id, "actuator state")
        return jsonify([self.json_codec.actuator_change_to_dict(change) for change in history]), 200

    def get_latest_statistics(self, device_id: str) -> tuple[Response, int]:
        result: TemperatureStatistics | None = self.collector.latest_statistics(device_id)
        if result is None:
            return self._not_found(device_id, "statistics")
        return jsonify({"mean": result.mean, "std_dev": result.std_dev, "unit": SenmlTemperatureCodec.UNIT,
                        "samples": result.sample_count, "timestamp": result.timestamp}), 200

    def get_storage(self) -> tuple[Response, int]:
        return jsonify({kind: {"file": info.file, "size_bytes": info.size_bytes, "records": info.records}
                        for kind, info in self.collector.storage_info().items()}), 200

    def _senml(self, measurements: list[TemperatureMeasurement]) -> Response:
        return Response(self.senml_codec.encode(measurements), mimetype=SenmlTemperatureCodec.MEDIA_TYPE)

    def _not_found(self, device_id: str, what: str) -> tuple[Response, int]:
        if not self.collector.is_registered(device_id):
            return jsonify({"error": f"device {device_id} not found"}), 404
        return jsonify({"error": f"no {what} available yet for {device_id}"}), 404
