"""
Plain JSON messages (they are not telemetry, so they are not SenML):

    command           {"command": "WARM"}                            (OFF, WARM or COLD)
    actuator status   {"state": "WARM", "timestamp": 1764410000.0}
    thermostat        {"id": "thermostat-002", "protocol": "CoAP", "uri": "coap://127.0.0.1:5683"}

The device id is not inside the commands and the actuator statuses: it is in the MQTT topic, in the CoAP server
address or in the URL. It is inside the description of a thermostat, sent to register it (C-14).
"""

import json
import re
from typing import Any
from urllib.parse import SplitResult, urlsplit

from smart_thermostat.model.actuator_status import ActuatorStatus
from smart_thermostat.model.actuator_state import ActuatorState
from smart_thermostat.model.device_description import DeviceDescription


class JsonMessageCodec:
    """ Encodes and decodes commands, actuator statuses and descriptions of thermostats """

    MEDIA_TYPE: str = "application/json"
    DEVICE_ID_PATTERN: re.Pattern[str] = re.compile(r"[A-Za-z0-9_-]{1,64}")    # it becomes an MQTT topic level
    COAP_DEFAULT_PORT: int = 5683

    def encode_command(self, state: ActuatorState) -> str:
        return json.dumps({"command": state.value})

    def decode_command(self, text: str | bytes | bytearray) -> ActuatorState:
        """ Raises ValueError if the text is not {"command": "OFF" | "WARM" | "COLD"} """
        message: dict[str, Any] = self._load_object(text)
        command: Any = message.get("command")
        if command not in [state.value for state in ActuatorState]:
            raise ValueError(f"unknown command: {command!r}")
        return ActuatorState(command)

    def actuator_status_to_dict(self, status: ActuatorStatus) -> dict[str, Any]:
        return {"state": status.state.value, "timestamp": status.timestamp}

    def encode_actuator_status(self, status: ActuatorStatus) -> str:
        return json.dumps(self.actuator_status_to_dict(status))

    def decode_actuator_status(self, device_id: str, text: str | bytes | bytearray) -> ActuatorStatus:
        message: dict[str, Any] = self._load_object(text)
        state: Any = message.get("state")
        timestamp: Any = message.get("timestamp")
        if state not in [item.value for item in ActuatorState] or not isinstance(timestamp, (int, float)):
            raise ValueError(f"invalid actuator status: {message}")
        return ActuatorStatus(device_id, ActuatorState(state), float(timestamp))

    def device_to_dict(self, device: DeviceDescription) -> dict[str, Any]:
        return {"id": device.device_id, "protocol": device.protocol, "uri": device.uri}

    def decode_device(self, text: str | bytes | bytearray) -> DeviceDescription:
        """
        Raises ValueError if the text is not a valid thermostat (C-14): `id` of 1 .. 64 letters, digits, `-` or `_`;
        `protocol` MQTT or CoAP; `uri` absent or null for MQTT, `coap://<host>[:<port>]` for CoAP. The returned uri
        always has the port (5683 if omitted).
        """
        message: dict[str, Any] = self._load_object(text)
        device_id: Any = message.get("id")
        protocol: Any = message.get("protocol")
        uri: Any = message.get("uri")
        if not isinstance(device_id, str) or not self.DEVICE_ID_PATTERN.fullmatch(device_id):
            raise ValueError("id must be 1 .. 64 letters, digits, '-' or '_'")
        if protocol == DeviceDescription.MQTT:
            if uri is not None:
                raise ValueError("an MQTT thermostat has no uri")
            return DeviceDescription(device_id, protocol)
        if protocol == DeviceDescription.COAP:
            return DeviceDescription(device_id, protocol, self._coap_uri(uri))
        raise ValueError("protocol must be MQTT or CoAP")

    def _coap_uri(self, uri: Any) -> str:
        if not isinstance(uri, str):
            raise ValueError("a CoAP thermostat needs a uri, e.g. coap://127.0.0.1:5683")
        try:
            parts: SplitResult = urlsplit(uri)
            port: int = parts.port if parts.port is not None else self.COAP_DEFAULT_PORT
        except ValueError as error:
            raise ValueError(f"invalid uri {uri!r}: {error}") from error
        if parts.scheme != "coap" or not parts.hostname or parts.path not in ("", "/") or parts.query:
            raise ValueError(f"the uri must be coap://<host>[:<port>], not {uri!r}")
        host: str = f"[{parts.hostname}]" if ":" in parts.hostname else parts.hostname    # IPv6 address
        return f"coap://{host}:{port}"

    def _load_object(self, text: str | bytes | bytearray) -> dict[str, Any]:
        try:
            message: Any = json.loads(text)
        except json.JSONDecodeError as error:
            raise ValueError(f"not JSON: {error}") from error
        if not isinstance(message, dict):
            raise ValueError("a JSON object is expected")
        return message
