""" The CoAP input of the Data Collector & Manager for one thermostat: it observes /temperature and /actuator """

import asyncio
import logging

import aiocoap
from aiocoap.protocol import BlockwiseRequest

from smart_thermostat.codec.json_message_codec import JsonMessageCodec
from smart_thermostat.codec.senml_temperature_codec import SenmlTemperatureCodec
from smart_thermostat.collector.data_collector import DataCollector

logger: logging.Logger = logging.getLogger(__name__)


class CoapCollectorObserver:
    """
    Observes the two resources of one registered CoAP thermostat at `base_uri` (C-04, C-05) and passes every
    notification to the collector (QR-03; see design/02-design.md, "The Observation of a Registered CoAP
    Thermostat"). It is started and stopped by CoapObservationManager, which creates one observer per registered CoAP
    thermostat:
    - if the thermostat is not reachable, or an observation ends, it observes again after `retry_s` seconds;
    - /temperature is notified every 2 s: if nothing arrives for `silence_s` seconds (e.g., the thermostat was
      restarted and no longer knows its observers), the observation is considered lost and started again.
    Invalid payloads, and data of a thermostat that is no longer registered, are logged and discarded (FR-07).
    """

    PROTOCOL: str = "CoAP"

    def __init__(self, collector: DataCollector, device_id: str, base_uri: str, retry_s: float = 5.0,
                 silence_s: float = 6.0) -> None:
        self.collector: DataCollector = collector
        self.device_id: str = device_id
        self.base_uri: str = base_uri
        self.retry_s: float = retry_s
        self.silence_s: float = silence_s
        self.senml_codec: SenmlTemperatureCodec = SenmlTemperatureCodec()
        self.json_codec: JsonMessageCodec = JsonMessageCodec()

    async def observe_forever(self, context: aiocoap.Context) -> None:
        """ Runs until it is cancelled (the thermostat is removed), with the CoAP client `context` of the manager """
        while True:
            try:
                # a TaskGroup cancels the other observation when one fails: they always restart together
                async with asyncio.TaskGroup() as group:
                    group.create_task(self._observe(context, "/temperature", self.silence_s))
                    group.create_task(self._observe(context, "/actuator", None))   # notified only on changes
            except Exception as error:    # thermostat not reachable, observation ended or silent, ...
                reason: BaseException = error.exceptions[0] if isinstance(error, ExceptionGroup) else error
                logger.warning("observation of %s interrupted (%s): retrying in %.0f s",
                               self.base_uri, reason, self.retry_s)
            await asyncio.sleep(self.retry_s)

    async def _observe(self, context: aiocoap.Context, path: str, silence_s: float | None) -> None:
        """ Observes `path` until an error; with `silence_s`, also stops when no notification arrives in time """
        request: aiocoap.Message = aiocoap.Message(code=aiocoap.GET, uri=self.base_uri + path, observe=0)
        pending: BlockwiseRequest = context.request(request)
        try:
            self.handle(path, await pending.response)          # the current representation
            notifications = aiter(pending.observation)          # then one notification per change
            while True:
                try:
                    notification: aiocoap.Message = await asyncio.wait_for(anext(notifications), silence_s)
                except StopAsyncIteration:
                    raise ConnectionError(f"observation of {path} ended")
                except TimeoutError:
                    raise ConnectionError(f"no notification of {path} for {silence_s:.0f} s")
                self.handle(path, notification)
        finally:
            if not pending.observation.cancelled:    # an error has already cancelled it
                pending.observation.cancel()         # forget this observation before starting a new one

    def handle(self, path: str, message: aiocoap.Message) -> None:
        if not message.code.is_successful():
            logger.warning("%s%s answered %s", self.base_uri, path, message.code)
            return
        try:
            if path == "/temperature":
                for measurement in self.senml_codec.decode(message.payload):
                    if measurement.device_id != self.device_id:
                        raise ValueError(f"SenML device {measurement.device_id} is not {self.device_id}")
                    self.collector.add_measurement(measurement, self.PROTOCOL)
            else:
                self.collector.add_actuator_change(
                    self.json_codec.decode_actuator_change(self.device_id, message.payload), self.PROTOCOL)
        except ValueError as error:
            logger.warning("invalid payload from %s%s discarded: %s", self.base_uri, path, error)
