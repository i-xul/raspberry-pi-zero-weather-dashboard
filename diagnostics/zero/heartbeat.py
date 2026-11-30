#!/usr/bin/env python3
"""Lightweight remote system heartbeat for Raspberry Pi Zero W."""

import json
import socket
import time
from pathlib import Path

DESTINATION = ("192.168.1.111", 5141)
INTERVAL = 1.0
TEMPERATURE_INTERVAL = 10

NET = Path("/sys/class/net/wlan0/statistics")

NET_FIELDS = (
    "rx_bytes",
    "tx_bytes",
    "rx_errors",
    "rx_dropped",
    "tx_errors",
    "tx_dropped",
)


def read_text(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return ""


def read_int(path):
    try:
        return int(read_text(path))
    except ValueError:
        return None


def read_cpu():
    result = {
        "cpu": None,
        "procs_running": None,
        "procs_blocked": None,
    }

    for line in read_text("/proc/stat").splitlines():
        parts = line.split()

        if not parts:
            continue

        if parts[0] == "cpu" and len(parts) >= 9:
            result["cpu"] = [
                int(value) for value in parts[1:9]
            ]

        elif parts[0] == "procs_running":
            result["procs_running"] = int(parts[1])

        elif parts[0] == "procs_blocked":
            result["procs_blocked"] = int(parts[1])

    return result


def cpu_percentages(previous, current):
    if previous is None or current is None:
        return None, None, None, None

    delta = [
        new - old
        for old, new in zip(previous, current)
    ]

    total = sum(delta)

    if total <= 0 or any(value < 0 for value in delta):
        return None, None, None, None

    busy = total - delta[3] - delta[4]

    return (
        round(100 * busy / total, 2),
        round(100 * delta[4] / total, 2),
        round(100 * delta[5] / total, 2),
        round(100 * delta[6] / total, 2),
    )


def read_memory():
    for line in read_text("/proc/meminfo").splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1])

    return None


def read_temperature():
    value = read_int(
        "/sys/class/thermal/thermal_zone0/temp"
    )

    if value is None:
        return None

    return round(value / 1000, 1)


def main():
    sock = socket.socket(
        socket.AF_INET,
        socket.SOCK_DGRAM
    )
    sock.setblocking(False)

    sequence = 0
    previous_cpu = None
    temperature = None
    next_temperature = 0.0
    deadline = time.monotonic()

    while True:
        now = time.monotonic()
        delay_ms = round(
            max(0.0, now - deadline) * 1000, 2
        )

        cpu = read_cpu()

        busy, iowait, irq, softirq = cpu_percentages(
            previous_cpu,
            cpu["cpu"]
        )

        previous_cpu = cpu["cpu"]

        if now >= next_temperature:
            temperature = read_temperature()
            next_temperature = now + TEMPERATURE_INTERVAL

        load = read_text("/proc/loadavg").split()
        uptime = read_text("/proc/uptime").split()

        sequence += 1

        data = {
            "type": "heartbeat",
            "seq": sequence,
            "monotonic": round(now, 3),
            "uptime_s": float(uptime[0]) if uptime else None,
            "delay_ms": delay_ms,
            "cpu_pct": busy,
            "iowait_pct": iowait,
            "irq_pct": irq,
            "softirq_pct": softirq,
            "mem_available_kb": read_memory(),
            "load_1m": float(load[0]) if load else None,
            "procs_running": cpu["procs_running"],
            "procs_blocked": cpu["procs_blocked"],
            "temp_c": temperature,
        }

        for field in NET_FIELDS:
            data[field] = read_int(NET / field)

        try:
            message = json.dumps(
                data,
                separators=(",", ":")
            )

            sock.sendto(
                message.encode("utf-8"),
                DESTINATION
            )

        except OSError:
            pass

        deadline += INTERVAL
        remaining = deadline - time.monotonic()

        if remaining > 0:
            time.sleep(remaining)
        else:
            deadline = time.monotonic()


if __name__ == "__main__":
    main()
