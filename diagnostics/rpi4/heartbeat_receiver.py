#!/usr/bin/env python3
"""Receive and store Raspberry Pi Zero W system heartbeats."""

import json
import logging
import socket
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path

BASE = Path(__file__).resolve().parent
LOG_FILE = BASE / "zero-heartbeat.log"

HOST = "0.0.0.0"
PORT = 5141
ALLOWED_IP = "192.168.1.177"

MAX_SIZE = 10 * 1024 * 1024
BACKUP_COUNT = 15

logger = logging.getLogger("zero-heartbeat")
logger.setLevel(logging.INFO)

handler = RotatingFileHandler(
    LOG_FILE,
    maxBytes=MAX_SIZE,
    backupCount=BACKUP_COUNT,
    encoding="utf-8"
)

handler.setFormatter(logging.Formatter("%(message)s"))
logger.addHandler(handler)


def main():
    sock = socket.socket(
        socket.AF_INET,
        socket.SOCK_DGRAM
    )

    sock.bind((HOST, PORT))

    print(
        f"Zero W heartbeat receiver listening on UDP {PORT}",
        flush=True
    )

    while True:
        data, address = sock.recvfrom(4096)

        if address[0] != ALLOWED_IP:
            continue

        timestamp = datetime.now().astimezone().isoformat(
            timespec="milliseconds"
        )

        try:
            payload = json.loads(data.decode("utf-8"))

            if not isinstance(payload, dict):
                continue

            if payload.get("type") != "heartbeat":
                continue

            record = {
                "received_at": timestamp,
                "source_ip": address[0],
                "heartbeat": payload,
            }

            logger.info(
                json.dumps(
                    record,
                    separators=(",", ":")
                )
            )

        except (UnicodeDecodeError, ValueError):
            continue


if __name__ == "__main__":
    main()
