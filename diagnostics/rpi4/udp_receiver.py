#!/usr/bin/env python3

import logging
import socket
from logging.handlers import RotatingFileHandler
from pathlib import Path
from datetime import datetime

BASE = Path(__file__).resolve().parent
LOG_FILE = BASE / "zero-events.log"

HOST = "0.0.0.0"
PORT = 5140

logger = logging.getLogger("zero-diagnostics")
logger.setLevel(logging.INFO)

handler = RotatingFileHandler(
    LOG_FILE,
    maxBytes=10 * 1024 * 1024,
    backupCount=2,
    encoding="utf-8"
)

handler.setFormatter(logging.Formatter("%(message)s"))
logger.addHandler(handler)

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((HOST, PORT))

print(f"Zero W diagnostics listening on UDP {PORT}", flush=True)

while True:
    data, address = sock.recvfrom(2048)

    timestamp = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    message = data.decode("utf-8", errors="replace").strip()
    message = message.replace("\r", " ").replace("\n", " ")

    logger.info(
        "%s | %s | %s",
        timestamp,
        address[0],
        message
    )
