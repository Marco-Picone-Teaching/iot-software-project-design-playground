"""
An emulated MQTT thermostat (needs the broker configured in config.json). Start as many as needed, each with its id,
and register each one in the collector (C-14) with the same id.

    uv run python -m smart_thermostat.process.mqtt_thermostat_process --id thermostat-001 [--config config.json]
"""

import argparse
import logging
import threading
from pathlib import Path

import paho.mqtt.client as mqtt

from smart_thermostat.config.system_config import SystemConfig
from smart_thermostat.mqtt.mqtt_client_factory import MqttClientFactory
from smart_thermostat.mqtt.mqtt_command_handler import MqttCommandHandler
from smart_thermostat.mqtt.mqtt_thermostat_publisher import MqttThermostatPublisher
from smart_thermostat.mqtt.mqtt_topics import MqttTopics
from smart_thermostat.thermostat.periodic_sampler import PeriodicSampler
from smart_thermostat.thermostat.temperature_model import TemperatureModel
from smart_thermostat.thermostat.thermostat import Thermostat


class MqttThermostatProcess:
    """ Connects one thermostat to the broker, publishes a sample every 2 s and executes the commands, until Ctrl+C """

    def __init__(self, config: SystemConfig, device_id: str) -> None:
        self.config: SystemConfig = config
        self.device_id: str = device_id

    def run(self) -> None:
        topics: MqttTopics = MqttTopics(self.config.topic_prefix)
        client: mqtt.Client = MqttClientFactory().create(self.device_id)
        thermostat: Thermostat = Thermostat(self.device_id, TemperatureModel(), MqttThermostatPublisher(client, topics))
        MqttCommandHandler(thermostat, topics).attach(client)
        sampler: PeriodicSampler = PeriodicSampler(thermostat, self.config.sample_period_s)

        # connect_async + loop_start: Paho connects in background and reconnects automatically if the broker restarts
        client.connect_async(self.config.broker_host, self.config.broker_port)
        client.loop_start()
        thermostat.announce_state()    # retained: the collector and the clients learn the initial state
        sampler.start()
        logging.info("%s running on mqtt://%s:%d (Ctrl+C to stop)", self.device_id, self.config.broker_host,
                     self.config.broker_port)
        try:
            threading.Event().wait()    # wait forever, until Ctrl+C
        except KeyboardInterrupt:
            pass
        finally:
            sampler.stop()
            client.disconnect()
            client.loop_stop()


if __name__ == "__main__":
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description="An emulated MQTT thermostat")
    parser.add_argument("--id", required=True, help="device id, e.g. thermostat-001 (unique in the system)")
    parser.add_argument("--config", type=Path, default=SystemConfig.DEFAULT_PATH, help="configuration file")
    arguments: argparse.Namespace = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    MqttThermostatProcess(SystemConfig.load_or_exit(arguments.config), arguments.id).run()
