"""
Command tool of one CoAP thermostat: type off, warm, cold or quit.

    uv run python -m smart_thermostat.process.coap_command_tool_process --id thermostat-002
        [--uri coap://127.0.0.1:5683] [--config config.json]
"""

import argparse
import asyncio
from pathlib import Path

import aiocoap
from aiocoap.error import Error as CoapError

from smart_thermostat.client.coap_command_tool import CoapCommandTool
from smart_thermostat.config.system_config import SystemConfig
from smart_thermostat.model.actuator_status import ActuatorStatus
from smart_thermostat.model.actuator_state import ActuatorState


class CoapCommandToolProcess:
    """
    Observes /actuator and, at the same time, reads commands from the keyboard and sends them with PUT. After each
    accepted command it waits for the requested state: it prints the time of the confirmation, or a warning (FR-22,
    QR-01).
    """

    def __init__(self, config: SystemConfig, device_id: str, uri: str) -> None:
        self.config: SystemConfig = config
        self.device_id: str = device_id
        self.uri: str = uri

    def show_status(self, status: ActuatorStatus) -> None:
        print(f"[actuator] {status.device_id} is {status.state.value}", flush=True)

    async def interact(self) -> None:
        context: aiocoap.Context = await aiocoap.Context.create_client_context()
        tool: CoapCommandTool = CoapCommandTool(context, self.device_id, self.uri, self.show_status)
        observation: asyncio.Task[None] = asyncio.create_task(tool.observe_actuator())
        print(f"commands for {self.device_id}: off, warm, cold, quit", flush=True)
        loop: asyncio.AbstractEventLoop = asyncio.get_running_loop()
        try:
            while True:
                # input() blocks: it runs in another thread, so the observation goes on meanwhile
                text: str = (await loop.run_in_executor(None, input)).strip().upper()
                if text == "QUIT":
                    break
                if text in [state.value for state in ActuatorState]:
                    await self.command(tool, ActuatorState(text))
                elif text:
                    print("unknown command: use off, warm, cold or quit", flush=True)
        except EOFError:
            pass
        finally:
            observation.cancel()
            await context.shutdown()

    async def command(self, tool: CoapCommandTool, state: ActuatorState) -> None:
        try:
            code: aiocoap.Code = await tool.send_command(state)
        except CoapError as error:
            print(f"[error] {self.device_id} not reachable: {error}", flush=True)
            return
        print(f"[put] {code}", flush=True)
        if not code.is_successful():
            return
        elapsed_s: float | None = await tool.confirm(state, self.config.command_timeout_s)
        if elapsed_s is None:
            print(f"[warning] {self.device_id} did not confirm {state.value} within "
                  f"{self.config.command_timeout_s:.1f} s", flush=True)
        else:
            print(f"[confirmed] {self.device_id} is {state.value} ({elapsed_s:.3f} s after the command)", flush=True)

    def run(self) -> None:
        try:
            asyncio.run(self.interact())
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description="Command tool of a CoAP thermostat")
    parser.add_argument("--id", required=True, help="device id of the thermostat to command")
    parser.add_argument("--uri", default="coap://127.0.0.1:5683", help="address of the thermostat")
    parser.add_argument("--config", type=Path, default=SystemConfig.DEFAULT_PATH, help="configuration file")
    arguments: argparse.Namespace = parser.parse_args()
    CoapCommandToolProcess(SystemConfig.load_or_exit(arguments.config), arguments.id, arguments.uri).run()
