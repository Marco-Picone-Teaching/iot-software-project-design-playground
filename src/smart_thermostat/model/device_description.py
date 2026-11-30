""" A thermostat registered in the Data Collector & Manager """


class DeviceDescription:
    """
    The thermostat `device_id`, of kind `protocol` (`MQTT` or `CoAP`). A CoAP thermostat is a server: `uri` is its
    address (e.g. coap://127.0.0.1:5683), observed by the collector. An MQTT thermostat publishes on the broker and has
    no address (`uri` is None).
    """

    MQTT: str = "MQTT"
    COAP: str = "CoAP"

    def __init__(self, device_id: str, protocol: str, uri: str | None = None) -> None:
        if not device_id:
            raise ValueError("device_id must not be empty")
        if protocol not in (self.MQTT, self.COAP):
            raise ValueError(f"protocol must be {self.MQTT} or {self.COAP}, not {protocol!r}")
        if (protocol == self.COAP) != (uri is not None):
            raise ValueError("a CoAP thermostat needs a uri, an MQTT thermostat has none")
        self.device_id: str = device_id
        self.protocol: str = protocol
        self.uri: str | None = uri

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, DeviceDescription):
            return NotImplemented
        return (self.device_id, self.protocol, self.uri) == (other.device_id, other.protocol, other.uri)

    def __repr__(self) -> str:
        return f"DeviceDescription({self.device_id!r}, {self.protocol!r}, {self.uri!r})"
