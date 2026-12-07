"""
The Data Collector & Manager: MQTT input, CoAP input, CSV files, statistics every 10 s and HTTP API on port 7070.

    uv run python -m smart_thermostat.process.data_collector_process [--config config.json]

Then, for example:
    curl -X POST http://localhost:7070/api/devices -H 'Content-Type: application/json' \
         -d '{"id": "thermostat-001", "protocol": "MQTT"}'
    curl http://localhost:7070/api/devices
    curl http://localhost:7070/api/devices/thermostat-001/temperature/history
    curl http://localhost:7070/api/devices/thermostat-002/temperature/statistics
"""

import argparse
import logging
import threading
from pathlib import Path

import paho.mqtt.client as mqtt

from smart_thermostat.coap.coap_observation_manager import CoapObservationManager
from smart_thermostat.collector.data_collector import DataCollector
from smart_thermostat.config.system_config import SystemConfig
from smart_thermostat.http.collector_http_api import CollectorHttpApi
from smart_thermostat.mqtt.mqtt_collector_listener import MqttCollectorListener
from smart_thermostat.mqtt.mqtt_topics import MqttTopics
from smart_thermostat.storage.csv_storage_manager import CsvStorageManager

logger: logging.Logger = logging.getLogger(__name__)


class DataCollectorProcess:
    """ Starts the inputs (MQTT, CoAP), the temperature statistics and the HTTP interface, until Ctrl+C """

    def __init__(self, config: SystemConfig) -> None:
        self.config: SystemConfig = config

    def run(self) -> None:
        config: SystemConfig = self.config
        # the only place that knows that the data are kept in CSV files (ADR-0004)
        storage: CsvStorageManager = CsvStorageManager(config.data_dir, config.devices_csv, config.telemetry_csv,
                                                       config.actuator_csv, config.history_size)
        collector: DataCollector = DataCollector(storage, config.history_size)

        # MQTT input: every MQTT thermostat publishes on the broker; only the registered ones are accepted
        client: mqtt.Client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="data-collector")
        MqttCollectorListener(collector, MqttTopics(config.topic_prefix)).attach(client)
        client.connect_async(config.broker_host, config.broker_port)
        client.loop_start()

        # CoAP input: one observation per registered CoAP thermostat, in a background thread with its own event loop
        observations: CoapObservationManager = CoapObservationManager(
            collector, config.coap_retry_s, config.coap_silence_s, config.coap_sync_s)
        threading.Thread(target=observations.run_forever, name="coap-observations", daemon=True).start()

        # temperature statistics: every 10 s, in a background thread
        stop: threading.Event = threading.Event()
        threading.Thread(target=self.update_statistics, args=(collector, stop), name="statistics", daemon=True).start()
        try:
            CollectorHttpApi(collector).app.run(host=config.http_host, port=config.http_port)
        finally:
            stop.set()
            client.disconnect()
            client.loop_stop()


    def update_statistics(self, collector: DataCollector, stop: threading.Event) -> None:
        """ Wait first: the first temperature statistics are computed one period after the start """
        while not stop.wait(self.config.statistics_period_s):
            for result in collector.update_statistics():
                logger.info("%s: mean %.2f C, std dev %.2f C over %d temperatures",
                            result.device_id, result.mean, result.std_dev, result.sample_count)


if __name__ == "__main__":
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description="The Data Collector & Manager")
    parser.add_argument("--config", type=Path, default=SystemConfig.DEFAULT_PATH, help="configuration file")
    arguments: argparse.Namespace = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    DataCollectorProcess(SystemConfig.load_or_exit(arguments.config)).run()
