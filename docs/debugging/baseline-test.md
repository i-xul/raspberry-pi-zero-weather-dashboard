# Baseline Stability Test

[Back to investigation overview](README.md)

## Overview

An extended baseline stability test was performed to characterize the Raspberry Pi Zero W without the normal weather dashboard workload.

Previous failures had occurred during both normal e-paper operation and preview-only dashboard execution.

The baseline test was designed to establish whether the device could remain operational for an extended period while performing only lightweight background monitoring.

The resulting measurements provided a reference for subsequent isolation tests and comparative HTTPS stress testing.

## Test objectives

The baseline test was intended to:

- Establish system stability without the dashboard workload.
- Detect unexpected system freezes or restarts.
- Identify progressive memory exhaustion.
- Observe CPU utilization and system load.
- Monitor CPU operating temperatures.
- Detect abnormal I/O wait or blocked processes.
- Evaluate wireless interface error counters.
- Measure remote heartbeat delivery reliability.
- Establish a reference dataset for subsequent experiments.

The test was not intended to maximize CPU utilization, memory consumption, storage activity, or network throughput.

It was an observation of normal background system activity under reduced application workload.

## Test environment

| Parameter | Configuration |
|---|---|
| Device | Raspberry Pi Zero W |
| SoC | Broadcom BCM2835 |
| CPU architecture | ARMv6 |
| Memory | 512 MB |
| Operating system | Raspberry Pi OS Bullseye, 32-bit |
| Linux kernel | `6.1.21+ #1642` |
| Network interface | Integrated Wi-Fi |
| Core voltage configuration | Original default configuration |
| Physical display | Connected |
| Physical display updates | Disabled |
| Dashboard refresh loop | Inactive |
| Preview test | Inactive |
| HTTPS stress workload | Inactive |
| Local system health monitor | Active |
| Remote UDP heartbeat | Active |
| Additional cooling | None |

The original power supply, microSD card, and e-paper display remained connected.

No intentional changes to the CPU frequency or core voltage configuration were made during this baseline period.

The UART diagnostic infrastructure was introduced after the primary baseline measurement period.

Consequently, the baseline and later HTTPS stress tests did not have completely identical diagnostic workloads.

## Test period

All local timestamps use Eastern European Time (EET, UTC+02:00).

| Event | Timestamp |
|---|---|
| UDP heartbeat service started | 2026-11-30 22:11:07 |
| First recorded heartbeat | 2026-11-30 22:11:08.377 |
| Final heartbeat included in baseline analysis | 2026-12-02 21:25:01.400 |
| Total analyzed duration | Approximately 47 h 14 min |

The monitored system remained operational throughout the analyzed period.

The baseline dataset was collected before the core voltage adjustment evaluated in the later comparative stress test.

## Monitoring architecture

The baseline measurements were collected using an independent Python heartbeat process running on the Raspberry Pi Zero W.

The process transmitted system health measurements to a separate Raspberry Pi 4 approximately once per second.

The sender implementation is maintained in:

```text
diagnostics/zero/heartbeat.py
```

The receiver implementation is maintained in:

```text
diagnostics/rpi4/heartbeat_receiver.py
```

Both components use Python standard-library interfaces.

The sender reads lightweight Linux procfs and sysfs measurements and transmits compact JSON messages over UDP.

The Raspberry Pi 4 adds reception timestamps and stores the messages in rotating log files.

This design avoids continuous high-frequency heartbeat writes to the Zero W's microSD card.

The existing low-frequency local system health monitor remained active as a supplementary diagnostic channel.

See [Diagnostic architecture](diagnostic-architecture.md) for implementation details.

## Collected measurements

The remote heartbeat includes the following categories of system information:

- Heartbeat sequence number.
- Monotonic timestamp.
- System uptime.
- Scheduling delay.
- CPU utilization.
- CPU I/O wait.
- Hardware interrupt activity.
- Software interrupt activity.
- Available memory.
- One-minute system load average.
- Running processes.
- Blocked processes.
- CPU temperature.
- Wireless interface byte counters.
- Wireless interface error counters.
- Wireless interface dropped-packet counters.

CPU temperature is sampled approximately every ten seconds.

Intermediate heartbeat messages reuse the most recently sampled temperature.

The temperature dataset therefore contains repeated observations and must not be interpreted as 170,028 independent temperature sensor readings.

## Heartbeat delivery results

| Metric | Result |
|---|---:|
| Expected heartbeat messages | 170,034 |
| Received heartbeat messages | 170,028 |
| Missing sequence numbers | 6 |
| Duplicate sequence numbers | 0 |
| Backward sequence transitions | 0 |
| Malformed records | 0 |
| Delivery rate | 99.996471% |
| Longest sender timestamp gap | Approximately 2.0 s |
| Longest receiver timestamp gap | Approximately 2.1 s |
| Sender timestamp gaps exceeding 1.5 s | 6 |
| Receiver timestamp gaps exceeding 1.5 s | 7 |

The delivery rate was calculated as:

```text
Delivery rate = received messages / expected messages × 100

              = 170028 / 170034 × 100

              = 99.996471%
```

Only six expected heartbeat messages were missing from the analyzed dataset.

No duplicate or backward sequence transitions were observed.

The missing sequence numbers do not independently establish whether messages were lost during transmission, reception, or another part of the collection process.

UDP does not guarantee delivery.

The results nevertheless demonstrate highly consistent heartbeat reception throughout the observed baseline period.

## CPU utilization

| Metric | Minimum | Average | Maximum |
|---|---:|---:|---:|
| CPU busy percentage | 1.00% | 2.21% | 100.00% |
| I/O wait percentage | 0.00% | 0.01% | 73.00% |
| Software interrupt percentage | 0.00% | 0.01% | 2.04% |
| One-minute load average | 0.00 | 0.07 | 1.08 |

The system exhibited low average CPU utilization throughout the baseline period.

Short-duration CPU utilization spikes were observed.

The maximum sampled CPU utilization reached 100%, but no sustained CPU saturation was identified.

The recorded CPU utilization is calculated from differences between consecutive `/proc/stat` samples.

The CPU busy percentage excludes idle time and I/O wait.

### High-activity observations

| Condition | Number of samples |
|---|---:|
| CPU utilization above 90% | 33 |
| I/O wait above 10% | 5 |
| Blocked processes above zero | 5 |

These observations represent sampled conditions rather than exact durations.

They do not necessarily correspond to separate independent incidents.

Some activity spikes coincided with scheduled operating system maintenance activity.

Potentially related background activity included:

- APT maintenance timers.
- Manual package database maintenance.
- Log rotation.
- SSH activity.

The available observations do not establish that an operating system package upgrade occurred during the baseline period.

No general operating system upgrade was intentionally performed as part of this test.

## Memory availability

| Metric | Available memory |
|---|---:|
| Initial value | 380.07 MiB |
| Minimum | 380.07 MiB |
| Average | 383.30 MiB |
| Maximum | 387.12 MiB |
| Final value | 381.95 MiB |

The difference between the minimum and maximum observed available memory was approximately 7.05 MiB.

Available memory at the end of the analyzed period was approximately 1.88 MiB higher than at the beginning.

No progressive reduction in available memory was observed.

A separate system inspection near the end of the baseline period also reported no swap usage.

These observations provide no evidence of progressive memory exhaustion during the tested background workload.

They do not exclude memory leaks that might occur only under other workloads or over longer operating periods.

### Heartbeat process memory consumption

During a system inspection near the end of the baseline period, the UDP heartbeat process was observed using approximately 8 MiB of resident memory.

The process remained active without recorded systemd restarts at the time of inspection.

This was an individual process observation rather than a complete memory consumption profile.

## Process activity

| Metric | Minimum | Average | Maximum |
|---|---:|---:|---:|
| Running processes | 1 | Approximately 1 | 4 |
| Blocked processes | 0 | Approximately 0 | 1 |

Only five heartbeat samples reported a nonzero blocked-process count.

No sustained accumulation of blocked processes was observed.

The recorded process activity was consistent with a predominantly idle system performing periodic background tasks.

## Heartbeat scheduling

| Metric | Scheduling delay |
|---|---:|
| Minimum | 0.02 ms |
| Average | 1.15 ms |
| Maximum | 8.85 ms |
| Samples exceeding 100 ms | 0 |

The heartbeat sender uses monotonic scheduling to reduce cumulative timing drift.

The observed scheduling delays remained small throughout the baseline period.

However, the scheduling delay field does not measure every possible source of collection latency.

The sender may reset its scheduling deadline after an overrun.

Actual monotonic timestamp differences and sequence continuity must therefore also be considered when evaluating heartbeat timing.

## Wireless interface statistics

The heartbeat process records Linux network interface statistics for the integrated wireless interface.

The following counters remained at zero throughout the analyzed baseline dataset:

| Counter | Recorded value |
|---|---:|
| Receive errors | 0 |
| Receive dropped packets | 0 |
| Transmit errors | 0 |
| Transmit dropped packets | 0 |

No abnormal increase in the monitored interface error counters was observed.

These counters do not capture every possible wireless firmware, driver, SDIO, or kernel-level failure.

In particular, zero interface errors do not prove that the wireless subsystem is free from faults.

The later kernel panic investigation demonstrated the importance of monitoring channels that do not depend on these network statistics.

## Thermal observations

| Metric | CPU temperature |
|---|---:|
| Minimum | 34.70 °C |
| Average | 37.78 °C |
| Maximum | 40.60 °C |
| Observed temperature range | 5.90 °C |

The following temperature thresholds were evaluated:

| Threshold | Samples at or above threshold |
|---|---:|
| 60 °C | 0 |

The Raspberry Pi Zero W operated without a heatsink or active cooling.

No excessive operating temperature was observed during the baseline period.

The CPU temperature was sampled approximately every ten seconds and repeated in intermediate heartbeat records.

The reported average is calculated from the collected heartbeat temperature values.

Ambient temperature was not independently measured or controlled.

These observations therefore describe the operating temperatures of the system under the tested conditions rather than a controlled thermal benchmark.

## Comparison with subsequent HTTPS stress testing

The baseline dataset provided a reference for the later extended HTTPS stress test performed with an increased core voltage.

| Temperature metric | Baseline | HTTPS stress test B |
|---|---:|---:|
| Minimum | 34.70 °C | 34.20 °C |
| Average | 37.78 °C | 38.67 °C |
| Maximum | 40.60 °C | 40.60 °C |

The average recorded temperature during stress test B was approximately 0.89 °C higher than during baseline monitoring.

The maximum recorded temperature was identical in both datasets.

This comparison must be interpreted cautiously.

The two observation periods differed in several respects:

- Application workload.
- Network activity.
- Core voltage configuration.
- Active diagnostic components.
- Observation duration.
- Potential ambient temperature variation.

The comparison does not isolate the thermal effect of the voltage adjustment.

It demonstrates that the observed operating temperatures remained within a similar range during the extended HTTPS stress test.

See [HTTPS stress testing](https-stress-test.md) for the controlled workload comparison.

## Intermediate monitoring checkpoints

The baseline test was inspected at multiple points before completion.

An intermediate inspection after approximately 19 hours and 16 minutes of monitoring showed:

| Metric | Result |
|---|---:|
| Expected heartbeat messages | 69,386 |
| Received heartbeat messages | 69,385 |
| Missing sequence numbers | 1 |
| Longest observed heartbeat gap | Approximately 2 s |
| Average CPU utilization | 2.21% |
| Minimum available memory | 380.07 MiB |
| Maximum available memory | 387.12 MiB |
| Maximum CPU temperature | 40.6 °C |

The system continued operating normally after this inspection.

The final baseline analysis showed no evidence of progressive deterioration in memory availability or sustained system load.

## Baseline outcome

The Raspberry Pi Zero W remained operational throughout approximately 47 hours and 14 minutes of remote baseline monitoring.

The principal observations were:

- No observed system freeze.
- No observed unexpected system reboot.
- Highly consistent remote heartbeat reception.
- Low average CPU utilization.
- Stable available memory.
- No sustained accumulation of blocked processes.
- No recorded wireless interface errors or dropped packets.
- Normal observed CPU operating temperatures.

The baseline demonstrated that the device could operate for an extended period under its normal background workload.

This contrasted with earlier failures during dashboard and preview-only operation.

The result supported further investigation of workload-dependent failure conditions.

It did not establish that the dashboard application itself was defective.

A workload can expose an underlying kernel, firmware, electrical, or hardware fault without being the original cause of that fault.

## Evidence preservation

The baseline diagnostic evidence was archived on the Raspberry Pi 4 on 2026-12-02.

The archive was stored in:

```text
~/zero-diagnostics/archive/baseline-20261202/
```

The archive included:

- Rotating UDP heartbeat logs.
- Application-stage diagnostic logs.
- UART diagnostic logs available at the time of archival.

The total archive size was approximately 73 MiB.

The archive was created after the primary baseline measurement period.

Consequently, some archived records belong to earlier investigation stages or subsequent UART setup activity.

The baseline statistics were calculated using the relevant heartbeat measurement interval rather than treating every archived record as part of the baseline test.

The collectors remained active during archival.

The archive therefore does not represent an atomic snapshot of all diagnostic channels.

A separate SHA-256 checksum manifest was not generated for this initial baseline archive.

Checksum generation and verification were introduced for the final comparative stress-test archive.

Raw diagnostic evidence is retained locally and excluded from the public repository.

## Limitations

The baseline test has several important limitations:

- It was an observational test rather than a maximum-load hardware stress test.
- The production dashboard and preview workloads were inactive.
- The isolated HTTPS workload had not yet been introduced.
- The UART heartbeat and continuous kernel console collection were not active during the primary baseline period.
- Ambient temperature was not independently controlled.
- External supply-voltage transients were not measured.
- The diagnostic workload was not compared against a completely unmonitored system.
- UDP delivery is not guaranteed.
- Network interface statistics do not expose every possible wireless subsystem fault.
- The observation period was finite.
- No separate checksum verification was performed for the initial baseline archive.

The absence of a failure during this period does not prove that the device was universally stable.

It establishes only that no system freeze was observed under the tested conditions during the analyzed interval.

## Conclusion

The baseline test provided a stable reference dataset for the subsequent investigation.

More than 170,000 expected heartbeat transmissions were evaluated over nearly two days.

The collected evidence showed consistent system activity, stable memory availability, low average CPU utilization, and normal operating temperatures.

These observations supported the decision to isolate the HTTPS workload rather than immediately replace the original Raspberry Pi Zero W.

The subsequent isolated HTTPS stress test reproduced the failure and allowed the independent UART diagnostic channel to capture a fatal kernel panic.

The baseline test was therefore an important part of the experimental progression from general system monitoring to targeted failure reproduction.

## Related documentation

- [Investigation timeline](investigation-timeline.md)
- [Diagnostic architecture](diagnostic-architecture.md)
- [Hardware setup](hardware-setup.md)
- [HTTPS stress testing](https-stress-test.md)
- [Kernel panic analysis](kernel-panic-analysis.md)
- [Resolution and mitigation](resolution.md)

---

[Back to investigation overview](README.md)
