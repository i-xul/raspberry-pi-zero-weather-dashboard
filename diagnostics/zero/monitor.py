#!/usr/bin/env python3
import csv
import os
import time
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
LOG = BASE / "system-health.csv"
MAX_SIZE = 1024 * 1024
INTERVAL = 30

FIELDS = [
    "timestamp", "uptime_s", "load_1m", "load_5m",
    "mem_available_kb", "rx_errors", "rx_dropped",
    "tx_errors", "tx_dropped"
]


def read_value(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return ""


def collect():
    load = read_value("/proc/loadavg").split()
    uptime = read_value("/proc/uptime").split()

    memory = ""
    for line in read_value("/proc/meminfo").splitlines():
        if line.startswith("MemAvailable:"):
            memory = line.split()[1]
            break

    net = Path("/sys/class/net/wlan0/statistics")

    return [
        datetime.now().astimezone().isoformat(timespec="seconds"),
        uptime[0] if uptime else "",
        load[0] if load else "",
        load[1] if len(load) > 1 else "",
        memory,
        read_value(net / "rx_errors"),
        read_value(net / "rx_dropped"),
        read_value(net / "tx_errors"),
        read_value(net / "tx_dropped"),
    ]


while True:
    try:
        if LOG.exists() and LOG.stat().st_size >= MAX_SIZE:
            os.replace(LOG, BASE / "system-health.previous.csv")

        new_file = not LOG.exists() or LOG.stat().st_size == 0

        with LOG.open("a", newline="") as file:
            writer = csv.writer(file)
            if new_file:
                writer.writerow(FIELDS)
            writer.writerow(collect())

    except OSError as error:
        print(f"Diagnostic logging error: {error}", flush=True)

    time.sleep(INTERVAL)
