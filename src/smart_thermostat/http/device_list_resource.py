""" The collection of the registered thermostats: /api/devices (C-07, C-14) """

import logging
from typing import Any

from flask import request
from flask_restful import Resource

from smart_thermostat.codec.json_message_codec import JsonMessageCodec
from smart_thermostat.collector.data_collector import DataCollector
from smart_thermostat.http.responses import error
from smart_thermostat.model.device_description import DeviceDescription

logger: logging.Logger = logging.getLogger(__name__)


class DeviceListResource(Resource):
    """
    GET   200 the registered thermostats, sorted by id                                      (C-07)
    POST  201 the registered thermostat, Location: /api/devices/<id>; 400, 409, 500           (C-14)
    """

    def __init__(self, **kwargs: Any) -> None:
        self.collector: DataCollector = kwargs["collector"]
        self.codec: JsonMessageCodec = JsonMessageCodec()

    def get(self) -> tuple[list[dict[str, Any]], int]:
        return [self.codec.device_to_dict(device) for device in self.collector.devices()], 200

    def post(self) -> tuple[dict[str, Any], int] | tuple[dict[str, Any], int, dict[str, str]]:
        try:
            device: DeviceDescription = self.codec.decode_device(request.get_data())
        except ValueError as reason:
            return error(f"invalid thermostat: {reason}", 400)
        try:
            registered: bool = self.collector.register_device(device)
        except OSError as reason:
            logger.error("registration of %s not saved: %s", device.device_id, reason)
            return error(f"the registration of {device.device_id} could not be saved", 500)
        if not registered:
            return error(f"thermostat {device.device_id} is already registered", 409)
        logger.info("thermostat %s registered (%s)", device.device_id, device.protocol)
        return self.codec.device_to_dict(device), 201, {"Location": f"/api/devices/{device.device_id}"}
