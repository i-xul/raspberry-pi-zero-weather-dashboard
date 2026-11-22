#!/usr/bin/env python3
"""Best-effort UDP stage diagnostics for Raspberry Pi Zero W."""

import os
import socket
import time

DESTINATION = ("192.168.1.111", 5140)


def send_stage(stage):
    """Send a diagnostic stage without interrupting dashboard execution."""
    try:
        message = (
            f"pid={os.getpid()} "
            f"monotonic={time.monotonic():.3f} "
            f"stage={stage}"
        )

        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.sendto(message.encode("utf-8"), DESTINATION)

    except OSError:
        # Diagnostics must never prevent a dashboard refresh.
        pass
