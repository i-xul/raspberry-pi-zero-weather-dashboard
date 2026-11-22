#!/usr/bin/env python3
"""Refresh the COSY BARO e-paper dashboard every five minutes."""

import logging
import subprocess
import time
from pathlib import Path

from udp_diagnostics import send_stage

SCRIPT = Path(__file__).resolve().parent / "epaper_dashboard.py"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)

send_stage("LOOP_START")

while True:
    logging.info("Starting e-paper dashboard refresh")
    send_stage("PROCESS_START")

    try:
        result = subprocess.run(
            ["/usr/bin/python3", str(SCRIPT)],
            check=False,
            timeout=120,
        )

        if result.returncode == 0:
            logging.info("E-paper dashboard refresh completed successfully")
            send_stage("PROCESS_EXIT_OK")
        else:
            logging.error(
                "E-paper dashboard refresh failed with exit code %s",
                result.returncode,
            )
            send_stage(f"PROCESS_EXIT_ERROR_{result.returncode}")

    except subprocess.TimeoutExpired:
        logging.error("E-paper dashboard refresh timed out after 120 seconds")
        send_stage("PROCESS_TIMEOUT")

    except OSError:
        logging.exception("Failed to start e-paper dashboard process")
        send_stage("PROCESS_START_ERROR")

    time.sleep(300)
