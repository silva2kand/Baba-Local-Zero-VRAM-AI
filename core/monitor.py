import psutil
import time
import threading
from typing import Callable


class SystemMonitor:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SystemMonitor, cls).__new__(cls)
            cls._instance._running = False
            cls._instance._callbacks = []
        return cls._instance

    def start(self):
        if self._running:
            return
        self._running = True
        threading.Thread(target=self._monitor_loop, daemon=True).start()

    def stop(self):
        self._running = False

    def subscribe(self, callback: Callable[[float, float], None]):
        self._callbacks.append(callback)

    def _monitor_loop(self):
        while self._running:
            cpu = psutil.cpu_percent(interval=0)
            ram = psutil.virtual_memory().percent

            for callback in self._callbacks:
                try:
                    callback(cpu, ram)
                except:
                    pass

            time.sleep(1.0)
