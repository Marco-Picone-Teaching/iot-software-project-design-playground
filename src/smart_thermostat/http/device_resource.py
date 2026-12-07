""" One registered thermostat: /api/devices/<device_id> (C-08, C-15) """

import logging
from typing import Any

from flask_restful import Resource

from smart_thermostat.codec.json_message_codec import JsonMessageCodec
from smart_thermostat.collector.data_collector import DataCollector
from smart_thermostat.http.responses import error
from smart_thermostat.model.device_description import DeviceDescription

logger: logging.Logger = logging.getLogger(__name__)


class DeviceResource(Resource):
    """
    GET     200 the thermostat; 404 if it is not registered                                  (C-08)
    DELETE  204; 404 if it is not registered; 500 if the removal cannot be saved             (C-15)
    """

    def __init__(self, **kwargs: Any) -> None:
        self.collector: DataCollector = kwargs["collector"]
        self.codec: JsonMessageCodec = JsonMessageCodec()

    def get(self, device_id: str) -> tuple[dict[str, Any], int]:
        device: DeviceDescription | None = self.collector.device(device_id)
        if device is None:
            return error(f"device {device_id} not found", 404)
        return self.codec.device_to_dict(device), 200

    def delete(self, device_id: str) -> tuple[dict[str, Any] | str, int]:
        try:
            removed: bool = self.collector.remove_device(device_id)
        except OSError as reason:
            logger.error("removal of %s not saved: %s", device_id, reason)
            return error(f"the removal of {device_id} could not be saved", 500)
        if not removed:
            return error(f"device {device_id} not found", 404)
        logger.info("thermostat %s removed", device_id)
        return "", 204
