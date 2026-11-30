"""
Actuation client of one MQTT thermostat: type off, warm, cold or quit.

    uv run python -m smart_thermostat.process.mqtt_actuation_client_process --id thermostat-001 [--config config.json]
"""

import argparse
from pathlib import Path

import paho.mqtt.client as mqtt

from smart_thermostat.client.mqtt_actuation_client import MqttActuationClient
from smart_thermostat.config.system_config import SystemConfig
from smart_thermostat.model.actuator_change import ActuatorChange
from smart_thermostat.model.actuator_state import ActuatorState
from smart_thermostat.mqtt.mqtt_client_factory import MqttClientFactory
from smart_thermostat.mqtt.mqtt_topics import MqttTopics


class MqttActuationClientProcess:
    """
    Reads commands from the keyboard, sends them and prints every actuator change of the thermostat. After each
    command it waits for the requested state: it prints the time of the confirmation, or a warning (FR-15, QR-01).
    """

    def __init__(self, config: SystemConfig, device_id: str) -> None:
        self.config: SystemConfig = config
        self.device_id: str = device_id

    def show_change(self, change: ActuatorChange) -> None:
        print(f"[actuator] {change.device_id} is {change.state.value}", flush=True)

    def run(self) -> None:
        client: mqtt.Client = MqttClientFactory().create(f"actuation-client-{self.device_id}")
        actuation: MqttActuationClient = MqttActuationClient(client, self.device_id, self.show_change,
                                                             MqttTopics(self.config.topic_prefix))
        client.connect(self.config.broker_host, self.config.broker_port)
        client.loop_start()
        print(f"commands for {self.device_id}: off, warm, cold, quit", flush=True)
        try:
            while True:
                text: str = input().strip().upper()
                if text == "QUIT":
                    break
                if text in [state.value for state in ActuatorState]:
                    state: ActuatorState = ActuatorState(text)
                    actuation.send_command(state)
                    self.show_confirmation(state, actuation.confirm(state, self.config.command_timeout_s))
                elif text:
                    print("unknown command: use off, warm, cold or quit", flush=True)
        except (KeyboardInterrupt, EOFError):
            pass
        finally:
            client.disconnect()
            client.loop_stop()

    def show_confirmation(self, state: ActuatorState, elapsed_s: float | None) -> None:
        if elapsed_s is None:
            print(f"[warning] {self.device_id} did not confirm {state.value} within "
                  f"{self.config.command_timeout_s:.1f} s", flush=True)
        else:
            print(f"[confirmed] {self.device_id} is {state.value} ({elapsed_s:.3f} s after the command)", flush=True)


if __name__ == "__main__":
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description="Actuation client of an MQTT thermostat")
    parser.add_argument("--id", required=True, help="device id of the thermostat to command")
    parser.add_argument("--config", type=Path, default=SystemConfig.DEFAULT_PATH, help="configuration file")
    arguments: argparse.Namespace = parser.parse_args()
    MqttActuationClientProcess(SystemConfig.load_or_exit(arguments.config), arguments.id).run()
