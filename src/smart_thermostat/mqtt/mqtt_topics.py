""" MQTT topics of the thermostats (contracts C-01, C-02, C-03) """


class MqttTopics:
    """
    <prefix>/<device_id>/telemetry   temperature, SenML+JSON     thermostat -> collector         (C-01)
    <prefix>/<device_id>/actuator    actuator change, JSON       thermostat -> collector, client (C-02)
    <prefix>/<device_id>/command     command, JSON               client -> thermostat            (C-03)

    Use ANY_DEVICE as device_id to subscribe to the topic of every thermostat (e.g. thermostats/+/telemetry).
    """

    DEFAULT_PREFIX: str = "thermostats"
    ANY_DEVICE: str = "+"
    TELEMETRY: str = "telemetry"
    ACTUATOR: str = "actuator"
    COMMAND: str = "command"

    def __init__(self, prefix: str = DEFAULT_PREFIX) -> None:
        self.prefix: str = prefix

    def telemetry(self, device_id: str) -> str:
        return f"{self.prefix}/{device_id}/{self.TELEMETRY}"

    def actuator(self, device_id: str) -> str:
        return f"{self.prefix}/{device_id}/{self.ACTUATOR}"

    def command(self, device_id: str) -> str:
        return f"{self.prefix}/{device_id}/{self.COMMAND}"

    def parse(self, topic: str) -> tuple[str, str] | None:
        """ Split a topic into (device_id, kind), e.g. ("thermostat-001", "telemetry"); None for other topics """
        if not topic.startswith(self.prefix + "/"):
            return None
        parts: list[str] = topic[len(self.prefix) + 1:].split("/")
        if len(parts) != 2 or not parts[0]:
            return None
        return parts[0], parts[1]
