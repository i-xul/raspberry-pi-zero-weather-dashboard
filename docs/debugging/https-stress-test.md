# Isolated HTTPS Stress Testing

[Back to investigation overview](README.md)

## Overview

Two isolated HTTPS stress tests were performed to investigate recurring Raspberry Pi Zero W system freezes.

Previous application-stage diagnostics had identified DHT22 HTTPS request execution as the final observed operation before a system failure.

The purpose of the isolated workload was to reproduce the failure without the complete weather dashboard application, physical e-paper updates, image rendering, or measurement cache writes.

The first extended stress test reproduced the failure and resulted in a captured kernel panic.

The second extended stress test evaluated a small core voltage adjustment while retaining the original hardware and HTTPS workload.

## Background

The investigation initially focused on the complete e-paper dashboard application.

Two preview-only isolation tests subsequently reproduced the system freeze without initializing or updating the physical display.

The first preview test failed after approximately 1 hour and 57 minutes.

The second preview test failed after approximately 25 hours and 5 minutes.

Additional application-stage instrumentation identified the following event as the final observed operation during the second preview failure:

```text
DHT22_HTTP_START
```

No corresponding HTTP completion event was received.

This observation motivated the development of an isolated HTTPS workload.

The objective was not to demonstrate that HTTPS itself was defective, but to determine whether the network workload could reproduce the underlying system failure independently of the remaining dashboard components.

## Test objectives

The isolated stress tests were designed to:

- Reproduce the previously observed system freeze.
- Remove unrelated dashboard operations from the test workload.
- Preserve the original HTTPS endpoint and client library.
- Capture application activity immediately before a failure.
- Monitor operating system health independently of the test process.
- Capture kernel diagnostic output through an independent UART connection.
- Correlate application events with server-side network traffic.
- Evaluate a controlled core voltage adjustment.
- Compare observed stability under equivalent HTTPS workloads.

## Test environment

| Parameter | Configuration |
|---|---|
| Monitored device | Raspberry Pi Zero W |
| SoC | Broadcom BCM2835 |
| CPU architecture | ARMv6 |
| Memory | 512 MB |
| Operating system | Raspberry Pi OS Bullseye, 32-bit |
| Linux kernel | `6.1.21+ #1642` |
| HTTPS client | Python Requests |
| Requests version | 2.25.1 |
| Network interface | Integrated Wi-Fi |
| Power supply | Samsung EP-TA200, nominal 5 V / 2 A |
| Storage | Original 64 GB microSD card |
| Physical display | Connected but not updated |
| Additional cooling | None |
| Diagnostic collector | Raspberry Pi 4 |

The same Raspberry Pi Zero W, power supply, USB power cable, microSD card, operating system, kernel, wireless configuration, and HTTPS endpoint were retained for both extended tests.

The intentional device configuration difference was the core voltage setting.

The diagnostic collector's event-log retention capacity was increased before test B.

The planned test duration was also increased, without changing the request interval or the HTTPS request implementation.

## Workload isolation

The standalone test application performs repeated HTTPS requests to the existing DHT22 measurement endpoint.

The following operations were deliberately excluded:

- COSY BARO API requests.
- Atmospheric pressure history processing.
- Dashboard image rendering.
- Pillow-based display composition.
- PNG preview generation.
- E-paper driver initialization.
- Physical display updates.
- SPI communication.
- GPIO display operations.
- Measurement cache reads and writes.

The physical e-paper display remained connected to the Raspberry Pi Zero W.

The test therefore excludes active display communication but does not independently exclude every possible electrical interaction involving connected hardware.

## DHT22 HTTPS endpoint

The existing DHT22 measurement endpoint was retained throughout the investigation.

An illustrative endpoint URL is:

```text
https://sensor.example.com/api/lab_temp
```

The actual deployment-specific URL is read from the local configuration file and is intentionally omitted from this documentation.

The endpoint is hosted on the Raspberry Pi 4 within the local network.

Although HTTPS is used, the investigated traffic does not require an external internet connection.

The server-side request path consists of:

```mermaid
flowchart LR
    CLIENT["Raspberry Pi Zero W"]
    WIFI["Local Wi-Fi / LAN"]
    NGINX["Nginx HTTPS endpoint"]
    UWSGI["uWSGI application worker"]
    APP["Python sensor application"]
    SENSOR["DHT22 sensor"]

    CLIENT --> WIFI
    WIFI --> NGINX
    NGINX --> UWSGI
    UWSGI --> APP
    APP --> SENSOR
```

The application performs a physical DHT22 sensor read for each incoming measurement request.

The sensor-reading implementation supports repeated attempts when a measurement cannot be obtained.

The inspected implementation used:

- Up to four sensor-reading attempts.
- A two-second delay between retry attempts.
- A single application worker.
- A new sensor instance for each measurement operation.
- Sensor cleanup after the operation.

The endpoint returns HTTP 503 when a valid measurement cannot be obtained.

An illustrative successful response is:

```json
{
  "status": "ok",
  "temperature": 25.0,
  "humidity": 34.6
}
```

Occasional HTTP 503 responses are therefore an expected application-level failure mode.

Such responses should be handled by the HTTPS client without causing a complete operating system failure.

No intentional changes were made to the server-side sensor implementation during the comparative stress tests.

## Stress-test implementation

The standalone stress-test application is maintained in:

```text
diagnostics/zero/dht22_stress_test.py
```

It was introduced in commit:

```text
b18e771
```

Commit description:

```text
Add isolated DHT22 HTTPS stress test for Raspberry Pi Zero W
```

The implementation uses Python standard-library components and the existing Requests dependency.

The HTTPS endpoint is obtained from the `dht22_url` setting in:

```text
config.local.json
```

This configuration file remains excluded from Git.

### Request execution

Each test iteration performs the following operations:

1. Increment the request sequence number.
2. Record the start of the HTTPS request.
3. Execute an HTTPS GET request.
4. Record the returned HTTP status and elapsed request time.
5. Check the HTTP response status.
6. Decode the JSON response.
7. Validate the returned measurement values.
8. Record success or a handled failure.
9. Record request completion and cumulative counters.
10. Wait before beginning the next request.

The request timeout configuration is:

```python
HTTP_TIMEOUT = (5, 12)
```

The first value specifies the connection timeout.

The second value specifies the read timeout.

These timeout values do not constitute a strict maximum total request duration.

DNS resolution, connection attempts, response behavior, and other networking operations may affect the actual elapsed time.

### Measurement validation

A successful request must return:

- An acceptable HTTP response status.
- Valid JSON data.
- A successful application status.
- A finite numeric temperature.
- A finite numeric relative humidity value.
- Relative humidity between 0 and 100 percent.

Invalid responses are treated as handled request failures.

The test continues after ordinary handled HTTP, connection, JSON, or measurement validation errors.

### Request interval

Both extended stress tests used a 30-second delay after each completed request.

This interval was selected to increase the frequency of HTTPS activity without continuously requesting measurements from the physical DHT22 sensor.

The delay also limits unnecessary load on the single-worker server-side application.

The actual interval between request starts includes both the configured delay and the time required to complete the preceding request.

Consequently, the workload does not produce exactly 120 requests per hour.

A theoretical upper limit of approximately 120 requests per hour applies when request execution time is ignored.

The actual request rate is lower.

### Connection behavior

The stress test uses repeated calls to `requests.get()` rather than maintaining an explicitly persistent Requests session.

This produces repeated connection establishment and HTTPS negotiation under the observed test conditions.

The standalone stress-test process remains running between requests.

This differs from the production dashboard, which launches a new Python subprocess for each refresh cycle.

The isolated test therefore reproduces the relevant HTTPS activity without exactly reproducing the complete production process lifecycle.

## Application-stage instrumentation

The stress test uses the existing UDP diagnostic helper:

```text
src/udp_diagnostics.py
```

Each diagnostic message includes a process identifier and a monotonic timestamp.

The principal stress-test events are:

```text
DHT22_STRESS_START
DHT22_STRESS_HTTP_START
DHT22_STRESS_HTTP_DONE
DHT22_STRESS_JSON_START
DHT22_STRESS_JSON_DONE
DHT22_STRESS_SUCCESS
DHT22_STRESS_ERROR
DHT22_STRESS_REQUEST_FINISHED
DHT22_STRESS_INTERRUPTED
DHT22_STRESS_FINISHED
```

Individual request events include the request sequence number.

Completion events include cumulative success and failure counters.

HTTP completion events include the returned HTTP status and elapsed request time.

An illustrative successful request sequence is:

```text
DHT22_STRESS_HTTP_START seq=1
DHT22_STRESS_HTTP_DONE seq=1 status=200 elapsed_s=0.693
DHT22_STRESS_JSON_START seq=1
DHT22_STRESS_JSON_DONE seq=1
DHT22_STRESS_SUCCESS seq=1 temperature=25.0 humidity=34.6
DHT22_STRESS_REQUEST_FINISHED seq=1 successful=1 failed=0
```

These messages are transmitted to the independent Raspberry Pi 4 collector over UDP.

UDP delivery is best-effort.

The absence of an individual event does not independently prove that the corresponding operation was never executed.

## Independent monitoring

Both extended stress tests were monitored using multiple diagnostic channels.

| Diagnostic channel | Purpose |
|---|---|
| UDP application-stage events | Track individual HTTPS requests |
| Independent UDP heartbeat | Monitor operating system health and network activity |
| Independent UART heartbeat | Monitor system activity without relying on Wi-Fi |
| UART kernel console | Capture kernel warnings, faults, and panic messages |
| Server-side TCP packet capture | Observe HTTPS connection behavior |
| Local system health monitor | Preserve supplementary local measurements |
| Nginx access and error logs | Correlate completed server-side HTTP requests |
| uWSGI application logs | Correlate sensor application execution |

The diagnostic collector remains operational independently of the monitored Zero W.

The UART connection was particularly important because a failure involving the wireless subsystem could interrupt every network-based diagnostic channel.

See [Diagnostic architecture](diagnostic-architecture.md) and [Hardware setup](hardware-setup.md).

## systemd service configuration

The extended stress tests were managed using:

```text
dht22-stress-test.service
```

The service was deliberately not enabled for automatic startup.

It was intended for manually initiated diagnostic experiments.

An illustrative version of the final service configuration is:

```ini
[Unit]
Description=Isolated DHT22 HTTPS stress test
Wants=network-online.target
After=network-online.target
Conflicts=epaper-dashboard.service epaper-preview-test.service

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/raspberry-pi-zero-weather-dashboard
ExecStart=/usr/bin/python3 -u /home/pi/raspberry-pi-zero-weather-dashboard/diagnostics/zero/dht22_stress_test.py --interval 30 --duration 259200
Restart=no
RuntimeMaxSec=73h
TimeoutStopSec=15
StandardOutput=null
StandardError=journal
NoNewPrivileges=true

[Install]
WantedBy=multi-user.target
```

The username and deployment paths in this example are illustrative.

The actual service uses the corresponding local deployment values.

### Service isolation

The stress-test service explicitly conflicts with:

```text
epaper-dashboard.service
epaper-preview-test.service
```

This prevents the isolated stress workload from intentionally running alongside the production dashboard or preview-only test service.

The diagnostic heartbeat and local monitoring services remain active.

### Runtime limits

The initial extended stress test used:

```text
Application duration: 86400 seconds
systemd runtime limit: 25 hours
```

Before test B, these limits were increased to:

```text
Application duration: 259200 seconds
systemd runtime limit: 73 hours
```

The application duration corresponds to 72 hours.

The additional systemd runtime allowance provides an external termination safeguard if the application does not exit within its intended duration.

The original service configuration was backed up before the runtime limits were changed.

The updated configuration was validated using `systemd-analyze verify`.

### Restart policy

Automatic restart was disabled:

```ini
Restart=no
```

This was intentional.

Automatically restarting a failed stress-test process could obscure the original failure and complicate interpretation of request counters.

A hardware watchdog was also deliberately not enabled during the investigation.

The objective was to preserve the original failure state and its diagnostic evidence.

## Manual validation test

Before starting the first extended stress test, a short manual validation was performed on 2026-12-02.

The application was executed with:

```bash
python3 diagnostics/zero/dht22_stress_test.py \
    --interval 30 \
    --duration 120
```

The test completed four successful HTTPS requests.

| Request | HTTP status | Elapsed request time |
|---|---:|---:|
| 1 | 200 | 0.709 s |
| 2 | 200 | 0.666 s |
| 3 | 200 | 0.667 s |
| 4 | 200 | 3.051 s |

The average recorded request time was approximately 1.273 seconds.

The total application runtime was approximately 120 seconds.

The following diagnostic behavior was verified:

- Application-stage events were received by the remote collector.
- All four HTTPS requests completed successfully.
- Four TCP connection establishment attempts were observed.
- UDP heartbeat monitoring continued.
- UART heartbeat monitoring continued.
- The application produced a normal completion summary.

This established that the isolated workload and diagnostic infrastructure were operational before the extended experiment.

## Stress test A — Original core voltage

### Configuration

| Parameter | Value |
|---|---|
| Core voltage configuration | Original default |
| Reported core voltage | 1.3500 V |
| Request delay | 30 seconds |
| Planned duration | 24 hours |
| Automatic restart | Disabled |
| Physical display updates | Disabled |

The reported voltage was verified during the subsequent recovery and configuration inspection.

The original boot configuration did not contain the later `over_voltage=2` adjustment.

### Test period

All local timestamps use Eastern European Time (EET, UTC+02:00).

| Event | Timestamp |
|---|---|
| Service started | 2026-12-02 23:08:51 |
| Application started | 2026-12-02 23:08:54 |
| Final successful request | 2026-12-03 02:01:18 |
| Final request started | 2026-12-03 02:01:48 |
| Kernel panic captured | 2026-12-03 02:01:49 |
| Observed duration | Approximately 2 h 53 min |

The application process identifier was 808.

### Final successful request

Request 332 completed successfully.

The recorded HTTP response status was 200.

The elapsed request time was approximately 0.663 seconds.

The cumulative counters were:

```text
successful=332
failed=0
```

The application then waited for the configured interval before starting the next request.

### Failure sequence

At approximately 02:01:48, request 333 began.

The final application-stage event was:

```text
DHT22_STRESS_HTTP_START seq=333
```

The corresponding sender monotonic timestamp was:

```text
14773.311
```

No subsequent HTTP completion or request completion event was received.

Both independent heartbeat channels stopped shortly afterward.

The UART receiver captured a kernel paging fault followed by a fatal kernel panic.

The kernel output included:

```text
Unable to handle kernel paging request at virtual address c0fe9ab8

Internal error: Oops: 8000000d [#1] ARM

Workqueue: brcmf_wq/mmc1:0001:1 brcmf_sdio_dataworker [brcmfmac]

Kernel panic - not syncing: Fatal exception in interrupt
```

The captured kernel monotonic timestamps included:

```text
14773.639421  Beginning of kernel fault report
14773.963892  Fatal kernel panic
```

The beginning of the captured fault report occurred approximately 0.328 seconds after the final HTTP start event.

The fatal panic message occurred approximately 0.653 seconds after that event.

These intervals are calculated using monotonic timestamps originating from the same system boot.

The intervals describe the temporal relationship between the observed events.

They do not independently establish the exact instruction or network packet that caused the fault.

### Final system health measurements

The final received UDP heartbeat contained:

| Metric | Recorded value |
|---|---:|
| CPU utilization | 2.97% |
| I/O wait | 0% |
| One-minute load average | 0.01 |
| Available memory | 386,692 KiB |
| Available memory | Approximately 377.6 MiB |
| CPU temperature | 38.5 °C |
| Running processes | 1 |
| Blocked processes | 0 |
| Scheduling delay | Approximately 1.14 ms |
| Network interface errors | 0 |
| Network interface dropped packets | 0 |

No obvious resource exhaustion or excessive temperature was observed immediately before the failure.

The absence of these conditions does not exclude transient electrical or kernel-level faults.

### Network correlation

The server-side packet capture showed that the final TCP connection was established successfully.

The connection progressed into an exchange consistent with a TLS handshake.

The server transmitted additional data, but no subsequent client acknowledgement was observed.

The server then retransmitted unacknowledged TCP data.

No completed HTTP request corresponding to request 333 was found in the inspected Nginx or uWSGI logs.

The available evidence therefore places the failure during the apparent TLS handshake rather than during a completed sensor measurement request.

See [Packet capture analysis](packet-capture-analysis.md) for the detailed network sequence.

### Test A outcome

| Metric | Result |
|---|---:|
| Requests started | 333 |
| Completed requests | 332 |
| Successful requests | 332 |
| Handled request failures | 0 |
| Interrupted requests | 1 |
| Observed kernel panics | 1 |
| Normal completion summary | No |
| Termination | Fatal kernel panic |

The successful completion rate among completed requests was 100%.

This figure does not imply that the workload was stable.

The final request was interrupted by a fatal system failure and is recorded separately.

The test reproduced the previously observed failure without requiring the complete dashboard application.

## Mitigation hypothesis

Following the captured kernel panic, existing Raspberry Pi kernel issue reports and community discussions were investigated.

A relevant upstream report was identified:

[Raspberry Pi Linux issue #5572](https://github.com/raspberrypi/linux/issues/5572)

A closely matching kernel fault signature was also found in a Raspberry Pi community discussion:

[Raspberry Pi Forums — Zero W Unable to Boot](https://forums.raspberrypi.com/viewtopic.php?p=2356634)

These reports discussed a small core voltage increase as a possible mitigation for instability affecting Raspberry Pi Zero W hardware.

The reports provided a testable hypothesis rather than definitive proof that the investigated device had the same underlying fault.

The selected configuration adjustment was:

```ini
over_voltage=2
```

The original boot configuration was backed up before the setting was added.

The device was then rebooted and its reported operating configuration inspected.

| Measurement | Before adjustment | After adjustment |
|---|---:|---:|
| Reported core voltage | 1.3500 V | 1.4000 V |
| Observed ARM clock | Approximately 1 GHz | Approximately 1 GHz |

The reported core voltage increased by 0.0500 V.

No intentional CPU frequency increase was applied.

The adjustment was evaluated specifically for the investigated device.

It is not presented as a universal recommendation for Raspberry Pi Zero W hardware.

See [Resolution and mitigation](resolution.md).

## Controlled comparison

The second extended test retained the previously failing HTTPS workload.

### Retained variables

The following variables were intentionally retained:

- Original Raspberry Pi Zero W.
- Original BCM2835 processor.
- Original power supply.
- Original USB power cable.
- Original microSD card.
- Existing operating system.
- Existing Linux kernel.
- Existing wireless firmware.
- Existing Wi-Fi configuration.
- Existing wireless power-saving configuration.
- Existing HTTPS client implementation.
- Existing HTTPS endpoint.
- Existing server-side sensor implementation.
- Existing request timeout configuration.
- Existing 30-second request delay.
- Existing physical display connection.
- Independent diagnostic monitoring.

No replacement hardware or operating system upgrade was introduced between the two extended tests.

### Intentional changes

The following changes were made before test B:

| Change | Purpose |
|---|---|
| `over_voltage=2` | Evaluate the core voltage mitigation hypothesis |
| Planned duration increased from 24 to 72 hours | Allow a longer stability observation |
| systemd runtime limit increased from 25 to 73 hours | Match the extended experiment |
| Remote event-log rotation increased from 1 to 10 MiB per file | Preserve the larger diagnostic dataset |

Only the core voltage adjustment intentionally changed the device's electrical operating configuration.

The runtime and remote storage changes supported the extended experiment without changing the HTTPS request implementation.

The device was rebooted to apply the voltage setting.

A reboot itself resets operating system state and must also be considered when interpreting the comparison.

Ambient temperature, wireless interference, and server-side activity were not independently controlled.

The comparison is therefore a controlled field experiment rather than a fully controlled laboratory experiment.

## Stress test B — Increased core voltage

### Configuration

| Parameter | Value |
|---|---|
| Core voltage configuration | `over_voltage=2` |
| Reported core voltage | 1.4000 V |
| Request delay | 30 seconds |
| Planned duration | 72 hours |
| Automatic restart | Disabled |
| Physical display updates | Disabled |

Before starting the test, all independent diagnostic services were verified as operational.

The remote packet capture service remained active.

The production dashboard and preview-only test services remained inactive.

### Test period

| Event | Timestamp |
|---|---|
| Service started | 2026-12-03 21:09:20 |
| Application started | 2026-12-03 21:09:23 |
| Final completed request | 2026-12-05 14:33:44 |
| Final request started | 2026-12-05 14:34:14 |
| Service manually stopped | 2026-12-05 14:34:15 |
| Analyzed application interval | 41 h 24 min 52 s |

The application process identifier was 545.

The same application implementation was used as in test A.

### Initial request

The first request completed successfully.

The recorded HTTP response status was 200.

The elapsed request time was approximately 3.084 seconds.

The independent UDP and UART heartbeat channels continued operating.

The remote packet capture also continued recording matching HTTPS traffic.

### Intermediate observation

An inspection on 2026-12-05 at approximately 14:31 showed that the system had remained operational for more than 41 hours.

At that point, the cumulative application counters were:

```text
Completed requests: 4765
Successful requests: 4762
Handled failures: 3
```

Both heartbeat channels remained active.

The UART heartbeat continued reporting the same Linux boot identifier.

The inspected system health measurements showed no obvious resource exhaustion.

All four remote diagnostic collector services remained active.

### Handled request failures

Three handled request failures occurred during test B.

| Request | Timestamp | Failure | Recorded elapsed time |
|---|---|---|---:|
| 23 | 2026-12-03 21:20:55 | Connection timeout | 5.041 s |
| 269 | 2026-12-03 23:29:07 | HTTP 503 | 7.713 s |
| 299 | 2026-12-03 23:44:58 | HTTP 503 | 7.737 s |

All three occurred within the first three hours of the test.

The HTTP 503 responses are consistent with the server-side application's known sensor-reading failure behavior.

The exact cause of these individual HTTP 503 responses was not independently verified against the corresponding server logs.

The cause of the connection timeout was also not established.

The application handled all three failures and continued executing subsequent requests.

No system restart or kernel panic was observed in association with these failures.

### Manual termination

The test was intentionally stopped before reaching its planned 72-hour duration.

The final completed request was request 4770.

It completed successfully at approximately 14:33:44 with an elapsed HTTP request time of approximately 0.679 seconds.

Request 4771 began at approximately 14:34:14.

The systemd service was manually stopped approximately one second later.

The final in-progress request was therefore interrupted by the intentional service stop.

It is not classified as an ordinary request failure.

The application did not emit its normal final completion summary because the service was terminated rather than allowed to reach its configured duration.

The final counters were reconstructed from the remote application-stage diagnostic events.

### Final request statistics

| Metric | Result |
|---|---:|
| Requests started | 4,771 |
| HTTP responses recorded | 4,769 |
| Completed requests | 4,770 |
| Successful requests | 4,767 |
| HTTP 200 responses | 4,767 |
| HTTP 503 responses | 2 |
| Connection timeouts | 1 |
| Total handled request failures | 3 |
| Manually interrupted requests | 1 |
| Observed kernel panics | 0 |

The number of completed requests exceeds the number of recorded HTTP responses by one because the connection timeout was handled without receiving an HTTP response.

The manually interrupted final request is excluded from the completed-request total.

### Request success rate

The success rate was calculated using completed requests:

```text
Success rate = successful requests / completed requests × 100

             = 4767 / 4770 × 100

             = approximately 99.9371%
```

The corresponding handled failure rate was approximately 0.0629%.

The manually interrupted request is excluded from both calculations.

These statistics describe application-level request outcomes.

They must not be interpreted as a general hardware reliability percentage.

### HTTP response times

The recorded HTTP completion events were analyzed separately.

| Metric | Elapsed request time |
|---|---:|
| HTTP responses included | 4,769 |
| Minimum | 0.623 s |
| Average | 1.221 s |
| Median | 0.666 s |
| Maximum | 7.735 s |

The response-time dataset includes both successful HTTP responses and the two HTTP 503 responses.

It excludes the connection timeout and the manually interrupted final request because neither produced an HTTP completion event.

The reported times describe elapsed HTTPS request execution as measured by the client.

They include more than server-side sensor processing time and must not be interpreted as isolated network latency.

The higher average compared with the median indicates that slower responses affected the arithmetic mean.

A complete response-time percentile distribution was not calculated during the initial analysis.

## Thermal observations during test B

The remote heartbeat dataset was filtered using the test B application interval:

```text
2026-12-03 21:09:23 EET
2026-12-05 14:34:15 EET
```

The temperature analysis included 149,088 heartbeat records.

No malformed records were reported during this analysis.

| Temperature metric | Result |
|---|---:|
| Minimum | 34.20 °C |
| Average | 38.67 °C |
| Median | 39.00 °C |
| Maximum | 40.60 °C |

The following temperature thresholds were evaluated:

| Threshold | Heartbeat records at or above threshold |
|---|---:|
| 45 °C | 0 |
| 50 °C | 0 |
| 55 °C | 0 |
| 60 °C | 0 |
| 70 °C | 0 |

The device operated without a heatsink or active cooling.

CPU temperature was sampled approximately every ten seconds and reused in intermediate one-second heartbeat messages.

The 149,088 heartbeat records therefore do not represent the same number of independent temperature sensor readings.

The maximum observed temperature remained identical to the maximum recorded during the preceding baseline monitoring period.

The baseline and stress-test workloads were different, and ambient temperature was not independently controlled.

The measurements cannot isolate the thermal effect of the voltage increase.

They demonstrate that no excessive operating temperature was observed during the extended comparative test.

## Kernel and reboot observations

The UART diagnostic logs covering the observed test B period were inspected for kernel fault indicators, including:

```text
Kernel panic
Internal error
Oops
Unable to handle
Fatal exception
```

No matching kernel fault messages were identified during the inspection.

The UART heartbeat continued reporting the same Linux boot identifier.

The monitored device remained accessible and operational when the stress-test service was manually stopped.

No unexpected system reboot was observed.

The complete sequence continuity and scheduling statistics for the archived test B heartbeat dataset have not yet been calculated.

The available observations support the conclusion that no system-wide failure was detected during the completed test interval.

They do not establish that every diagnostic message was received.

## Comparative results

| Metric | Test A | Test B |
|---|---:|---:|
| Core voltage configuration | Default | `over_voltage=2` |
| Reported core voltage | 1.3500 V | 1.4000 V |
| Planned duration | 24 h | 72 h |
| Observed duration | 2 h 53 min | 41 h 25 min |
| Requests started | 333 | 4,771 |
| Completed requests | 332 | 4,770 |
| Successful requests | 332 | 4,767 |
| Handled request failures | 0 | 3 |
| Interrupted requests | 1 | 1 |
| Observed kernel panics | 1 | 0 |
| Termination | Kernel panic | Manual stop |

### Observed duration comparison

```mermaid
xychart-beta
    title "Observed HTTPS stress-test duration"
    x-axis ["Test A", "Test B"]
    y-axis "Hours" 0 --> 48
    bar [2.88, 41.41]
```

Test B remained operational for approximately 14.36 times the observed duration of test A.

It also completed more than fourteen times as many successful HTTPS requests.

The duration comparison describes the completed observation periods.

It must not be interpreted as a measured fourteenfold improvement in mean time between failures.

Test A ended in a failure, whereas test B was manually terminated while the system remained operational.

The eventual failure time of test B, if any, is unknown.

### Experimental interpretation

The extended operation of test B provides evidence that the voltage adjustment was associated with substantially improved observed stability under the previously failing HTTPS workload.

The result is particularly relevant because:

- The original hardware was retained.
- The original operating system and kernel were retained.
- The same HTTPS client implementation was used.
- The same endpoint and request interval were used.
- Independent diagnostic monitoring remained active.
- Ordinary request failures were handled successfully.
- No kernel panic was observed during the extended test.

However, a single failed test followed by a single longer non-failing test does not establish a definitive causal relationship.

The underlying kernel memory access failure may involve interactions between hardware operating margins, firmware, kernel behavior, and wireless subsystem activity.

A controlled reversal to the original voltage configuration was not performed.

The precise root cause remains unresolved.

## Evidence preservation

The diagnostic evidence from both extended stress tests was archived on the Raspberry Pi 4.

### Test A archive

```text
~/zero-diagnostics/archive/kernel-panic-20261203/
```

The archive contains approximately 82 MiB of diagnostic evidence.

It includes:

- Application-stage event logs.
- UDP heartbeat logs.
- UART heartbeat and kernel console logs.
- HTTPS packet captures.

The captured kernel panic was preserved before the monitored device was recovered.

A separate checksum manifest was not generated for this archive at the time of creation.

### Test B archive

```text
~/zero-diagnostics/archive/stress-test-b-20261205/
```

The final comparative stress-test archive contains approximately 206 MiB of data across 23 diagnostic files.

The archived data includes:

- Application-stage event logs.
- Rotating UDP heartbeat logs.
- Rotating UART diagnostic logs.
- Rotating HTTPS packet captures.

A SHA-256 checksum manifest was generated after the files were copied.

All 23 diagnostic files passed checksum verification.

An equivalent checksum generation procedure is:

```bash
find . -type f ! -name SHA256SUMS -print0 \
    | sort -z \
    | xargs -0 sha256sum > SHA256SUMS
```

The resulting manifest can be verified using:

```bash
sha256sum -c SHA256SUMS
```

These commands are intended to be executed inside the completed archive directory.

The checksums verify the integrity of the archived copies.

They do not prove that the original capture was complete.

The diagnostic collectors remained active during archival, so the copied files do not constitute an atomic snapshot.

Some archived records also precede or follow the exact test interval.

Analysis must therefore filter records using the relevant timestamps, process identifiers, and request sequence numbers.

## Reproducing the isolated workload

The stress-test application is available in the repository for further investigation.

Before running it:

- Configure the appropriate local HTTPS endpoint.
- Verify that the endpoint can tolerate repeated measurement requests.
- Confirm that the diagnostic collector is available.
- Ensure that the production dashboard is not running simultaneously.
- Review available diagnostic storage capacity.
- Establish an appropriate test duration.
- Preserve existing diagnostic evidence.

A short validation run can be performed using:

```bash
python3 diagnostics/zero/dht22_stress_test.py \
    --interval 30 \
    --duration 120
```

An extended experiment can be managed through the configured systemd service:

```bash
sudo systemctl start dht22-stress-test.service
```

Check whether the service is active:

```bash
systemctl is-active dht22-stress-test.service
```

Stop the experiment when required:

```bash
sudo systemctl stop dht22-stress-test.service
```

The voltage configuration used in test B is not a prerequisite for running the stress-test application.

Voltage adjustments should be evaluated separately and only when supported by a specific diagnostic hypothesis.

## Return to production operation

After test B was manually terminated, the original e-paper dashboard was returned to normal operation.

The production service was started on 2026-12-05 at 15:00:20.

The first complete refresh cycle finished successfully at approximately 15:00:35.

Physical display operation was verified.

Automatic dashboard startup through systemd was enabled.

The following diagnostic components remained active:

- Local system health monitoring.
- Independent UDP heartbeat.
- Independent UART heartbeat.
- Remote application-stage receiver.
- Remote UDP heartbeat receiver.
- Remote UART receiver.
- Targeted HTTPS packet capture.

The increased core voltage configuration remained in use.

Normal dashboard operation now provides the next observation period for evaluating long-term stability.

## Limitations

The comparative stress tests have several important limitations:

- Only one extended test was completed at each voltage configuration.
- Test A ended in a fatal kernel panic.
- Test B was manually terminated before its planned 72-hour duration.
- The eventual failure time of test B is unknown.
- A controlled reversal to the original voltage configuration was not performed.
- Ambient temperature was not independently controlled.
- Wireless interference and server-side activity were not held constant.
- External supply-voltage transients were not measured.
- The physical e-paper display remained electrically connected.
- The standalone workload does not exactly reproduce the production dashboard process lifecycle.
- HTTP response-time statistics exclude requests that did not produce an HTTP response.
- Complete archived test B heartbeat continuity statistics remain to be calculated.
- UDP diagnostic delivery is not guaranteed.
- Server-side packet capture cannot prove reception of individual packets by the Zero W.
- The underlying kernel memory access fault has not been conclusively explained.

These limitations restrict the strength of the causal conclusions but do not invalidate the observed kernel panic or the comparative stability results.

## Conclusion

The isolated HTTPS workload successfully reproduced the Raspberry Pi Zero W failure without requiring the complete weather dashboard application.

Stress test A completed 332 successful requests before a fatal kernel panic occurred during request 333.

The independent UART diagnostic channel captured the kernel fault, while server-side packet capture identified an incomplete HTTPS connection.

Following a small core voltage adjustment, stress test B remained operational for approximately 41 hours and 25 minutes and completed 4,770 requests.

Of these, 4,767 succeeded and three failed in ways that were handled by the application.

No kernel panic or unexpected reboot was observed during test B.

The original Raspberry Pi Zero W was subsequently returned to normal dashboard operation.

The voltage adjustment is considered a promising device-specific mitigation supported by the observed experimental results.

Definitive root-cause verification and long-term stability assessment remain open.

## Related documentation

- [Investigation timeline](investigation-timeline.md)
- [Diagnostic architecture](diagnostic-architecture.md)
- [Hardware setup](hardware-setup.md)
- [Baseline stability test](baseline-test.md)
- [Kernel panic analysis](kernel-panic-analysis.md)
- [Packet capture analysis](packet-capture-analysis.md)
- [Resolution and mitigation](resolution.md)

---

[Back to investigation overview](README.md)
