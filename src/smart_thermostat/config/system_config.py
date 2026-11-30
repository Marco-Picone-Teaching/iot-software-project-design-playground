""" The configuration shared by all the processes of the system, read from a JSON file (QR-04, ADR-0008) """

import json
from pathlib import Path
from typing import Any


class SystemConfig:
    """
    The values shared by the whole system (broker, periods, HTTP API, files), read at start-up from `config.json`
    (see design/02-design.md, "Files Read and Written by the System"). The processes never write the file. A missing
    file, a missing key or a value of the wrong type raises ValueError: the process does not start with a partial
    configuration.

    The identity of each thermostat (its id and, for CoAP, its address) is not here: it is given on the command line
    of its process, because the system has any number of thermostats (ADR-0011).
    """

    DEFAULT_PATH: Path = Path("config.json")

    def __init__(self, broker_host: str, broker_port: int, topic_prefix: str,
                 sample_period_s: float, statistics_period_s: float, history_size: int,
                 coap_retry_s: float, coap_silence_s: float, coap_sync_s: float, command_timeout_s: float,
                 http_host: str, http_port: int, data_dir: Path, devices_csv: str, telemetry_csv: str,
                 actuator_csv: str) -> None:
        # MQTT broker (MQTT thermostats, Data Collector & Manager, MQTT actuation clients)
        self.broker_host: str = broker_host
        self.broker_port: int = broker_port
        self.topic_prefix: str = topic_prefix
        # periods and sizes
        self.sample_period_s: float = sample_period_s            # a temperature sample every 2 s (FR-02)
        self.statistics_period_s: float = statistics_period_s    # statistics every 10 s (FR-08)
        self.history_size: int = history_size                    # last 10 values (FR-08, FR-09, FR-10)
        self.coap_retry_s: float = coap_retry_s                  # new CoAP observation after 5 s (QR-03)
        self.coap_silence_s: float = coap_silence_s              # CoAP observation lost after 6 s of silence (QR-03)
        self.coap_sync_s: float = coap_sync_s                    # observations follow the registrations (FR-18)
        self.command_timeout_s: float = command_timeout_s        # confirmation of a command within 1 s (FR-15, QR-01)
        # Data Collector & Manager
        self.http_host: str = http_host
        self.http_port: int = http_port
        self.data_dir: Path = data_dir
        self.devices_csv: str = devices_csv
        self.telemetry_csv: str = telemetry_csv
        self.actuator_csv: str = actuator_csv

    @classmethod
    def load(cls, path: Path = DEFAULT_PATH) -> "SystemConfig":
        """ Reads the configuration file; raises ValueError if it cannot be read or a value is missing or wrong """
        try:
            data: Any = json.loads(path.read_text(encoding="utf-8"))
        except OSError as error:
            raise ValueError(f"cannot read the configuration file {path}: {error}") from error
        except json.JSONDecodeError as error:
            raise ValueError(f"the configuration file {path} is not valid JSON: {error}") from error
        if not isinstance(data, dict):
            raise ValueError(f"the configuration file {path} must contain a JSON object")
        mqtt: dict[str, Any] = cls._section(data, "mqtt")
        periods: dict[str, Any] = cls._section(data, "periods")
        collector: dict[str, Any] = cls._section(data, "collector")
        return cls(
            broker_host=cls._value(mqtt, "mqtt.host", str),
            broker_port=cls._value(mqtt, "mqtt.port", int),
            topic_prefix=cls._value(mqtt, "mqtt.topic_prefix", str),
            sample_period_s=cls._value(periods, "periods.sample_s", float),
            statistics_period_s=cls._value(periods, "periods.statistics_s", float),
            history_size=cls._value(periods, "periods.history_size", int),
            coap_retry_s=cls._value(periods, "periods.coap_retry_s", float),
            coap_silence_s=cls._value(periods, "periods.coap_silence_s", float),
            coap_sync_s=cls._value(periods, "periods.coap_sync_s", float),
            command_timeout_s=cls._value(periods, "periods.command_timeout_s", float),
            http_host=cls._value(collector, "collector.http_host", str),
            http_port=cls._value(collector, "collector.http_port", int),
            data_dir=Path(cls._value(collector, "collector.data_dir", str)),
            devices_csv=cls._value(collector, "collector.devices_csv", str),
            telemetry_csv=cls._value(collector, "collector.telemetry_csv", str),
            actuator_csv=cls._value(collector, "collector.actuator_csv", str))

    @classmethod
    def load_or_exit(cls, path: Path = DEFAULT_PATH) -> "SystemConfig":
        """ Used by the processes: if the configuration cannot be loaded, the process stops with the reason """
        try:
            return cls.load(path)
        except ValueError as error:
            raise SystemExit(f"configuration error: {error}") from error

    @staticmethod
    def _section(data: dict[str, Any], name: str) -> dict[str, Any]:
        section: Any = data.get(name)
        if not isinstance(section, dict):
            raise ValueError(f"configuration: missing section {name!r}")
        return section

    @staticmethod
    def _value(section: dict[str, Any], key: str, kind: type) -> Any:
        name: str = key.split(".")[-1]
        if name not in section:
            raise ValueError(f"configuration: missing value {key!r}")
        value: Any = section[name]
        if kind is float and isinstance(value, int) and not isinstance(value, bool):
            value = float(value)
        if not isinstance(value, kind) or isinstance(value, bool):
            raise ValueError(f"configuration: {key!r} must be of type {kind.__name__}, not {value!r}")
        return value
