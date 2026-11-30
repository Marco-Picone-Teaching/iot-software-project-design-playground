""" The emulated temperature of the room controlled by a thermostat """

import random

from smart_thermostat.model.actuator_state import ActuatorState


class TemperatureModel:
    """
    At every sample the temperature changes according to the actuator state (FR-03):
      WARM  +0.5 C
      COLD  -0.5 C
      OFF   a small random change between -0.1 and +0.1 C
    and always stays between 5.0 and 35.0 C. The random generator is passed to the constructor.
    """

    MIN_CELSIUS: float = 5.0
    MAX_CELSIUS: float = 35.0
    STEP_CELSIUS: float = 0.5
    DRIFT_CELSIUS: float = 0.1

    def __init__(self, start_celsius: float = 20.0, rng: random.Random | None = None) -> None:
        if not self.MIN_CELSIUS <= start_celsius <= self.MAX_CELSIUS:
            raise ValueError(f"start temperature {start_celsius} outside {self.MIN_CELSIUS}..{self.MAX_CELSIUS}")
        self.celsius: float = start_celsius
        self.rng: random.Random = rng if rng is not None else random.Random()

    def next_temperature(self, state: ActuatorState) -> float:
        """ Move the temperature one step according to the actuator state and return it (rounded to 0.01 C) """
        if state == ActuatorState.WARM:
            change: float = self.STEP_CELSIUS
        elif state == ActuatorState.COLD:
            change = -self.STEP_CELSIUS
        else:
            change = self.rng.uniform(-self.DRIFT_CELSIUS, self.DRIFT_CELSIUS)
        self.celsius = min(self.MAX_CELSIUS, max(self.MIN_CELSIUS, self.celsius + change))
        self.celsius = round(self.celsius, 2)
        return self.celsius
