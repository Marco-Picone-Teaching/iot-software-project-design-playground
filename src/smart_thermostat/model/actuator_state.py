""" The states of the actuator of a thermostat """

from enum import Enum


class ActuatorState(Enum):
    """ OFF, WARM (heating) or COLD (cooling). ActuatorState("WARM") gives ActuatorState.WARM """

    OFF = "OFF"
    WARM = "WARM"
    COLD = "COLD"
