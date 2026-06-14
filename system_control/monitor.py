"""JARVIS System Monitor — CPU, RAM, disk, battery, network, processes"""
from __future__ import annotations
import logging
import threading
import time
from typing import Any

logger = logging.getLogger("jarvis.system.monitor")


class SystemMonitor:
    def __init__(self, interval: float = 5.0) -> None:
        self.interval = interval
        self._stats: dict[str, Any] = {}
        self._alerts: list[dict] = []
        self._callbacks: list[Any] = []
        self._running = False
        self._update()

    def start_background(self) -> None:
        if self._running:
            return
        self._running = True
        t = threading.Thread(target=self._loop, daemon=True)
        t.start()
        logger.info("System monitor started (interval=%.1fs)", self.interval)

    def stop(self) -> None:
        self._running = False

    def _loop(self) -> None:
        while self._running:
            self._update()
            time.sleep(self.interval)

    def _update(self) -> None:
        try:
            import psutil
            cpu = psutil.cpu_percent(interval=0.1)
            mem = psutil.virtual_memory()
            disk = psutil.disk_usage("/")
            net = psutil.net_io_counters()

            battery = None
            bat = psutil.sensors_battery()
            if bat:
                battery = {"percent": round(bat.percent), "charging": bat.power_plugged}

            self._stats = {
                "cpu": round(cpu),
                "ram": round(mem.percent),
                "ram_used_gb": round(mem.used / 1e9, 1),
                "ram_total_gb": round(mem.total / 1e9, 1),
                "ram_available_gb": round(mem.available / 1e9, 1),
                "disk": round(disk.percent),
                "disk_used_gb": round(disk.used / 1e9, 1),
                "disk_total_gb": round(disk.total / 1e9, 1),
                "disk_free_gb": round(disk.free / 1e9, 1),
                "net_sent_mb": round(net.bytes_sent / 1e6, 1),
                "net_recv_mb": round(net.bytes_recv / 1e6, 1),
                "battery": battery,
                "timestamp": time.time(),
            }

            self._check_alerts()

        except ImportError:
            self._stats = {"cpu": 0, "ram": 0, "disk": 0, "battery": None}
        except Exception as exc:
            logger.debug("Monitor update error: %s", exc)

    def _check_alerts(self) -> None:
        if self._stats.get("cpu", 0) > 90:
            self._alert("HIGH_CPU", f"CPU at {self._stats['cpu']}%")
        if self._stats.get("ram", 0) > 90:
            self._alert("HIGH_RAM", f"RAM at {self._stats['ram']}%")
        if self._stats.get("disk", 0) > 90:
            self._alert("HIGH_DISK", f"Disk at {self._stats['disk']}%")

    def _alert(self, kind: str, msg: str) -> None:
        self._alerts.append({"type": kind, "message": msg, "time": time.time()})
        logger.warning("ALERT [%s]: %s", kind, msg)

    def get_stats(self) -> dict[str, Any]:
        if not self._stats:
            self._update()
        return self._stats

    def get_processes(self, n: int = 15) -> list[dict]:
        try:
            import psutil
            procs = []
            for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent", "status"]):
                try:
                    procs.append(p.info)
                except Exception:
                    pass
            return sorted(procs, key=lambda x: x.get("cpu_percent", 0) or 0, reverse=True)[:n]
        except Exception:
            return []

    def kill_process(self, pid: int) -> bool:
        try:
            import psutil
            p = psutil.Process(pid)
            p.terminate()
            logger.info("Terminated process %d (%s)", pid, p.name())
            return True
        except Exception as exc:
            logger.error("Failed to kill %d: %s", pid, exc)
            return False
