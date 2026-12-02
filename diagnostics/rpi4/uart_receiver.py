#!/usr/bin/env python3
"""Receive Raspberry Pi Zero W UART diagnostics and store rotating logs."""

import errno
import fcntl
import logging
import os
import select
import termios
import time
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path


SERIAL_DEVICE = (
    "/dev/serial/by-id/"
    "usb-Raspberry_Pi_Debug_Probe__CMSIS-DAP__E665D0C59B68BC23-if01"
)

LOG_FILE = Path(__file__).resolve().parent / "zero-uart.log"

BAUD_RATE = termios.B115200
RECONNECT_DELAY = 5
READ_SIZE = 4096
MAX_LINE_SIZE = 16384
PARTIAL_LINE_TIMEOUT = 2.0

LOG_MAX_BYTES = 10 * 1024 * 1024
LOG_BACKUP_COUNT = 15


def setup_logger():
    logger = logging.getLogger("zero-uart")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=LOG_MAX_BYTES,
        backupCount=LOG_BACKUP_COUNT,
        encoding="utf-8",
    )

    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)

    return logger


def timestamp():
    return datetime.now().astimezone().isoformat(
        timespec="milliseconds"
    )


def log_event(logger, event_type, message):
    message = message.replace("\r", "\\r").replace("\n", "\\n")
    logger.info(
        "%s | %s | %s",
        timestamp(),
        event_type,
        message,
    )


def open_serial():
    fd = os.open(
        SERIAL_DEVICE,
        os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK,
    )

    try:
        fcntl.ioctl(fd, termios.TIOCEXCL)

        attrs = termios.tcgetattr(fd)

        attrs[0] = 0
        attrs[1] = 0
        attrs[2] = (
            termios.CS8
            | termios.CREAD
            | termios.CLOCAL
        )
        attrs[3] = 0

        attrs[4] = BAUD_RATE
        attrs[5] = BAUD_RATE

        attrs[6][termios.VMIN] = 1
        attrs[6][termios.VTIME] = 0

        termios.tcsetattr(
            fd,
            termios.TCSANOW,
            attrs,
        )

        return fd

    except Exception:
        os.close(fd)
        raise


def log_uart_line(logger, data, event_type="UART"):
    text = data.decode(
        "utf-8",
        errors="replace",
    ).rstrip("\r")

    if text:
        log_event(logger, event_type, text)


def receive_serial(fd, logger):
    buffer = bytearray()
    last_data_at = None

    try:
        while True:
            readable, _, _ = select.select(
                [fd],
                [],
                [],
                1.0,
            )

            if not readable:
                if (
                    buffer
                    and last_data_at is not None
                    and time.monotonic() - last_data_at
                    >= PARTIAL_LINE_TIMEOUT
                ):
                    log_uart_line(
                        logger,
                        bytes(buffer),
                        "UART_PARTIAL_TIMEOUT",
                    )
                    buffer.clear()
                    last_data_at = None

                continue

            try:
                data = os.read(fd, READ_SIZE)

            except BlockingIOError:
                continue

            if not data:
                raise OSError(
                    errno.EIO,
                    "Serial connection closed",
                )

            last_data_at = time.monotonic()
            buffer.extend(data)

            while True:
                newline = buffer.find(b"\n")

                if newline == -1:
                    break

                line = bytes(buffer[:newline])
                del buffer[:newline + 1]

                log_uart_line(logger, line)

            if len(buffer) >= MAX_LINE_SIZE:
                log_uart_line(
                    logger,
                    bytes(buffer),
                    "UART_PARTIAL",
                )
                buffer.clear()

            if not buffer:
                last_data_at = None

    finally:
        if buffer:
            log_uart_line(
                logger,
                bytes(buffer),
                "UART_PARTIAL",
            )


def main():
    logger = setup_logger()

    log_event(
        logger,
        "RECEIVER",
        "UART receiver started",
    )

    while True:
        fd = None

        try:
            fd = open_serial()

            log_event(
                logger,
                "RECEIVER",
                f"Connected to {SERIAL_DEVICE}",
            )

            receive_serial(fd, logger)

        except OSError as exc:
            log_event(
                logger,
                "RECEIVER_ERROR",
                str(exc),
            )

        except KeyboardInterrupt:
            log_event(
                logger,
                "RECEIVER",
                "UART receiver stopped",
            )
            break

        finally:
            if fd is not None:
                os.close(fd)

        time.sleep(RECONNECT_DELAY)


if __name__ == "__main__":
    main()
