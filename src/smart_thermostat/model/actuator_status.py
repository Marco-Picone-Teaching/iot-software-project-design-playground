""" The state of the actuator of a thermostat, from a given time """

from smart_thermostat.model.actuator_state import ActuatorState


class ActuatorStatus:
    """ The actuator of `device_id` entered `state` at time `timestamp` (Unix time, seconds) """

    def __init__(self, device_id: str, state: ActuatorState, timestamp: float) -> None:
        if not device_id:
            raise ValueError("device_id must not be empty")
        self.device_id: str = device_id
        self.state: ActuatorState = state
        self.timestamp: float = timestamp

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ActuatorStatus):
            return NotImplemented
        return (self.device_id, self.state, self.timestamp) == (other.device_id, other.state, other.timestamp)

    def __repr__(self) -> str:
        return f"ActuatorStatus({self.device_id!r}, {self.state!r}, {self.timestamp!r})"
