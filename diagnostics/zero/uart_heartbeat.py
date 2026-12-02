#!/usr/bin/env python3
"""Independent UART heartbeat for Raspberry Pi Zero W."""

import os
import time


SERIAL_DEVICE = "/dev/ttyAMA0"
INTERVAL = 1.0


def main():
    sequence = 0

    with open(
        "/proc/sys/kernel/random/boot_id",
        encoding="ascii",
    ) as boot_id_file:
        boot_id = boot_id_file.read().strip()

    fd = os.open(
        SERIAL_DEVICE,
        os.O_WRONLY | os.O_NOCTTY | os.O_NONBLOCK,
    )

    deadline = time.monotonic()

    try:
        while True:
            sequence += 1
            now = time.monotonic()

            delay_ms = max(
                0.0,
                (now - deadline) * 1000,
            )

            message = (
                f"\nUART_HEARTBEAT "
                f"boot_id={boot_id} "
                f"pid={os.getpid()} "
                f"seq={sequence} "
                f"monotonic={now:.3f} "
                f"delay_ms={delay_ms:.2f}\n"
            )

            try:
                os.write(
                    fd,
                    message.encode("ascii"),
                )
            except BlockingIOError:
                pass

            deadline += INTERVAL
            remaining = deadline - time.monotonic()

            if remaining > 0:
                time.sleep(remaining)
            else:
                deadline = time.monotonic()

    finally:
        os.close(fd)


if __name__ == "__main__":
    main()
