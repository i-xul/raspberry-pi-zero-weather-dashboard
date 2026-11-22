#!/usr/bin/env python3
"""Refresh the COSY BARO dashboard every five minutes."""

import argparse
import logging
import subprocess
import time
from pathlib import Path

from udp_diagnostics import send_stage

SCRIPT = Path(__file__).resolve().parent / "epaper_dashboard.py"

parser = argparse.ArgumentParser(
    description="Run the COSY BARO dashboard refresh loop."
)
parser.add_argument(
    "--preview",
    action="store_true",
    help="Render PNG previews without accessing the e-paper display.",
)
args = parser.parse_args()

mode = "preview" if args.preview else "epaper"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)

send_stage("LOOP_START")
send_stage(f"LOOP_MODE_{mode.upper()}")

while True:
    logging.info("Starting dashboard refresh (mode=%s)", mode)
    send_stage("PROCESS_START")

    command = ["/usr/bin/python3", str(SCRIPT)]

    if args.preview:
        command.append("--preview")

    try:
        result = subprocess.run(
            command,
            check=False,
            timeout=120,
        )

        if result.returncode == 0:
            logging.info("Dashboard refresh completed successfully")
            send_stage("PROCESS_EXIT_OK")
        else:
            logging.error(
                "Dashboard refresh failed with exit code %s",
                result.returncode,
            )
            send_stage(f"PROCESS_EXIT_ERROR_{result.returncode}")

    except subprocess.TimeoutExpired:
        logging.error("Dashboard refresh timed out after 120 seconds")
        send_stage("PROCESS_TIMEOUT")

    except OSError:
        logging.exception("Failed to start dashboard process")
        send_stage("PROCESS_START_ERROR")

    time.sleep(300)
