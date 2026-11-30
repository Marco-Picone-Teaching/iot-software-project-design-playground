""" A change of state of the actuator of a thermostat """

from smart_thermostat.model.actuator_state import ActuatorState


class ActuatorChange:
    """ The actuator of `device_id` entered `state` at time `timestamp` (Unix time, seconds) """

    def __init__(self, device_id: str, state: ActuatorState, timestamp: float) -> None:
        if not device_id:
            raise ValueError("device_id must not be empty")
        self.device_id: str = device_id
        self.state: ActuatorState = state
        self.timestamp: float = timestamp

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ActuatorChange):
            return NotImplemented
        return (self.device_id, self.state, self.timestamp) == (other.device_id, other.state, other.timestamp)

    def __repr__(self) -> str:
        return f"ActuatorChange({self.device_id!r}, {self.state!r}, {self.timestamp!r})"
