# Investigating Raspberry Pi Zero W Kernel Panics Using Multi-Channel Remote Diagnostics

## Overview

This case study documents the investigation of recurring system freezes affecting a Raspberry Pi Zero W running an automated e-paper weather dashboard.

The investigation progressed from application-level troubleshooting to independent system monitoring, hardware-assisted serial diagnostics, network packet capture, and controlled HTTPS stress testing.

The objective was to identify the failure mechanism and restore reliable operation without replacing the original Raspberry Pi Zero W.

## Investigation summary

The Raspberry Pi Zero W initially experienced intermittent complete system freezes during normal dashboard operation.

Typical symptoms included:

- Loss of SSH connectivity.
- Loss of ICMP responses.
- Failed ARP resolution.
- A continuously illuminated activity LED.
- Recovery requiring a physical power cycle.
- No useful application-level error messages before the failure.

Initial observations suggested that the e-paper display, SPI communication, or the display driver might be involved.

However, subsequent testing reproduced the failure with physical display updates disabled, demonstrating that active e-paper communication was not required to trigger the problem.

Further isolation testing reproduced the failure using HTTPS requests alone.

An independent UART diagnostic channel ultimately captured a kernel panic occurring in the context of the Broadcom wireless SDIO driver workqueue.

## Diagnostic approach

Rather than replacing components or applying multiple configuration changes simultaneously, the investigation used progressively more detailed diagnostic instrumentation and controlled isolation tests.

The diagnostic infrastructure included:

- Local system health monitoring.
- Remote UDP application-stage logging.
- Independent one-second UDP system heartbeats.
- Independent one-second UART heartbeats.
- Hardware-assisted serial console capture using a Raspberry Pi Debug Probe.
- Continuous TCP packet capture on a separate Raspberry Pi 4.
- Rotating diagnostic logs.
- Archived investigation data with SHA-256 integrity verification for the final stress-test archive.

The Raspberry Pi 4 acted as an independent diagnostic collector, allowing evidence to survive a complete failure of the Raspberry Pi Zero W.

This architecture made it possible to correlate application activity, system health, kernel output, and network traffic immediately before the failure.

## Key findings

| Finding | Evidence |
|---|---|
| The failure was not limited to physical display updates | System freezes occurred in PNG preview mode |
| The complete dashboard application was not required to reproduce the failure | An isolated HTTPS stress test reproduced the failure |
| The failure was not simply a loss of wireless connectivity | Independent UART diagnostics captured a kernel panic |
| No progressive memory exhaustion was observed | Remote system heartbeat measurements |
| No excessive CPU temperature was observed before the captured failure | Remote temperature measurements |
| The panic occurred in a wireless SDIO driver workqueue context | Captured kernel diagnostic output |
| The final HTTPS connection failed during the apparent TLS handshake | Server-side TCP packet capture |
| A small core voltage increase was associated with substantially improved stability | Controlled comparative HTTPS stress testing |

The captured kernel panic included the following messages:

```text
Unable to handle kernel paging request at virtual address c0fe9ab8

Internal error: Oops: 8000000d [#1] ARM

Workqueue: brcmf_wq/mmc1:0001:1 brcmf_sdio_dataworker [brcmfmac]

Kernel panic - not syncing: Fatal exception in interrupt
```

The affected system was running Linux kernel `6.1.21+ #1642` on the BCM2835 platform.

## Controlled stress-test comparison

Two isolated HTTPS stress tests were performed using the same Raspberry Pi Zero W, power supply, storage device, operating system, wireless configuration, and test application.

The intentional configuration difference was the core voltage setting.

| Parameter | Test A | Test B |
|---|---:|---:|
| Core voltage configuration | Default | `over_voltage=2` |
| Reported core voltage | 1.3500 V | 1.4000 V |
| Test duration | Approximately 2 h 53 min | Approximately 41 h 25 min |
| Completed requests | 332 | 4,770 |
| Successful requests | 332 | 4,767 |
| Handled request failures | 0 | 3 |
| Observed kernel panics | 1 | 0 |
| Termination | Kernel panic | Manual stop |

Test A failed during request 333.

Test B was manually terminated during request 4,771 after substantially exceeding the failure time observed in Test A.

The interrupted requests are excluded from the completed-request totals.

Test B achieved a success rate of approximately 99.94% across completed HTTPS requests. The three handled request failures did not interrupt system operation.

The planned duration of Test B was 72 hours. The test was intentionally stopped early to resume normal dashboard operation.

Consequently, the result must not be interpreted as a completed 72-hour stability certification.

## Thermal observations

During the extended HTTPS stress test with the increased core voltage, remote heartbeat monitoring recorded the following temperatures:

| Measurement | Temperature |
|---|---:|
| Minimum | 34.2 °C |
| Average | 38.67 °C |
| Maximum | 40.6 °C |

The system operated without a heatsink or active cooling during this test.

The maximum observed temperature was identical to the maximum recorded during the preceding baseline monitoring period.

Ambient temperature was not independently controlled, and the workloads differed between the monitoring periods. These results therefore describe observed operating temperatures rather than a controlled measurement of the thermal effect of the voltage increase.

Additional thermal monitoring is planned after installation in the final enclosure.

## Mitigation

The investigation identified an existing Raspberry Pi Linux issue describing kernel instability on Raspberry Pi Zero W devices:

- [Raspberry Pi Linux issue #5572](https://github.com/raspberrypi/linux/issues/5572)

Based on the reported findings, the following configuration was evaluated:

```ini
over_voltage=2
```

The setting was added to the Raspberry Pi boot configuration without intentionally increasing the CPU clock frequency.

The reported core voltage increased from 1.3500 V to 1.4000 V.

Following the extended HTTPS stress test, the original e-paper dashboard was returned to normal operation on the same Raspberry Pi Zero W.

No replacement Raspberry Pi, power supply, storage device, or display was required to achieve this result.

The voltage adjustment is treated as a promising mitigation for this particular device, not as a universal recommendation for Raspberry Pi Zero W systems.

## Current status

As of 2026-12-05:

- The original Raspberry Pi Zero W remains in use.
- The e-paper dashboard has been restored to normal operation.
- Automatic dashboard startup through systemd is enabled.
- Physical display updates have been verified.
- All 44 application unit tests pass.
- Atmospheric pressure history and trend calculation have been verified using real measurement data.
- The pressure trend indicator has been verified on the physical display.
- Independent diagnostic monitoring remains active.
- Long-term operational stability monitoring is ongoing.

The dedicated isolation and stress-testing phase has concluded, allowing normal dashboard development to resume.

## Limitations and unresolved questions

Although the investigation successfully captured the failure mechanism and identified an effective mitigation during the observed test period, several questions remain open:

- The precise underlying cause of the kernel memory access failure has not been conclusively established.
- The wireless driver workqueue context does not independently prove a defect in the wireless driver itself.
- The relative contributions of silicon characteristics, firmware, kernel behavior, and electrical operating margins remain uncertain.
- A controlled reversal to the original voltage configuration has not been performed.
- The planned 72-hour comparative stress test was not completed.
- Long-term stability under normal dashboard operation remains to be established.
- Thermal behavior inside the final enclosure has not yet been evaluated.

The investigation distinguishes confirmed observations from hypotheses and does not claim definitive root-cause verification.

## Detailed documentation

The following documents describe the individual stages of the investigation.

| Document | Description |
|---|---|
| [Investigation timeline](investigation-timeline.md) | Chronological record of failures, experiments, and findings |
| [Diagnostic architecture](diagnostic-architecture.md) | Independent monitoring channels and remote evidence collection |
| [Hardware setup](hardware-setup.md) | Raspberry Pi Debug Probe, UART connections, and diagnostic hardware |
| [Baseline test](baseline-test.md) | System stability monitoring without the dashboard workload |
| [HTTPS stress testing](https-stress-test.md) | Isolated HTTPS workload and comparative test results |
| [Kernel panic analysis](kernel-panic-analysis.md) | Captured kernel failure and related upstream issue reports |
| [Packet capture analysis](packet-capture-analysis.md) | Network traffic immediately before the captured failure |
| [Resolution and mitigation](resolution.md) | Voltage adjustment, operational recovery, and remaining questions |

## Evidence preservation

Original diagnostic logs, serial console captures, and network packet captures are retained locally.

The archived evidence includes:

- Baseline system monitoring data.
- Application-stage diagnostic events.
- UDP system heartbeat measurements.
- UART heartbeat and kernel console output.
- HTTPS network packet captures.
- Comparative stress-test results.
- SHA-256 checksums for the final stress-test archive.

Raw diagnostic archives are intentionally excluded from the public repository.

Published excerpts are selected and sanitized to avoid exposing deployment-specific network addresses, hostnames, credentials, or other sensitive configuration details.

## Related project

This investigation was conducted as part of the [Raspberry Pi Zero W Weather Dashboard](../../README.md) project.

The diagnostic infrastructure was developed to investigate a real operational failure while preserving the original application, hardware, and deployment environment.
