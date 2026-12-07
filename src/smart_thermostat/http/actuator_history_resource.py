""" The last actuator statuses of a thermostat: /api/devices/<device_id>/actuator/history (C-12) """

from typing import Any

from flask_restful import Resource

from smart_thermostat.codec.json_message_codec import JsonMessageCodec
from smart_thermostat.collector.data_collector import DataCollector
from smart_thermostat.http.responses import not_found
from smart_thermostat.model.actuator_status import ActuatorStatus


class ActuatorHistoryResource(Resource):
    """ GET  200 [{"state": ..., "timestamp": ...}, ...], the last 10, oldest first; 404 """

    def __init__(self, **kwargs: Any) -> None:
        self.collector: DataCollector = kwargs["collector"]
        self.codec: JsonMessageCodec = JsonMessageCodec()

    def get(self, device_id: str) -> tuple[list[dict[str, Any]] | dict[str, Any], int]:
        history: list[ActuatorStatus] = self.collector.actuator_history(device_id)
        if not history:
            return not_found(self.collector, device_id, "actuator state")
        return [self.codec.actuator_status_to_dict(status) for status in history], 200
