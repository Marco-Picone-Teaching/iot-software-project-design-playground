""" Actuation client of the CoAP thermostat: sends commands (C-06) and observes the actuator (C-05) """

import asyncio
import time
from typing import Callable

import aiocoap
from aiocoap.protocol import BlockwiseRequest

from smart_thermostat.codec.json_message_codec import JsonMessageCodec
from smart_thermostat.model.actuator_change import ActuatorChange
from smart_thermostat.model.actuator_state import ActuatorState


class CoapActuationClient:
    """
    PUT /actuator to send a command; observe /actuator and call `on_change` at every notification.

    The answer 2.04 means that the command was accepted, not that the state changed: the change is confirmed by the
    notification of C-05. confirm() waits for that state (FR-15, QR-01).
    """

    def __init__(self, context: aiocoap.Context, device_id: str, base_uri: str,
                 on_change: Callable[[ActuatorChange], None]) -> None:
        self.context: aiocoap.Context = context
        self.device_id: str = device_id
        self.base_uri: str = base_uri
        self.on_change: Callable[[ActuatorChange], None] = on_change
        self.codec: JsonMessageCodec = JsonMessageCodec()
        self.state: ActuatorState | None = None    # the last state notified by the thermostat, None if unknown
        self._sent_at: float = 0.0
        self._changed: asyncio.Event = asyncio.Event()

    async def send_command(self, state: ActuatorState) -> aiocoap.Code:
        """ Returns the response code: 2.04 Changed if the command was accepted """
        self._sent_at = time.monotonic()
        request: aiocoap.Message = aiocoap.Message(code=aiocoap.PUT, uri=self.base_uri + "/actuator",
                                                   payload=self.codec.encode_command(state).encode("utf-8"))
        response: aiocoap.Message = await self.context.request(request).response
        return response.code

    async def confirm(self, state: ActuatorState, timeout_s: float) -> float | None:
        """
        Waits until the thermostat is in `state`, at most `timeout_s` seconds. Returns the seconds elapsed since the
        last send_command(), or None if the state was not confirmed in time.
        """
        deadline: float = time.monotonic() + timeout_s
        while self.state != state:
            remaining: float = deadline - time.monotonic()
            if remaining <= 0:
                return None
            self._changed.clear()
            try:
                await asyncio.wait_for(self._changed.wait(), remaining)
            except asyncio.TimeoutError:
                return None
        return time.monotonic() - self._sent_at

    async def observe_actuator(self) -> None:
        """ Runs until the observation ends: first the current state, then one notification per change """
        request: aiocoap.Message = aiocoap.Message(code=aiocoap.GET, uri=self.base_uri + "/actuator", observe=0)
        pending: BlockwiseRequest = self.context.request(request)
        self._handle(await pending.response)
        async for notification in pending.observation:
            self._handle(notification)

    def _handle(self, message: aiocoap.Message) -> None:
        if not message.code.is_successful():
            return
        try:
            change: ActuatorChange = self.codec.decode_actuator_change(self.device_id, message.payload)
        except ValueError:
            return
        self.state = change.state
        self._changed.set()
        self.on_change(change)
