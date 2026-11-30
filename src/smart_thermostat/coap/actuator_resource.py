""" CoAP resource /actuator of the CoAP thermostat: current state (observable) and commands (C-05, C-06) """

import logging

import aiocoap
import aiocoap.resource as resource
from aiocoap.numbers import ContentFormat

from smart_thermostat.codec.json_message_codec import JsonMessageCodec
from smart_thermostat.model.actuator_change import ActuatorChange
from smart_thermostat.model.actuator_state import ActuatorState
from smart_thermostat.thermostat.thermostat import Thermostat

logger: logging.Logger = logging.getLogger(__name__)


class ActuatorResource(resource.ObservableResource):
    """
    GET /actuator (observable)
        2.05 Content, application/json: {"state": "WARM", "timestamp": ...}, the latest actuator change
    PUT /actuator     body {"command": "OFF" | "WARM" | "COLD"}
        2.04 Changed       the command was accepted (also when the state was already the requested one)
        4.00 Bad Request   the body is not a valid command
    Observers receive a notification at every real change of state.
    """

    JSON_FORMAT: ContentFormat = ContentFormat.by_media_type(JsonMessageCodec.MEDIA_TYPE)

    def __init__(self) -> None:
        super().__init__()
        self.codec: JsonMessageCodec = JsonMessageCodec()
        self.thermostat: Thermostat | None = None    # set by ThermostatCoapSite.connect()
        self.latest: ActuatorChange | None = None

    def update(self, change: ActuatorChange) -> None:
        """ Store the new actuator change and notify the observers """
        self.latest = change
        self.updated_state()

    async def render_get(self, request: aiocoap.Message) -> aiocoap.Message:
        if self.latest is None:
            return aiocoap.Message(code=aiocoap.SERVICE_UNAVAILABLE)
        payload: bytes = self.codec.encode_actuator_change(self.latest).encode("utf-8")
        return aiocoap.Message(code=aiocoap.CONTENT, payload=payload, content_format=self.JSON_FORMAT)

    async def render_put(self, request: aiocoap.Message) -> aiocoap.Message:
        if self.thermostat is None:
            return aiocoap.Message(code=aiocoap.SERVICE_UNAVAILABLE)
        try:
            command: ActuatorState = self.codec.decode_command(request.payload)
        except ValueError as error:
            logger.warning("invalid command discarded: %s", error)
            return aiocoap.Message(code=aiocoap.BAD_REQUEST)
        self.thermostat.apply_command(command)
        return aiocoap.Message(code=aiocoap.CHANGED)
