# Investigation Timeline

[Back to investigation overview](README.md)

## Overview

This document provides a chronological account of the investigation into recurring Raspberry Pi Zero W system freezes.

The investigation progressed from application-level troubleshooting to hardware-assisted kernel diagnostics and controlled comparative stress testing.

All local timestamps in this document use Eastern European Time (EET, UTC+02:00). Durations are approximate unless otherwise specified.

## 2026-11-20 — System freeze during normal dashboard operation

The Raspberry Pi Zero W experienced a complete system freeze after approximately 20 hours of dashboard operation.

The failure occurred at approximately 18:02, close to the expected time of the next display refresh.

Observed symptoms included:

- SSH connectivity was lost.
- ICMP requests received no responses.
- ARP resolution failed.
- The activity LED remained continuously illuminated.
- A physical power cycle was required to restore operation.

System health measurements preceding the failure showed no obvious resource exhaustion or excessive CPU temperature.

Initial hypotheses included:

- E-paper display driver behavior.
- SPI or GPIO communication problems.
- Power supply instability.
- Wireless driver or firmware instability.
- Kernel-level faults.
- SD card or filesystem problems.

At this stage, the available evidence was insufficient to distinguish between these possibilities.

A timeout was added to the Waveshare driver's busy-wait handling, but subsequent failures demonstrated that this was not sufficient to prevent the system freezes.

## 2026-11-21 to 2026-11-22 — Initial isolation and remote diagnostics

The dashboard service was disabled while lightweight system health monitoring remained active.

The Raspberry Pi Zero W remained operational for more than 37 hours without the dashboard workload.

This observation suggested a possible relationship between the dashboard workload and the failures, although it did not establish which part of the workload was responsible.

An independent remote diagnostic collector was implemented on a Raspberry Pi 4.

Application-stage events were transmitted over UDP to the collector, allowing diagnostic evidence to survive a complete failure of the monitored device.

Instrumentation was added around:

- Dashboard process startup and termination.
- COSY BARO API requests.
- DHT22 API requests.
- Image rendering.
- E-paper initialization.
- Physical display updates.
- E-paper sleep operations.

A manual PNG preview confirmed that application-stage events were successfully received by the remote collector.

### Relevant commits

| Commit | Description |
|---|---|
| `2f2d7bc` | Add system health monitoring and remote diagnostic receiver sources |
| `7033828` | Add UDP application-stage instrumentation |
| `bef93c1` | Add preview mode to the dashboard refresh loop |

## 2026-11-23 — First preview isolation test

At 00:43:51, an automated preview-only test was started.

The dashboard continued to perform sensor API requests and image rendering, but physical e-paper initialization and display updates were disabled.

The final successful refresh completed at 02:35:49.

The next refresh began at 02:40:49.

The final application-stage events were:

```text
PROCESS_START
DASHBOARD_START
COSY_BARO_FETCH_START
COSY_BARO_FETCH_DONE
DHT22_FETCH_START
```

No subsequent application-stage events were received.

The system had failed approximately 1 hour and 57 minutes after the preview test began.

### Significance

This failure demonstrated that active SPI communication and physical e-paper updates were not required to reproduce the system freeze.

The investigation therefore shifted toward other parts of the dashboard workload.

## 2026-11-28 — First preview failure discovered

The Raspberry Pi Zero W was found to be unresponsive.

SSH, ICMP, and ARP checks confirmed that normal network communication was unavailable.

The activity LED remained continuously illuminated.

The system was recovered through a physical power cycle.

The final local system health measurements preceding the failure showed:

- No obvious memory exhaustion.
- Low system load.
- No recorded network interface errors or dropped packets.

The previous failure could not be reconstructed from the current boot's kernel log.

More detailed instrumentation was therefore added around the DHT22 data retrieval process.

The additional diagnostic stages covered:

- Cache reads.
- HTTPS request execution.
- JSON decoding.
- Measurement validation.
- Temporary cache file writes.
- Atomic cache replacement.
- Error handling and fallback behavior.

### Relevant commit

| Commit | Description |
|---|---|
| `9feef38` | Add detailed UDP diagnostics for DHT22 data fetching and caching |

## 2026-11-28 — Second preview isolation test

At 15:54:16, a second automated preview-only test was started.

The hardware configuration and dashboard behavior remained unchanged apart from the additional diagnostic instrumentation.

The objective was to identify the specific application stage immediately preceding another failure.

## 2026-11-29 — Second preview failure

The final successful refresh completed at 16:54:11.

The next refresh began at 16:59:11.

The final application-stage events included:

```text
DHT22_FETCH_START
DHT22_CACHE_READ_START
DHT22_CACHE_READ_DONE
DHT22_HTTP_START
```

No corresponding `DHT22_HTTP_DONE` event was received.

The system had operated for approximately 25 hours and 5 minutes before failing.

### Significance

The additional instrumentation narrowed the observed failure window to the execution of the DHT22 HTTPS request.

However, the application-stage logs could not establish whether the underlying failure involved Python, the networking stack, wireless firmware, the kernel, or hardware.

## 2026-11-30 — Independent heartbeat diagnostics

The second preview failure was discovered during a subsequent connectivity check.

The system again required a physical power cycle.

A more comprehensive diagnostic strategy was established.

The planned diagnostic channels included:

- Independent UDP system heartbeats.
- Independent UART heartbeats.
- Continuous serial console capture.
- Targeted network packet capture.
- An isolated HTTPS stress workload.

An independent UDP heartbeat process was implemented.

The process transmitted system health measurements once per second to the Raspberry Pi 4 without continuously writing diagnostic data to the Zero W's SD card.

Collected measurements included:

- CPU utilization.
- I/O wait.
- Interrupt activity.
- Available memory.
- System load.
- Running and blocked processes.
- CPU temperature.
- Network interface statistics.
- Monotonic timestamps and sequence numbers.

The heartbeat service was enabled at 22:11:07.

### Relevant commit

| Commit | Description |
|---|---|
| `eb657e6` | Add remote system heartbeat diagnostics for Raspberry Pi Zero W |

## 2026-12-01 — Baseline monitoring

The Raspberry Pi Zero W continued operating without the dashboard workload.

Remote heartbeat measurements showed stable memory availability, low average CPU utilization, and normal operating temperatures.

Occasional short CPU and I/O activity spikes were observed, but no sustained resource exhaustion or system failure occurred.

The baseline monitoring period continued into the following day.

## 2026-12-02 — Baseline test completed

The baseline test concluded after approximately 47 hours and 14 minutes of remote heartbeat monitoring.

| Metric | Result |
|---|---:|
| Expected heartbeat messages | 170,034 |
| Received heartbeat messages | 170,028 |
| Missing sequence numbers | 6 |
| Delivery rate | 99.9965% |
| Average CPU utilization | 2.21% |
| Minimum available memory | 380.07 MiB |
| Average CPU temperature | 37.78 °C |
| Maximum CPU temperature | 40.6 °C |
| Recorded network interface errors | 0 |
| Observed system freezes | 0 |

No progressive memory exhaustion was observed.

The baseline demonstrated that the system could remain operational for an extended period without the dashboard workload.

The baseline evidence was subsequently archived on the Raspberry Pi 4.

See [Baseline test](baseline-test.md) for the detailed results.

## 2026-12-02 — Hardware-assisted UART diagnostics

A Raspberry Pi Debug Probe was connected between the Raspberry Pi Zero W's GPIO UART interface and the Raspberry Pi 4 diagnostic collector.

The serial connection was configured for 115200 baud.

After correcting an initial UART wiring error, the following functionality was verified:

- Boot console output.
- Interactive serial login.
- Bidirectional UART communication.
- Continuous remote serial logging.

An independent UART heartbeat process was then implemented on the Zero W.

Unlike the UDP heartbeat, this diagnostic channel did not depend on the wireless network interface.

The Raspberry Pi 4 continuously recorded serial output, including potential kernel diagnostic messages.

A partial-line timeout was also implemented in the UART receiver to preserve incomplete serial messages.

### Relevant commits

| Commit | Description |
|---|---|
| `8f07429` | Add rotating UART diagnostic receiver for Raspberry Pi Zero W |
| `9be82d7` | Add independent UART heartbeat for Raspberry Pi Zero W |
| `605c0b4` | Flush incomplete UART diagnostic lines after inactivity timeout |

See [Hardware setup](hardware-setup.md) and [Diagnostic architecture](diagnostic-architecture.md).

## 2026-12-02 — HTTPS endpoint investigation

The DHT22 HTTPS endpoint and its server-side implementation were examined.

The endpoint performed physical DHT22 sensor reads through a single-worker application service.

Occasional HTTP 503 responses were identified as a possible normal application-level failure mode when sensor measurements could not be obtained.

These responses did not independently explain a complete operating system freeze.

Targeted TCP packet capture was enabled on the Raspberry Pi 4 to record HTTPS traffic between the Zero W and the sensor endpoint.

The packet capture operated independently of the monitored device and used rotating capture files.

## 2026-12-02 — Isolated HTTPS stress test A

A standalone HTTPS stress-test application was implemented.

The application repeatedly requested DHT22 measurements using the existing HTTPS endpoint.

It deliberately excluded:

- COSY BARO requests.
- Dashboard image rendering.
- E-paper initialization.
- SPI communication.
- GPIO display operations.
- Measurement cache writes.

A 30-second delay was applied after each completed request.

A short manual validation test completed four successful requests.

At 23:08:51, the extended stress-test service was started using the original core voltage configuration.

### Relevant commit

| Commit | Description |
|---|---|
| `b18e771` | Add isolated DHT22 HTTPS stress test for Raspberry Pi Zero W |

## 2026-12-03 — Kernel panic captured

At 02:01:18, HTTPS request 332 completed successfully.

At 02:01:48, request 333 began.

Both independent heartbeat channels stopped shortly afterward.

The UART diagnostic receiver captured a kernel paging fault followed by a fatal kernel panic.

Key diagnostic messages included:

```text
Unable to handle kernel paging request at virtual address c0fe9ab8

Internal error: Oops: 8000000d [#1] ARM

Workqueue: brcmf_wq/mmc1:0001:1 brcmf_sdio_dataworker [brcmfmac]

Kernel panic - not syncing: Fatal exception in interrupt
```

The affected system was running Linux kernel `6.1.21+ #1642` on the BCM2835 platform.

The final remote system health measurements showed no obvious resource exhaustion or excessive temperature.

| Metric | Final recorded value |
|---|---:|
| CPU utilization | 2.97% |
| I/O wait | 0% |
| System load | 0.01 |
| Available memory | Approximately 377.6 MiB |
| CPU temperature | 38.5 °C |
| Blocked processes | 0 |
| Network interface errors | 0 |

Stress test A had completed 332 successful requests over approximately 2 hours and 53 minutes.

### Significance

This was the decisive diagnostic breakthrough.

The independent UART channel established that the failure was a kernel panic rather than merely a loss of wireless connectivity or an application-level exception.

The isolated workload also demonstrated that dashboard rendering, physical display updates, and measurement cache writes were not required to reproduce the failure.

See [Kernel panic analysis](kernel-panic-analysis.md).

## 2026-12-03 — Packet capture correlation

The network packet capture preceding the kernel panic was examined.

The final HTTPS connection showed:

- Successful TCP connection establishment.
- Client data consistent with the beginning of a TLS handshake.
- Acknowledgement from the server.
- Transmission of server-side TLS data.
- No subsequent client acknowledgements.
- Repeated server retransmissions.

The server-side application logs contained no completed HTTP request corresponding to request 333.

The available evidence placed the failure during the apparent TLS handshake, before a completed HTTP request was recorded by the application server.

The packet capture did not establish which individual packet, if any, triggered the kernel fault.

See [Packet capture analysis](packet-capture-analysis.md).

## 2026-12-03 — Evidence preservation

Before recovering the failed device, the diagnostic evidence was archived on the Raspberry Pi 4.

The archive included:

- Application-stage events.
- UDP system heartbeat logs.
- UART heartbeat and kernel console logs.
- HTTPS packet captures.

This preserved the evidence independently of subsequent experiments and configuration changes.

## 2026-12-03 — Investigation of related upstream reports

Existing Raspberry Pi kernel issue reports and community discussions were examined.

A relevant upstream report was identified:

[Raspberry Pi Linux issue #5572](https://github.com/raspberrypi/linux/issues/5572)

The report described kernel instability on Raspberry Pi Zero W hardware and discussed a small core voltage increase as a possible mitigation.

A separate community discussion contained a closely matching kernel fault signature.

[Raspberry Pi Forums — Zero W Unable to Boot](https://forums.raspberrypi.com/viewtopic.php?p=2356634)

These reports provided a testable mitigation hypothesis.

They did not independently establish that the investigated device had the same underlying fault.

## 2026-12-03 — Controlled voltage adjustment

The original boot configuration was backed up.

The following setting was added:

```ini
over_voltage=2
```

The Raspberry Pi Zero W was rebooted.

The reported core voltage changed from 1.3500 V to 1.4000 V.

No intentional CPU frequency increase was applied.

The existing hardware, operating system, kernel, wireless configuration, and stress-test application were retained.

The objective was to evaluate whether the small voltage adjustment was associated with improved stability under the previously failing workload.

## 2026-12-03 — Diagnostic log capacity adjustment

Before the comparative stress test, the remote application-stage log capacity was increased.

The maximum size of each rotating event log was increased from 1 MiB to 10 MiB.

Two rotated backups were retained.

This change affected the remote diagnostic collector rather than the HTTPS workload running on the Zero W.

### Relevant commit

| Commit | Description |
|---|---|
| `7fee09e` | Increase UDP diagnostic log capacity for extended stress testing |

## 2026-12-03 — Isolated HTTPS stress test B

At 21:09:20, the comparative HTTPS stress-test service was started.

The stress-test application began at 21:09:23.

The planned test duration was 72 hours.

The request interval, HTTPS endpoint, hardware, and application workload were retained from test A.

Independent UDP heartbeat monitoring, UART diagnostics, and network packet capture remained active.

The intentional device configuration difference was the core voltage adjustment.

## 2026-12-05 — Comparative stress test completed early

At 14:34:15, stress test B was manually stopped.

The system had remained operational for approximately 41 hours and 25 minutes.

| Metric | Test A | Test B |
|---|---:|---:|
| Reported core voltage | 1.3500 V | 1.4000 V |
| Test duration | 2 h 53 min | 41 h 25 min |
| Completed requests | 332 | 4,770 |
| Successful requests | 332 | 4,767 |
| Handled request failures | 0 | 3 |
| Observed kernel panics | 1 | 0 |

The three handled failures in test B consisted of:

- One connection timeout.
- Two HTTP 503 responses.

The system recovered from each request failure and continued operating.

The final in-progress request was interrupted by the intentional service stop and is excluded from the completed-request totals.

The test was stopped before the planned 72-hour duration to allow normal dashboard operation to resume.

The observed stability improvement was substantial, but the result does not constitute definitive root-cause verification or a completed 72-hour stability test.

See [HTTPS stress testing](https-stress-test.md).

## 2026-12-05 — Thermal assessment

The extended stress-test heartbeat data was analyzed.

The recorded CPU temperatures were:

| Metric | Temperature |
|---|---:|
| Minimum | 34.2 °C |
| Average | 38.67 °C |
| Maximum | 40.6 °C |

No heatsink or active cooling was used.

The observed temperatures did not indicate an immediate need for additional cooling under the tested conditions.

The decision was made to evaluate thermal behavior inside the final enclosure before adding a heatsink.

## 2026-12-05 — Final stress-test archive

The comparative stress-test evidence was archived on the Raspberry Pi 4.

The archive contained approximately 206 MiB of diagnostic data across 23 data files.

SHA-256 checksums were generated and verified successfully for all 23 files.

The archive preserves the copied evidence but is not an atomic snapshot of all diagnostic channels.

Raw diagnostic archives remain outside the public Git repository.

## 2026-12-05 — Return to normal dashboard operation

At 15:00:20, the production e-paper dashboard service was started.

The first complete refresh cycle finished successfully at 15:00:35.

Remote application-stage diagnostics confirmed:

- Successful COSY BARO data retrieval.
- Successful DHT22 HTTPS data retrieval.
- Successful measurement validation and cache replacement.
- Successful image rendering.
- Successful e-paper initialization.
- Successful physical display update.
- Successful display sleep operation.
- Successful dashboard process termination.

Both independent heartbeat channels continued operating.

Automatic dashboard startup through systemd was subsequently enabled.

The original Raspberry Pi Zero W remained in use.

## 2026-12-05 — Application functionality verification

Following the return to normal operation, the existing application test suite was executed.

All 44 unit tests passed.

Atmospheric pressure history was also examined using real measurements collected during normal operation.

The history contained 43 valid measurements spanning 4 hours and 12 minutes.

The calculated pressure trend was falling.

The corresponding trend arrow was confirmed on the physical e-paper display.

This completed the functional verification of the existing pressure trend implementation.

## Investigation outcome

The investigation established the following progression:

1. Recurring system freezes were observed during normal dashboard operation.
2. Extended baseline monitoring demonstrated stable operation without the dashboard workload.
3. Preview-only testing reproduced the failure without physical display updates.
4. Detailed application-stage instrumentation narrowed the observed failure window to HTTPS execution.
5. An isolated HTTPS workload reproduced the failure without the complete dashboard application.
6. Independent UART diagnostics captured a fatal kernel panic.
7. Packet capture correlated the failure with an incomplete HTTPS connection.
8. Existing upstream reports provided a voltage adjustment hypothesis.
9. Comparative testing demonstrated substantially improved observed stability.
10. The original hardware was returned to normal dashboard operation.

## Remaining work

- Continue long-term stability monitoring during normal operation.
- Complete the final enclosure.
- Evaluate temperatures inside the enclosure.
- Review diagnostic retention requirements.
- Reduce diagnostic overhead once sufficient operational confidence has been established.
- Consider automatic recovery mechanisms after the remaining stability evaluation.

The precise underlying cause of the kernel fault remains unresolved.

The voltage adjustment is documented as a promising mitigation supported by the observed comparative test results.

---

[Back to investigation overview](README.md)
