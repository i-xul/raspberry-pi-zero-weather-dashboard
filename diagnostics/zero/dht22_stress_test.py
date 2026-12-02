#!/usr/bin/env python3
"""Isolated DHT22 HTTPS stress test for Raspberry Pi Zero W."""

import argparse
import json
import math
import sys
import time
from pathlib import Path

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from udp_diagnostics import send_stage


CONFIG_FILE = PROJECT_ROOT / "config.local.json"

DEFAULT_INTERVAL = 30.0
DEFAULT_DURATION = 86400.0
HTTP_TIMEOUT = (5, 12)


def report(message):
    print(message, flush=True)
    send_stage(message)


def load_url():
    with CONFIG_FILE.open(encoding="utf-8") as config_file:
        config = json.load(config_file)

    return config["dht22_url"]


def run_test(url, interval, duration):
    started = time.monotonic()
    deadline = started + duration

    sequence = 0
    successful = 0
    failed = 0

    report(
        f"DHT22_STRESS_START "
        f"interval_s={interval} "
        f"duration_s={duration}"
    )

    try:
        while time.monotonic() < deadline:
            sequence += 1
            request_started = time.monotonic()

            report(
                f"DHT22_STRESS_HTTP_START "
                f"seq={sequence}"
            )

            try:
                with requests.get(
                    url,
                    timeout=HTTP_TIMEOUT,
                ) as response:

                    elapsed = (
                        time.monotonic() - request_started
                    )

                    report(
                        f"DHT22_STRESS_HTTP_DONE "
                        f"seq={sequence} "
                        f"status={response.status_code} "
                        f"elapsed_s={elapsed:.3f}"
                    )

                    response.raise_for_status()

                    report(
                        f"DHT22_STRESS_JSON_START "
                        f"seq={sequence}"
                    )

                    payload = response.json()

                    report(
                        f"DHT22_STRESS_JSON_DONE "
                        f"seq={sequence}"
                    )

                    if payload.get("status") != "ok":
                        raise ValueError("Sensor status is not ok")

                    temperature = float(payload["temperature"])
                    humidity = float(payload["humidity"])

                    if not (
                        math.isfinite(temperature)
                        and math.isfinite(humidity)
                    ):
                        raise ValueError("Non-finite sensor value")

                    if not 0 <= humidity <= 100:
                        raise ValueError("Humidity out of range")

                successful += 1

                report(
                    f"DHT22_STRESS_SUCCESS "
                    f"seq={sequence} "
                    f"temperature={temperature:.1f} "
                    f"humidity={humidity:.1f}"
                )

            except (
                requests.RequestException,
                ValueError,
                KeyError,
                TypeError,
                AttributeError,
            ) as exc:

                failed += 1

                elapsed = (
                    time.monotonic() - request_started
                )

                report(
                    f"DHT22_STRESS_ERROR "
                    f"seq={sequence} "
                    f"error={type(exc).__name__} "
                    f"elapsed_s={elapsed:.3f}"
                )

            report(
                f"DHT22_STRESS_REQUEST_FINISHED "
                f"seq={sequence} "
                f"successful={successful} "
                f"failed={failed}"
            )

            remaining = deadline - time.monotonic()

            if remaining <= 0:
                break

            time.sleep(min(interval, remaining))

    except KeyboardInterrupt:
        report("DHT22_STRESS_INTERRUPTED")

    finally:
        elapsed = time.monotonic() - started

        report(
            f"DHT22_STRESS_FINISHED "
            f"requests={sequence} "
            f"successful={successful} "
            f"failed={failed} "
            f"elapsed_s={elapsed:.3f}"
        )


def main():
    parser = argparse.ArgumentParser(
        description="Isolated DHT22 HTTPS stress test"
    )

    parser.add_argument(
        "--interval",
        type=float,
        default=DEFAULT_INTERVAL,
    )

    parser.add_argument(
        "--duration",
        type=float,
        default=DEFAULT_DURATION,
    )

    args = parser.parse_args()

    if not math.isfinite(args.interval) or args.interval < 30:
        parser.error("--interval must be at least 30 seconds")

    if not math.isfinite(args.duration) or args.duration <= 0:
        parser.error("--duration must be positive")

    url = load_url()

    run_test(
        url,
        args.interval,
        args.duration,
    )


if __name__ == "__main__":
    main()
