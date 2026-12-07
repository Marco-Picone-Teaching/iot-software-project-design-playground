""" One CoAP observation for each registered CoAP thermostat (ADR-0005) """

import asyncio
import logging

import aiocoap

from smart_thermostat.coap.coap_collector_observer import CoapCollectorObserver
from smart_thermostat.collector.data_collector import DataCollector
from smart_thermostat.model.device_description import DeviceDescription

logger: logging.Logger = logging.getLogger(__name__)


class CoapObservationManager:
    """
    Keeps the CoAP observations of the collector in step with the registered thermostats (FR-11). Every `sync_s`
    seconds it compares the registered CoAP thermostats with the running observers: it starts an observer for a new
    thermostat and stops the observer of a removed one. All the observers run in one asyncio event loop, in the
    background thread of run_forever(), and share one CoAP client context.
    """

    def __init__(self, collector: DataCollector, retry_s: float, silence_s: float,
                 sync_s: float) -> None:
        self.collector: DataCollector = collector
        self.retry_s: float = retry_s
        self.silence_s: float = silence_s
        self.sync_s: float = sync_s
        self.observers: dict[str, CoapCollectorObserver] = {}    # device id -> its observer
        self._tasks: dict[str, asyncio.Task[None]] = {}           # device id -> the task running its observer

    def run_forever(self) -> None:
        """ Blocking: runs its own asyncio event loop (call it from a background thread) """
        asyncio.run(self.manage_forever())

    async def manage_forever(self) -> None:
        context: aiocoap.Context = await aiocoap.Context.create_client_context()
        while True:
            self.synchronize(context)
            await asyncio.sleep(self.sync_s)

    def synchronize(self, context: aiocoap.Context) -> None:
        """ Start the missing observers and stop the ones of the thermostats that are no longer registered """
        wanted: dict[str, str] = {device.device_id: device.uri for device in self.collector.devices()
                                  if device.protocol == DeviceDescription.COAP and device.uri is not None}
        for device_id in list(self.observers):
            if wanted.get(device_id) != self.observers[device_id].base_uri:    # removed, or registered again elsewhere
                self._tasks.pop(device_id).cancel()
                self.observers.pop(device_id)
                logger.info("observation of %s stopped", device_id)
        for device_id, uri in wanted.items():
            if device_id not in self.observers:
                observer: CoapCollectorObserver = CoapCollectorObserver(
                    self.collector, device_id, uri, self.retry_s, self.silence_s)
                self.observers[device_id] = observer
                self._tasks[device_id] = asyncio.create_task(observer.observe_forever(context))
                logger.info("observation of %s at %s started", device_id, uri)
