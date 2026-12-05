# Hardware Setup

[Back to investigation overview](README.md)

## Overview

This document describes the physical diagnostic setup used to investigate intermittent Raspberry Pi Zero W system freezes.

The primary objective was to establish an independent communication channel capable of capturing Linux kernel output even when wireless networking and SSH were no longer available.

A Raspberry Pi Debug Probe was used to connect the Zero W's GPIO UART interface to a separate Raspberry Pi 4 diagnostic collector.

The existing e-paper display remained connected throughout the hardware-assisted investigation.

## Hardware inventory

### Monitored device

| Component | Specification |
|---|---|
| Single-board computer | Raspberry Pi Zero W |
| SoC | Broadcom BCM2835 |
| CPU architecture | ARMv6 |
| Memory | 512 MB |
| Storage | 64 GB microSD card |
| Display | Waveshare 4.2-inch monochrome e-paper display |
| Display resolution | 400 × 300 pixels |
| Display interface | SPI and GPIO |
| Operating system | Raspberry Pi OS Bullseye, 32-bit |
| Linux kernel | `6.1.21+ #1642` |
| Power supply | Samsung EP-TA200 |
| Nominal 5 V output rating | 2.0 A |

The original Raspberry Pi Zero W was retained throughout the investigation.

No heatsink or active cooling was installed during the comparative HTTPS stress tests.

### Diagnostic collector

A separate Raspberry Pi 4 was used to collect and preserve diagnostic evidence.

Its responsibilities included:

- Receiving application-stage UDP events.
- Receiving independent UDP system heartbeats.
- Recording UART heartbeat messages.
- Capturing Linux kernel console output.
- Capturing targeted HTTPS network traffic.
- Storing and rotating diagnostic logs.
- Preserving investigation archives.

The collector remained operational when the monitored Zero W experienced a fatal kernel panic.

### Additional diagnostic hardware

The following hardware was obtained during the investigation:

- Raspberry Pi Debug Probe.
- Micro-USB OTG adapter.
- Raspberry Pi Zero 2 W.

The Debug Probe was used for continuous serial diagnostics.

The OTG adapter was obtained to support potential local USB keyboard testing.

The Raspberry Pi Zero 2 W was obtained as a possible replacement or comparison platform but was not used in the completed comparative stress tests.

Retaining the original Zero W avoided introducing a different processor, wireless implementation, or board into the voltage comparison.

## Physical architecture

```mermaid
flowchart LR
    PSU1["Zero W power supply"]
    ZERO["Raspberry Pi Zero W"]
    EPD["Waveshare 4.2-inch e-paper"]
    PROBE["Raspberry Pi Debug Probe"]
    PI4["Raspberry Pi 4"]
    PSU2["Pi 4 power supply"]
    LOGS["Diagnostic logs and archives"]

    PSU1 --> ZERO
    ZERO -->|"SPI / GPIO"| EPD
    ZERO <-->|"3.3 V UART"| PROBE
    PROBE <-->|"USB"| PI4
    PSU2 --> PI4
    PI4 --> LOGS
    ZERO -.->|"Wi-Fi / UDP / HTTPS"| PI4
```

The UART connection does not depend on the Zero W's wireless network interface.

The Debug Probe receives power through its USB connection to the Raspberry Pi 4.

The Zero W retains its own independent power supply.

No power-supply connection is made between the Debug Probe and the Zero W through the UART connector.

A common ground connection is required for UART communication.

## Existing e-paper GPIO connections

Before connecting the Debug Probe, the existing display wiring was examined to ensure that the required UART pins were available.

The Waveshare display uses the following connections in this deployment.

| Display signal | BCM GPIO | Physical header pin |
|---|---:|---:|
| RST | GPIO17 | 11 |
| DC | GPIO25 | 22 |
| CS | GPIO8 | 24 |
| BUSY | GPIO24 | 18 |
| PWR | GPIO18 | 12 |
| MOSI | GPIO10 | 19 |
| SCLK | GPIO11 | 23 |
| VCC | 3.3 V | 1 |
| GND | Ground | 6 |

The physical header pins required for UART communication were available.

The display wiring did not need to be removed or reassigned.

## UART GPIO connections

The Raspberry Pi Zero W exposes its UART transmit and receive signals through GPIO14 and GPIO15.

The following physical header pins were used.

| Physical pin | BCM GPIO | Function |
|---|---|---|
| 8 | GPIO14 | UART transmit (TXD0) |
| 9 | Ground | Common ground |
| 10 | GPIO15 | UART receive (RXD0) |

The existing operating system configuration assigned the PL011 UART to these GPIO pins.

## Raspberry Pi Debug Probe connection

The Debug Probe provides separate connectors for SWD debugging and UART communication.

The connector marked `U` was used for this investigation.

The SWD connector was not used.

The Debug Probe acted as a USB-to-UART interface rather than a processor-level hardware debugger.

### Verified wiring

The supplied UART cable was connected as follows:

| Debug Probe signal | Cable color | Zero W signal | Physical pin |
|---|---|---|---:|
| RX | Yellow | GPIO14 / TX | 8 |
| GND | Black | Ground | 9 |
| TX | Orange | GPIO15 / RX | 10 |

The transmit and receive signals are crossed:

```text
Raspberry Pi Zero W          Raspberry Pi Debug Probe

GPIO14 / TX  (pin 8) ------> RX  (yellow)
GND          (pin 9) ------- GND (black)
GPIO15 / RX (pin 10) <------ TX  (orange)
```

The cable colors listed above correspond to the cable used in this investigation.

When using another cable or adapter, verify the signal assignments rather than relying exclusively on wire colors.

### Electrical precautions

The Raspberry Pi GPIO interface uses 3.3 V logic.

A 5 V UART adapter must not be connected directly to these GPIO signals.

The UART connection requires only TX, RX, and GND.

No VCC wire is required.

Before changing the wiring:

1. Shut down the Raspberry Pi Zero W.
2. Disconnect its power supply.
3. Disconnect the Debug Probe from USB.
4. Verify the physical header pin numbering.
5. Connect the UART signals and common ground.
6. Reconnect the Debug Probe to the diagnostic collector.
7. Restore power to the Zero W.

These precautions reduce the risk of accidental short circuits, output contention, and incorrect signal connections.

## Initial wiring error

The first UART connection attempt did not produce serial console output.

The transmit and receive connections had initially been connected incorrectly:

- Debug Probe TX was connected to Zero W TX.
- Debug Probe RX was connected to Zero W RX.

Both devices were disconnected from their respective power sources before correcting the wiring.

The corrected connection crossed the transmit and receive signals.

After the correction:

- Boot console output became visible.
- Interactive serial login succeeded.
- Bidirectional communication was verified.
- Continuous serial logging became possible.

Connecting two actively driven UART transmit outputs together may cause electrical contention.

No subsequent functional damage was observed, but this does not establish that the incorrect connection was electrically harmless.

## Existing UART configuration

The Raspberry Pi Zero W was already configured to expose a hardware UART console.

The relevant boot configuration included:

```ini
enable_uart=1
dtoverlay=disable-bt
dtparam=spi=on
```

The `disable-bt` overlay makes the PL011 UART available on the GPIO UART pins by disabling the onboard Bluetooth interface.

Bluetooth functionality was not required by the weather dashboard.

The SPI interface remained enabled for the e-paper display.

The relevant serial device mappings were:

```text
/dev/serial0 -> ttyAMA0
/dev/serial1 -> ttyS0
```

The Linux kernel command line included:

```text
console=ttyAMA0,115200 console=tty1
```

The existing configuration therefore provided both a hardware UART kernel console and the ordinary local console.

No additional UART boot configuration changes were required during the Debug Probe installation.

These settings describe the investigated Raspberry Pi OS Bullseye deployment. Device mappings and boot configuration locations may differ on other Raspberry Pi models or operating system versions.

### Configuration inspection

The following commands can be used to inspect an equivalent Bullseye installation:

```bash
ls -l /dev/serial0 /dev/serial1

cat /proc/cmdline

grep -E 'enable_uart|disable-bt|dtparam=spi' /boot/config.txt

systemctl is-active serial-getty@ttyAMA0.service
```

These commands inspect the existing configuration without modifying it.

On newer Raspberry Pi OS releases, the boot configuration may instead be located under `/boot/firmware/`.

## Debug Probe USB detection

After connecting the Debug Probe to the Raspberry Pi 4, its USB interface was detected successfully.

The USB device identification included:

```text
2e8a:000c Raspberry Pi Debug Probe (CMSIS-DAP)
```

The serial interface was exposed as:

```text
/dev/ttyACM0
```

A persistent device identifier was also available under:

```text
/dev/serial/by-id/
```

The persistent device path was used by the automated UART receiver.

This avoids relying exclusively on the potentially changing `/dev/ttyACM0` assignment.

The complete device-specific identifier is intentionally omitted from the public documentation.

### Device inspection

On the diagnostic collector:

```bash
lsusb

ls -l /dev/ttyACM*

ls -l /dev/serial/by-id/
```

The actual persistent device path must be determined on the system where the Debug Probe is installed.

## Serial communication parameters

The UART connection used the following parameters:

| Parameter | Value |
|---|---|
| Baud rate | 115200 |
| Data bits | 8 |
| Parity | None |
| Stop bits | 1 |
| Hardware flow control | Disabled |
| Logic level | 3.3 V |

This configuration is commonly described as 115200 8N1.

The same serial settings were used for interactive testing and automated diagnostic collection.

## Manual serial console testing

Before implementing continuous serial logging, the connection was tested interactively.

The `picocom` serial terminal utility was installed on the Raspberry Pi 4.

Only the required diagnostic package was installed. A general operating system upgrade was not performed.

The installation command was:

```bash
sudo apt install --no-install-recommends picocom
```

An example serial console command is:

```bash
picocom \
    --baud 115200 \
    --flow n \
    --parity n \
    --databits 8 \
    --stopbits 1 \
    /dev/ttyACM0
```

The persistent `/dev/serial/by-id/` device path is preferable when available.

### Recording the interactive session

The Linux `script` utility was used to preserve the initial serial console sessions.

An illustrative recording command is:

```bash
mkdir -p ~/zero-diagnostics

script -f -c \
    'picocom --baud 115200 --flow n --parity n --databits 8 --stopbits 1 /dev/ttyACM0' \
    "$HOME/zero-diagnostics/zero-uart-boot-$(date +%Y%m%d-%H%M%S).log"
```

The `-f` option flushes output during the recording session.

This provides a persistent record of boot messages and interactive console activity.

### Verification results

After correcting the initial wiring error, the serial connection successfully captured:

- Linux kernel boot messages.
- Device initialization messages.
- Filesystem initialization and recovery messages.
- systemd startup output.
- The serial login prompt.

An interactive login was completed successfully.

This verified communication in both directions.

The initial boot capture did not contain a fatal kernel panic or an identified SD card I/O failure.

Some driver initialization warnings were present, but their relevance to the investigated failure was not established.

## Automated UART receiver

Following successful interactive testing, a dedicated Python serial receiver was implemented.

The source is maintained in:

```text
diagnostics/rpi4/uart_receiver.py
```

The receiver uses Python standard-library interfaces to configure and read the serial device.

It does not require the interactive serial terminal to remain open.

The receiver provides:

- Continuous serial data collection.
- Persistent device identification.
- Exclusive serial device access.
- Collector-side timestamps.
- Automatic reconnection after device errors.
- Partial-line handling.
- Rotating diagnostic logs.

The deployed receiver writes to:

```text
~/zero-diagnostics/zero-uart.log
```

It is managed through:

```text
zero-uart-receiver.service
```

The service is enabled for automatic startup on the Raspberry Pi 4.

Implementation details are documented in [Diagnostic architecture](diagnostic-architecture.md).

## Serial device permissions

The Debug Probe's USB serial device on the Raspberry Pi 4 was owned by the `root` user and the `dialout` group.

The diagnostic collector user already belonged to the `dialout` group.

The automated receiver could therefore run without root privileges.

On the Zero W, the existing `/dev/ttyAMA0` device used the `tty` group for write access.

Rather than running the UART heartbeat process as root or permanently modifying the user's group membership, supplementary group access was granted through its systemd service.

The relevant service settings included:

```ini
[Service]
SupplementaryGroups=tty
NoNewPrivileges=true
```

This allowed the heartbeat process to write to the UART device while retaining an unprivileged execution context.

## Independent UART heartbeat

The Zero W runs an independent heartbeat process implemented in:

```text
diagnostics/zero/uart_heartbeat.py
```

The process writes a short heartbeat message to `/dev/ttyAMA0` approximately once per second.

Each message includes:

- Linux boot identifier.
- Process identifier.
- Sequence number.
- Monotonic timestamp.
- Scheduling delay.

An illustrative heartbeat is:

```text
UART_HEARTBEAT boot_id=<boot-id> pid=1234 seq=500 monotonic=15000.123 delay_ms=1.15
```

The heartbeat is managed through:

```text
zero-uart-heartbeat.service
```

The process does not depend on wireless networking.

It also avoids continuous local diagnostic file writes.

The UART heartbeat and kernel console share the same serial output interface.

Consequently, user-space heartbeat messages and kernel output may occasionally be interleaved.

## Interactive console access during automated monitoring

The automated receiver and an interactive serial terminal should not attempt to read the same serial device simultaneously.

Before opening an interactive session, stop the automated receiver on the Raspberry Pi 4:

```bash
sudo systemctl stop zero-uart-receiver.service
```

Open the serial console using the appropriate device path:

```bash
picocom --baud 115200 /dev/ttyACM0
```

The default picocom exit sequence is:

```text
Ctrl+A, followed by Ctrl+X
```

After closing the interactive session, restore automated collection:

```bash
sudo systemctl start zero-uart-receiver.service

systemctl is-active zero-uart-receiver.service

tail -n 5 ~/zero-diagnostics/zero-uart.log
```

The automated receiver must be restarted to resume continuous serial evidence collection.

Any intentional interruption should be considered when analyzing heartbeat continuity.

The Zero W's UART heartbeat service may also be temporarily stopped if continuous heartbeat output interferes with interactive console use.

If stopped, it must be restarted after the interactive session.

## Power supply considerations

The Zero W was powered using an existing Samsung EP-TA200 power adapter.

The adapter supports a nominal 5 V output rated at 2.0 A, as well as a negotiated higher-voltage charging mode for compatible devices.

The Zero W was operated using the normal 5 V USB supply.

The nominal current rating appeared sufficient for the deployed hardware.

However, the adapter's rating does not independently establish:

- Actual voltage at the Raspberry Pi power input.
- Voltage drop across the USB cable.
- Short-duration supply transients.
- Power supply condition under changing loads.
- Internal SoC voltage stability.

The same power supply and cable were retained during both comparative HTTPS stress tests.

This avoided introducing an additional hardware variable into the voltage adjustment experiment.

No oscilloscope measurements or direct transient supply-voltage measurements were performed.

The external power supply therefore cannot be conclusively excluded as a contributing factor.

## Core voltage configuration

Before the comparative stress test, the reported core voltage was:

```text
volt=1.3500V
```

Following the controlled boot configuration adjustment, the reported core voltage was:

```text
volt=1.4000V
```

The adjustment was made using:

```ini
over_voltage=2
```

The CPU clock frequency was not intentionally increased.

The core voltage setting is distinct from the external 5 V USB power supply.

It changes the SoC operating voltage configuration rather than the nominal USB supply voltage.

The voltage adjustment and its experimental results are described in [Resolution and mitigation](resolution.md).

This setting was evaluated as a device-specific mitigation and is not presented as a general hardware configuration recommendation.

## Thermal configuration

The original Raspberry Pi Zero W operated without a heatsink or active cooling during the comparative tests.

The extended HTTPS stress test with the increased core voltage recorded:

| Measurement | Temperature |
|---|---:|
| Minimum | 34.2 °C |
| Average | 38.67 °C |
| Maximum | 40.6 °C |

These measurements did not indicate an immediate thermal problem under the observed test conditions.

However, the final enclosure may alter airflow and heat dissipation.

The current plan is to:

1. Complete the intended enclosure.
2. Operate the dashboard without additional cooling.
3. Monitor temperatures during normal operation.
4. Evaluate whether additional cooling is necessary.

The final enclosure's thermal behavior has not yet been verified.

## Hardware-assisted diagnostic result

The UART connection provided the decisive evidence during the isolated HTTPS stress test.

On 2026-12-03, both independent heartbeat channels stopped during an HTTPS request.

The Debug Probe and remote serial receiver captured kernel output containing:

```text
Unable to handle kernel paging request at virtual address c0fe9ab8

Internal error: Oops: 8000000d [#1] ARM

Workqueue: brcmf_wq/mmc1:0001:1 brcmf_sdio_dataworker [brcmfmac]

Kernel panic - not syncing: Fatal exception in interrupt
```

The diagnostic collector remained operational and preserved the complete captured failure report.

This established that the observed failure was a kernel panic rather than merely an SSH connection failure or an interruption of wireless networking.

The detailed failure analysis is available in [Kernel panic analysis](kernel-panic-analysis.md).

## Hardware limitations

The physical diagnostic setup has several limitations:

- The UART console cannot capture messages that the failing kernel never transmits.
- A sufficiently severe hardware failure may prevent all serial output.
- The UART heartbeat depends on continued user-space execution.
- Kernel output and heartbeat messages share the same UART transport.
- The Debug Probe was used as a serial interface, not for processor-level SWD debugging.
- External supply-voltage transients were not independently measured.
- No controlled comparison using the Raspberry Pi Zero 2 W was performed.
- No component-level hardware fault was conclusively identified.
- Final enclosure temperatures remain unverified.

These limitations do not invalidate the captured kernel panic but restrict the conclusions that can be drawn about its underlying physical cause.

## Current hardware status

As of 2026-12-05:

- The original Raspberry Pi Zero W remains in operation.
- The Waveshare e-paper display remains connected.
- The original power supply and microSD card remain in use.
- The Raspberry Pi Debug Probe remains connected.
- Continuous UART diagnostics remain active.
- The increased core voltage configuration remains in use.
- No additional cooling has been installed.
- The Raspberry Pi Zero 2 W remains available as an alternative platform.

The hardware-assisted diagnostic setup will remain available during the initial period of normal dashboard operation.

## References

- [Raspberry Pi Debug Probe documentation](https://www.raspberrypi.com/documentation/microcontrollers/debug-probe.html)
- [Raspberry Pi hardware documentation](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html)
- [Raspberry Pi configuration documentation](https://www.raspberrypi.com/documentation/computers/config_txt.html)
- [Raspberry Pi Linux issue #5572](https://github.com/raspberrypi/linux/issues/5572)

---

[Back to investigation overview](README.md)
