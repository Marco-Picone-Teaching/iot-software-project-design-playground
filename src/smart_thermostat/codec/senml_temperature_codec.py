"""
SenML+JSON (RFC 8428) encoding of temperature measurements: the telemetry format of the whole system.

One measurement (MQTT telemetry, CoAP /temperature):

    [{"bn": "urn:dev:thermostat-001:", "n": "temperature", "u": "Cel", "v": 21.5, "t": 1764410000.0}]

Several measurements of the same thermostat (HTTP temperature history): the base name is written only in the first
record and applies to the following ones.

    [{"bn": "urn:dev:thermostat-001:", "n": "temperature", "u": "Cel", "v": 21.5, "t": 1764410000.0},
     {"n": "temperature", "u": "Cel", "v": 22.0, "t": 1764410002.0}]
"""

import json
from typing import Any

from smart_thermostat.model.temperature_measurement import TemperatureMeasurement


class SenmlTemperatureCodec:
    """ Encodes and decodes SenML+JSON packs of temperature measurements of ONE thermostat """

    MEDIA_TYPE: str = "application/senml+json"
    BASE_NAME_PREFIX: str = "urn:dev:"
    NAME: str = "temperature"
    UNIT: str = "Cel"

    def base_name(self, device_id: str) -> str:
        return f"{self.BASE_NAME_PREFIX}{device_id}:"

    def encode(self, measurements: list[TemperatureMeasurement]) -> str:
        """ A pack with one record per measurement; all the measurements must come from the same thermostat """
        if not measurements:
            raise ValueError("a SenML pack needs at least one measurement")
        device_id: str = measurements[0].device_id
        if any(measurement.device_id != device_id for measurement in measurements):
            raise ValueError("all the measurements of a pack must come from the same thermostat")
        records: list[dict[str, Any]] = []
        for index, measurement in enumerate(measurements):
            record: dict[str, Any] = {"bn": self.base_name(device_id)} if index == 0 else {}
            record.update({"n": self.NAME, "u": self.UNIT, "v": measurement.temperature, "t": measurement.timestamp})
            records.append(record)
        return json.dumps(records)

    def decode(self, text: str | bytes | bytearray) -> list[TemperatureMeasurement]:
        """ Decode a pack into measurements. Raises ValueError if it is not a valid temperature pack """
        try:
            pack: Any = json.loads(text)
        except json.JSONDecodeError as error:
            raise ValueError(f"not JSON: {error}") from error
        if not isinstance(pack, list) or not pack:
            raise ValueError("a SenML pack (a non-empty JSON array) is expected")
        measurements: list[TemperatureMeasurement] = []
        device_id: str | None = None
        for record in pack:
            if not isinstance(record, dict):
                raise ValueError("every SenML record must be a JSON object")
            if "bn" in record:
                device_id = self._device_id_from_base_name(record["bn"])
            if device_id is None:
                raise ValueError("the first record must contain the base name (bn)")
            if record.get("n") != self.NAME or record.get("u") != self.UNIT:
                raise ValueError(f"expected n={self.NAME!r} and u={self.UNIT!r}: {record}")
            value: Any = record.get("v")
            time: Any = record.get("t")
            if not isinstance(value, (int, float)) or not isinstance(time, (int, float)):
                raise ValueError(f"every record needs a numeric value (v) and time (t): {record}")
            measurements.append(TemperatureMeasurement(device_id, float(value), float(time)))
        return measurements

    def _device_id_from_base_name(self, base_name: Any) -> str:
        if (not isinstance(base_name, str) or not base_name.startswith(self.BASE_NAME_PREFIX)
                or not base_name.endswith(":") or len(base_name) <= len(self.BASE_NAME_PREFIX) + 1):
            raise ValueError(f"invalid base name: {base_name!r}")
        return base_name[len(self.BASE_NAME_PREFIX):-1]
