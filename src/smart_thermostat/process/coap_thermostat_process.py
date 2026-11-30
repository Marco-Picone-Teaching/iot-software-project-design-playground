"""
An emulated CoAP thermostat: a CoAP server. Start as many as needed, each with its id and its own port, and register
each one in the collector (C-14) with the same id and its uri (coap://<host>:<port>).

    uv run python -m smart_thermostat.process.coap_thermostat_process --id thermostat-002 [--host 127.0.0.1]
        [--port 5683] [--config config.json]

Try it with the aiocoap command-line client:
    uv run aiocoap-client coap://127.0.0.1/.well-known/core
    uv run aiocoap-client --observe coap://127.0.0.1/temperature
    uv run aiocoap-client -m PUT --payload '{"command": "WARM"}' coap://127.0.0.1/actuator
"""

import argparse
import asyncio
import logging
from pathlib import Path

import aiocoap

from smart_thermostat.coap.thermostat_coap_site import ThermostatCoapSite
from smart_thermostat.config.system_config import SystemConfig
from smart_thermostat.model.temperature_measurement import TemperatureMeasurement
from smart_thermostat.thermostat.temperature_model import TemperatureModel
from smart_thermostat.thermostat.thermostat import Thermostat


class CoapThermostatProcess:
    """ Serves the CoAP resources of one thermostat and samples it every 2 s in the same event loop, until Ctrl+C """

    def __init__(self, config: SystemConfig, device_id: str, host: str = "127.0.0.1", port: int = 5683) -> None:
        self.config: SystemConfig = config
        self.device_id: str = device_id
        self.host: str = host
        self.port: int = port

    async def serve(self) -> None:
        site: ThermostatCoapSite = ThermostatCoapSite()
        thermostat: Thermostat = Thermostat(self.device_id, TemperatureModel(), site.publisher)
        site.connect(thermostat)
        await aiocoap.Context.create_server_context(
            site.build(), bind=(self.host, self.port))
        thermostat.announce_state()
        logging.info("%s running on coap://%s:%d (Ctrl+C to stop)", self.device_id, self.host, self.port)
        while True:
            # sampling runs in the event loop of the server: the observers are notified from the right place
            measurement: TemperatureMeasurement = thermostat.measure()
            logging.info("%s: %.2f C (%s)", self.device_id, measurement.temperature, thermostat.state.value)
            await asyncio.sleep(self.config.sample_period_s)

    def run(self) -> None:
        try:
            asyncio.run(self.serve())
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description="An emulated CoAP thermostat")
    parser.add_argument("--id", required=True, help="device id, e.g. thermostat-002 (unique in the system)")
    parser.add_argument("--host", default="127.0.0.1", help="address of the CoAP server (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=5683, help="UDP port of the CoAP server (default 5683)")
    parser.add_argument("--config", type=Path, default=SystemConfig.DEFAULT_PATH, help="configuration file")
    arguments: argparse.Namespace = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    CoapThermostatProcess(SystemConfig.load_or_exit(arguments.config), arguments.id, arguments.host,
                          arguments.port).run()
