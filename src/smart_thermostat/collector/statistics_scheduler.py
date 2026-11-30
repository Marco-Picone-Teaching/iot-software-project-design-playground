""" Runs the statistics of the Data Collector & Manager periodically in a background thread """

import logging
import threading

from smart_thermostat.collector.data_collector import DataCollector
from smart_thermostat.model.temperature_statistics import TemperatureStatistics

logger: logging.Logger = logging.getLogger(__name__)


class StatisticsScheduler:
    """ Calls collector.update_statistics() every `period_s` seconds (10 s, FR-08), until stop() is called """

    def __init__(self, collector: DataCollector, period_s: float) -> None:
        if period_s <= 0:
            raise ValueError("period_s must be greater than 0")
        self.collector: DataCollector = collector
        self.period_s: float = period_s
        self._stop_event: threading.Event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread is not None:
            raise RuntimeError("scheduler already started")
        self._thread = threading.Thread(target=self._run, name="statistics-scheduler", daemon=True)
        self._thread.start()

    def stop(self, timeout_s: float = 2.0) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=timeout_s)

    def _run(self) -> None:
        # wait first: the first statistics are computed 10 s after the start
        while not self._stop_event.wait(self.period_s):
            for result in self.collector.update_statistics():
                logger.info("%s: mean %.2f C, std dev %.2f C over %d samples",
                            result.device_id, result.mean, result.std_dev, result.sample_count)
